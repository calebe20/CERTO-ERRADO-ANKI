"""Teste da troca de arquivos contra o backend do Anki, sem usar uma coleção pessoal."""

import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from anki.collection import Collection
from anki.scheduler.v3 import CardAnswer

spec = importlib.util.spec_from_file_location("exchange", "certo_errado_anki/estudopro_results.py")
exchange = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exchange)

with TemporaryDirectory() as directory:
    directory = Path(directory)
    col = Collection(str(directory / "exchange.anki2"))
    basic = col.models.by_name("Basic")
    note_ids = {}
    for index in range(334):
        question_id = f"Questão-{index}"
        note = col.new_note(basic)
        note["Front"], note["Back"] = question_id, "Certo"
        note.add_tag(exchange.QUESTION_PREFIX + question_id.encode().hex())
        col.add_note(note, 1)
        note_ids[question_id] = note.id
    assert len(exchange._indexed_notes(col)) == 334

    for index, rating in enumerate((CardAnswer.GOOD, CardAnswer.AGAIN)):
        card = col.get_note(note_ids[f"Questão-{index}"]).cards()[0]
        card.start_timer()
        states = col._backend.get_scheduling_states(card.id)
        col.sched.answer_card(col.sched.build_answer(card=card, states=states, rating=rating))

    incoming = directory / "estudopro.json"
    outgoing = directory / "anki.json"
    schedule = col.db.all("select id, due, ivl, queue, reps from cards order by id")
    review_log = col.db.all("select * from revlog order by id")
    rows = [dict(questionId=question_id, answeredAt="2026-01-01T01:00:00.000Z", correct=index % 2 == 0)
            for index, question_id in enumerate(note_ids)]
    rows.append(dict(questionId="ausente", answeredAt="2026-01-01T01:00:00.000Z", correct=True))
    incoming.write_text(json.dumps(dict(format=exchange.FORMAT, version=1, source="estudopro", results=rows)), encoding="utf-8")

    start = perf_counter()
    assert exchange.import_results(col, incoming) == (334, 1)
    print(f"Importação de 334 notas: {(perf_counter() - start) * 1000:.1f} ms")
    assert exchange.import_results(col, incoming) == (0, 1)
    assert len(col.find_notes("tag:estudopro::feita::acerto")) == 167
    assert len(col.find_notes("tag:estudopro::feita::erro")) == 167
    assert "estudopro::feita::erro" in col.get_note(note_ids["Questão-1"]).tags
    assert col.db.all("select id, due, ivl, queue, reps from cards order by id") == schedule
    assert col.db.all("select * from revlog order by id") == review_log

    start = perf_counter()
    assert exchange.export_results(col, outgoing) == 2
    print(f"Exportação em coleção de 334 notas vinculadas: {(perf_counter() - start) * 1000:.1f} ms")
    results = json.loads(outgoing.read_text(encoding="utf-8"))["results"]
    assert [(result["questionId"], result["correct"]) for result in results] == [
        ("Questão-0", True), ("Questão-1", False)]
    assert set(results[0]) == {"questionId", "answeredAt", "correct"}
    col.close()
