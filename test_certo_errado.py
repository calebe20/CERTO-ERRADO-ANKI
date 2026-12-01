"""Smoke tests against the installed Anki backend, using a temporary collection."""
import importlib.util
import os
import sys
import tempfile
import time
import types

sys.path.insert(0, os.path.expandvars(r"%LOCALAPPDATA%\Programs\Anki\app_packages"))
from anki.collection import Collection
from anki.scheduler.v3 import CardAnswer

hooks = types.SimpleNamespace(**{name: [] for name in (
    "reviewer_did_show_question", "card_will_show",
    "webview_did_receive_js_message", "reviewer_will_answer_card", "state_shortcuts_will_change")})
aqt = types.ModuleType("aqt")
aqt.gui_hooks, aqt.mw = hooks, types.SimpleNamespace()
reviewer = types.ModuleType("aqt.reviewer")
reviewer.Reviewer = type("Reviewer", (), {
    "_answerButtons": lambda self: "normal",
    "_showAnswer": lambda self: setattr(self, "state", "answer"),
})
sys.modules.update({"aqt": aqt, "aqt.reviewer": reviewer})
spec = importlib.util.spec_from_file_location("ce", "certo_errado_anki/__init__.py")
ce = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ce)

with tempfile.TemporaryDirectory() as temp:
    col = Collection(os.path.join(temp, "collection.anki2"))
    def make_card(back):
        note = col.new_note(col.models.by_name("Basic"))
        note["Front"] = str(time.time_ns())
        note["Back"] = back
        col.add_note(note, 1)
        return note.cards()[0]

    def answer(card, correct):
        card.start_timer()
        states = col._backend.get_scheduling_states(card.id)
        assert ce._fix_schedule(states, correct)
        rating = CardAnswer.GOOD if correct else CardAnswer.AGAIN
        col.sched.answer_card(col.sched.build_answer(card=card, states=states, rating=rating))
        card.load()

    card = make_card("<b>CERTO</b>&nbsp;")
    assert ce._answer(card) == "certo"
    answer(card, True)
    assert card.ivl == 180 and card.queue == 2, (card.ivl, card.queue)
    print("Novo + acerto: 180 dias")
    col.undo()
    card.load()
    assert card.queue == 0
    print("Desfazer: restaurou cartão novo")
    answer(card, False)
    assert card.queue == 1 and 55 <= card.due - time.time() <= 90, (card.queue, card.due - time.time())
    print("Novo + erro: etapa de 1 minuto (com variação do Anki)")
    answer(card, True)
    assert card.ivl == 180 and card.queue == 2
    print("Aprendizagem + acerto: 180 dias")
    answer(card, False)
    assert card.queue == 1 and 55 <= card.due - time.time() <= 90, (card.queue, card.due - time.time())
    print("Revisão + erro: etapa de 1 minuto (com variação do Anki)")
    answer(card, True)
    assert card.ivl == 180 and card.queue == 2
    print("Reaprendizagem + acerto: 180 dias")
    answer(card, True)
    assert card.ivl == 180 and card.queue == 2
    print("Revisão + acerto: 180 dias")
    assert ce._answer(make_card("Certo ou errado")) is None
    assert ce._answer(make_card("Errado")) == "errado"
    print("Reconhecimento de respostas: OK")
    class FakeReviewer(reviewer.Reviewer):
        state = "question"
        def __init__(self, card):
            self.card = card
            self.answered = []
            self.web = types.SimpleNamespace(evalWithCallback=lambda js, callback: callback(False))
            self.bottom_scripts = []
            self.bottom = types.SimpleNamespace(web=types.SimpleNamespace(eval=self.bottom_scripts.append))
        def _answerCard(self, ease):
            self.answered.append(ease)
    current = FakeReviewer(card)
    ce.mw.state, ce.mw.reviewer = "review", current
    ce._on_question(card)
    assert "ansbut" in current.bottom_scripts[-1] and "replaceWith(count)" in current.bottom_scripts[-1]
    current._showAnswer()
    assert current.state == "question"
    question = ce._show_card("questão", card, "reviewQuestion")
    assert "ce:choose:certo" in question
    assert 'role="group" aria-label="Resposta da questão"' in question
    ce._message((False, None), "ce:choose:errado", current)
    result_html = ce._show_card("verso", card, "reviewAnswer")
    assert current.state == "answer" and "Você errou" in result_html
    assert 'class="ce-answer-errado">Errado' in result_html
    assert 'class="ce-answer-certo">Certo' in result_html
    assert "Próxima questão" in ce._answer_buttons(current)
    ce._on_question(card)
    assert not ce._current(card)
    assert ce._show_card("verso", card, "previewAnswer") == "verso"
    open_questions = '<div id="OUTRAS">Pergunta aberta</div>'
    assert ce._show_card(open_questions, card, "reviewQuestion").startswith(open_questions + ce._STYLE)
    assert "questao-de-prova" not in ce._show_card(open_questions, card, "reviewQuestion")
    assert "questao-de-prova" in ce._show_card(open_questions, card, "previewAnswer")
    assert "questao-de-prova" in ce._show_card(open_questions, card, "reviewAnswer")
    print("Escolha, resultado, botão e isolamento da revisão: OK")
    current.state = "question"
    shortcuts = [("e", lambda: current.answered.append("editar")),
                 (" ", lambda: current.answered.append("espaço original"))]
    ce._shortcuts("review", shortcuts)
    keys = dict(shortcuts)
    keys[" "]()
    assert current.state == "question" and not current.answered
    keys["e"]()
    assert current.state == "answer" and ce._choice[1] == "errado"
    keys[" "]()
    assert current.answered == [3]
    keys["e"]()
    assert current.answered == [3, "editar"]
    ce._on_question(card)
    current.state = "question"
    current.web.evalWithCallback = lambda js, callback: callback(True)
    keys["c"]()
    assert not ce._current(card) and current.state == "question"
    current.web.evalWithCallback = lambda js, callback: callback(False)
    keys["c"]()
    assert ce._choice[1] == "certo" and current.state == "answer"
    current.card = make_card("Resposta normal")
    current.state = "question"
    scripts_before = len(current.bottom_scripts)
    ce._on_question(current.card)
    assert len(current.bottom_scripts) == scripts_before
    keys[" "]()
    assert current.answered[-1] == "espaço original"
    current._showAnswer()
    assert current.state == "answer"
    print("Atalhos C, E e espaço, edição e campo em foco: OK")
    col.close()
