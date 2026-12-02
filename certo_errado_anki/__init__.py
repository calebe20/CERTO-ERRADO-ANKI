"""Revisão de questões Certo/Errado para Anki Desktop 26.9."""
from html import escape, unescape
from pathlib import Path
import re

from aqt import gui_hooks, mw
from aqt.reviewer import Reviewer

_choice = None  # (card id, escolha, gabarito)
_TAG = re.compile(r"<[^>]*>")
_EXAM_QUESTION = Path(__file__).with_name("questao_de_prova.html").read_text(encoding="utf-8")
_STYLE = """
<style>
html,body,.card{background:#262626 !important}
.ce-choices{display:flex;flex-direction:column;align-items:flex-start;gap:2px;margin:10px 0 4px}
.ce-choices button{display:inline-flex;align-items:center;gap:10px;min-width:150px;margin:0;padding:5px 12px 5px 4px;background:transparent;border:1px solid transparent;border-radius:8px;color:#f5ebd0;font-family:"Open Sans",system-ui,sans-serif;font-size:15px;font-weight:600;line-height:1.2;text-align:left;box-shadow:none;cursor:pointer;transition:background .12s ease,border-color .12s ease}
.ce-choices button::before{content:"";width:19px;height:19px;border-radius:999px;border:1.5px solid rgba(186,115,89,.45);background:transparent;flex-shrink:0;transition:all .12s ease}
.ce-choices button:hover,.ce-choices button:focus-visible{background:rgba(186,115,89,.14);border-color:rgba(186,115,89,.40);outline:none}
.ce-choices button:hover::before,.ce-choices button:focus-visible::before{border-color:#ba7359;background:#ba7359;box-shadow:inset 0 0 0 3.5px #000}
.ce-result{display:flex;align-items:center;gap:14px;box-sizing:border-box;padding:15px 18px;margin:0 0 16px;border-radius:12px;text-align:left;font-family:"Open Sans",system-ui,sans-serif;line-height:1.35}
.ce-result-icon{display:flex;align-items:center;justify-content:center;flex:0 0 38px;width:38px;height:38px;border-radius:50%;font-size:23px;font-weight:800}
.ce-result-copy{min-width:0}
.ce-result-title{font-size:17px;font-weight:750}
.ce-result-details{margin-top:3px;font-size:13px;font-weight:500}
.ce-result-details strong{color:inherit;font-weight:700}
.ce-result .ce-result-details .ce-answer-certo{color:#58ffae !important;opacity:1 !important}
.ce-result .ce-result-details .ce-answer-errado{color:#ff6262 !important;opacity:1 !important}
.ce-ok{background:linear-gradient(110deg,#123f35,#17322e);color:#d6f8e9;border:1px solid #28775c}
.ce-ok .ce-result-icon{background:rgba(39,180,125,.2);color:#72e6af}
.ce-no{background:linear-gradient(110deg,#4a2628,#382427);color:#ffe2e1;border:1px solid #9c4a4d}
.ce-no .ce-result-icon{background:rgba(239,100,100,.18);color:#ff9f9f}
@media(max-width:480px){.ce-result{padding:12px;gap:10px}.ce-result-icon{width:32px;height:32px;flex-basis:32px;font-size:20px}.ce-result-title{font-size:16px}}
</style>
"""


def _answer(card):
    # Filtered decks can have special scheduling semantics; leave them untouched.
    if not card or card.odid:
        return None
    note = card.note()
    names = [name for name in note.keys() if name.casefold() == "back"]
    if len(names) != 1:
        return None
    text = unescape(_TAG.sub("", note[names[0]])).replace("\xa0", " ").strip().casefold()
    return text if text in ("certo", "errado") else None


def _current(card):
    return bool(_choice and card and _choice[0] == card.id and _choice[2] == _answer(card))


def _on_question(card):
    global _choice
    _choice = None
    if _answer(card):
        mw.reviewer.bottom.web.eval("""(() => {
            const button = document.getElementById('ansbut');
            if (!button) return;
            const count = button.querySelector('.stattxt');
            if (!count) {
                button.remove();
                return;
            }
            count.style.position = 'static';
            count.style.transform = 'none';
            button.replaceWith(count);
        })();""")


def _select(reviewer, selected):
    global _choice
    if mw.state != "review" or reviewer.state != "question":
        return
    card = reviewer.card
    correct = _answer(card)
    if correct:
        _choice = (card.id, selected, correct)
        reviewer._showAnswer()


def _show_card(html, card, kind):
    if kind in ("reviewAnswer", "previewAnswer") and 'id="OUTRAS"' in html:
        html += _EXAM_QUESTION
    answer = _answer(card) if kind in ("reviewQuestion", "reviewAnswer") else None
    if not answer:
        return html
    if kind == "reviewQuestion":
        return html + _STYLE + """
<div class="ce-choices" role="group" aria-label="Resposta da questão">
 <button type="button" class="ce-certo" onclick="pycmd('ce:choose:certo')">Certo</button>
 <button type="button" class="ce-errado" onclick="pycmd('ce:choose:errado')">Errado</button>
</div>"""
    if _current(card):
        chosen, correct = _choice[1:]
        ok = chosen == correct
        result = "Você acertou!" if ok else "Você errou."
        return _STYLE + (
            '<div class="ce-result {}" role="status">'
            '<span class="ce-result-icon" aria-hidden="true">{}</span>'
            '<div class="ce-result-copy"><div class="ce-result-title">{}</div>'
            '<div class="ce-result-details">Sua resposta: <strong class="ce-answer-{}">{}</strong>'
            ' &nbsp;·&nbsp; Gabarito: <strong class="ce-answer-{}">{}</strong></div></div></div>'
        ).format("ce-ok" if ok else "ce-no", "✓" if ok else "✕", result,
                 chosen, escape(chosen.capitalize()), correct, escape(correct.capitalize())) + html
    return _STYLE + html


def _message(handled, message, context):
    if handled[0] or message not in ("ce:choose:certo", "ce:choose:errado"):
        return handled
    reviewer = mw.reviewer
    if context is not reviewer or mw.state != "review" or reviewer.state != "question":
        return (True, None)
    _select(reviewer, message.rsplit(":", 1)[1])
    return (True, None)


def _keyboard_action(action, fallback):
    reviewer = mw.reviewer
    card = reviewer.card
    if not card or mw.state != "review":
        if fallback:
            fallback()
        return
    if action in ("certo", "errado"):
        applicable = reviewer.state == "question" and _answer(card)
    else:
        if reviewer.state == "question" and _answer(card):
            return
        applicable = reviewer.state == "answer" and _current(card)
    if not applicable:
        if fallback:
            fallback()
        return

    card_id, state = card.id, reviewer.state

    def after_focus_check(editing):
        # The webview replies asynchronously. Ignore a late reply for another card.
        if (editing is not False or mw.state != "review" or reviewer.card is None
                or reviewer.card.id != card_id or reviewer.state != state):
            return
        if action == "proxima":
            if _current(reviewer.card):
                reviewer._answerCard(3)
        else:
            _select(reviewer, action)

    reviewer.web.evalWithCallback(
        "(() => { const e = document.activeElement; "
        "return !!(e && (e.isContentEditable || "
        "['INPUT','TEXTAREA','SELECT'].includes(e.tagName))); })()",
        after_focus_check,
    )


def _shortcuts(state, shortcuts):
    if state != "review":
        return
    # Preserve Anki's E (edit) and space behavior outside eligible cards/sides.
    for key, action in (("c", "certo"), ("e", "errado"), (" ", "proxima")):
        previous = next((fn for k, fn in reversed(shortcuts) if k == key), None)
        shortcuts.append((key, lambda a=action, f=previous: _keyboard_action(a, f)))


def _normal(state):
    return state.normal if state.WhichOneof("kind") == "normal" else None


def _fix_schedule(states, correct):
    """Altera os estados propostos pelo Anki, mantendo seu histórico e desfazer."""
    if correct:
        good = _normal(states.good)
        easy = _normal(states.easy)
        if good is None or easy is None:
            return False
        if good.WhichOneof("kind") != "review":
            if easy.WhichOneof("kind") != "review":
                return False
            good.review.CopyFrom(easy.review)
        good.review.scheduled_days = 180
    else:
        again = _normal(states.again)
        if again is None:
            return False
        kind = again.WhichOneof("kind")
        if kind == "learning":
            learning = again.learning
        elif kind == "relearning":
            learning = again.relearning.learning
        elif kind == "review":
            # If the deck has no relearning steps, keep the lapse state and add one.
            review = type(again.review)()
            review.CopyFrom(again.review)
            again.relearning.review.CopyFrom(review)
            learning = again.relearning.learning
        else:
            return False
        learning.remaining_steps = 1
        learning.scheduled_secs = 60
    return True


def _before_answer(result, reviewer, card):
    if not result[0] or not _current(card):
        return result
    correct = _choice[1] == _choice[2]
    if not _fix_schedule(reviewer.get_scheduling_states(), correct):
        from aqt.utils import showWarning
        showWarning("Não foi possível aplicar o agendamento Certo/Errado. O cartão não foi respondido.")
        return (False, result[1])
    return (True, 3 if correct else 1)


_original_show_answer = Reviewer._showAnswer
_original_buttons = Reviewer._answerButtons


def _show_answer(self):
    if (mw.state == "review" and self.state == "question"
            and _answer(self.card) and not _current(self.card)):
        return
    return _original_show_answer(self)


def _answer_buttons(self):
    if _current(self.card):
        interval = "180 dias" if _choice[1] == _choice[2] else "1 minuto"
        return ('<center><button id="defease" onclick="pycmd(\'ease3\');">'
                'Próxima questão <span class="nobold">' + interval + '</span></button></center>')
    return _original_buttons(self)


Reviewer._showAnswer = _show_answer
Reviewer._answerButtons = _answer_buttons
gui_hooks.reviewer_did_show_question.append(_on_question)
gui_hooks.card_will_show.append(_show_card)
gui_hooks.webview_did_receive_js_message.append(_message)
gui_hooks.reviewer_will_answer_card.append(_before_answer)
gui_hooks.state_shortcuts_will_change.append(_shortcuts)

if getattr(mw, "form", None) is not None:
    from .estudopro_results import add_menu
    add_menu(mw)
