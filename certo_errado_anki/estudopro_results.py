"""Troca manual de resultados com o EstudoPro. O agendador fica fora da importação."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re

FORMAT = "estudopro-question-results"
QUESTION_PREFIX = "estudopro::questao::"
RESULT_PREFIX = "estudopro::resultado::"
STATUS_PREFIX = "estudopro::feita"
MAX_RESULTS = 20_000
MAX_BYTES = 4 * 1024 * 1024
TIMESTAMP = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", re.ASCII)


def _valid_date(value):
    if not isinstance(value, str) or not TIMESTAMP.fullmatch(value):
        return False
    try:
        datetime.fromisoformat(value)
        return True
    except ValueError:
        return False


def _valid_id(value):
    return (isinstance(value, str) and bool(value) and "/" not in value
            and value not in (".", "..") and len(value.encode("utf-8")) <= 1500)


def _read_file(path):
    if path.stat().st_size > MAX_BYTES:
        raise ValueError("O arquivo excede 4 MB.")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.get("format") != FORMAT or data.get("version") != 1 or data.get("source") != "estudopro":
        raise ValueError("Selecione um JSON de resultados exportado pelo EstudoPro.")
    rows = data.get("results")
    if not isinstance(rows, list) or len(rows) > MAX_RESULTS:
        raise ValueError("Lista de resultados incompatível.")
    results = {}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("O arquivo contém um resultado inválido.")
        question_id, date, correct = (row.get(key) for key in ("questionId", "answeredAt", "correct"))
        if not _valid_id(question_id) or not _valid_date(date) or type(correct) is not bool:
            raise ValueError("O arquivo contém um resultado inválido.")
        old = results.get(question_id)
        if old and old[0] == date and old[1] != correct:
            raise ValueError("O arquivo contém resultados conflitantes para a mesma questão.")
        if not old or date > old[0]:
            results[question_id] = (date, correct)
    return results


def _question_id(note):
    tags = [tag.casefold().removeprefix(QUESTION_PREFIX) for tag in note.tags
            if tag.casefold().startswith(QUESTION_PREFIX)]
    if len(tags) != 1 or not re.fullmatch(r"(?:[0-9a-f]{2})+", tags[0]):
        return None
    try:
        question_id = bytes.fromhex(tags[0]).decode("utf-8")
        return question_id if _valid_id(question_id) else None
    except ValueError:
        return None


def _indexed_notes(col):
    notes = {}
    for note_id in col.find_notes("tag:" + QUESTION_PREFIX + "*"):
        note = col.get_note(note_id)
        question_id = _question_id(note)
        if question_id:
            notes.setdefault(question_id, []).append(note)
    return notes


def _chunks(values):
    for i in range(0, len(values), 400):
        yield values[i:i + 400]


def _native_results(col, notes):
    question_by_note = {note.id: question_id for question_id, group in notes.items() for note in group}
    results = {}
    for note_ids in _chunks(list(question_by_note)):
        placeholders = ",".join("?" for _ in note_ids)
        rows = col.db.all(f"""
            SELECT c.nid, r.id, r.ease
            FROM cards c JOIN revlog r ON r.id = (
                SELECT id FROM revlog WHERE cid = c.id AND ease BETWEEN 1 AND 4
                    AND type IN (0, 1, 2, 3) ORDER BY id DESC LIMIT 1
            )
            WHERE c.nid IN ({placeholders})
        """, *note_ids)
        for note_id, review_id, ease in rows:
            question_id = question_by_note[note_id]
            date = datetime.fromtimestamp(review_id / 1000, timezone.utc)
            result = (date.isoformat(timespec="milliseconds").replace("+00:00", "Z"), ease != 1)
            if question_id not in results or result[0] > results[question_id][0]:
                results[question_id] = result
    return results


def _stored_result(note):
    for tag in note.tags:
        if not tag.casefold().startswith(RESULT_PREFIX):
            continue
        date, _, status = tag[len(RESULT_PREFIX):].partition("_")
        try:
            date = datetime.strptime(date, "%Y%m%d%H%M%S%f").replace(tzinfo=timezone.utc)
        except ValueError:
            continue
        if status in ("acerto", "erro"):
            return (date.isoformat(timespec="milliseconds").replace("+00:00", "Z"), status == "acerto")
    return None


def _retag(note, result):
    date, correct = result
    status = "acerto" if correct else "erro"
    stamp = re.sub(r"\D", "", date)
    expected = {STATUS_PREFIX, STATUS_PREFIX + "::" + status, RESULT_PREFIX + stamp + "_" + status}
    actual = {tag for tag in note.tags if tag == STATUS_PREFIX
              or tag.startswith(STATUS_PREFIX + "::") or tag.startswith(RESULT_PREFIX)}
    if expected == actual:
        return False
    for tag in actual - expected:
        note.remove_tag(tag)
    for tag in sorted(expected - actual):
        note.add_tag(tag)
    return True


def refresh_status(col, notes, native, incoming=None):
    incoming = incoming or {}
    changed = []
    for question_id, group in notes.items():
        candidates = [native.get(question_id), *(_stored_result(note) for note in group), incoming.get(question_id)]
        result = max(filter(None, candidates), key=lambda item: item[0], default=None)
        if result:
            changed.extend(note for note in group if _retag(note, result))
    for batch in _chunks(changed):
        col.update_notes(batch)
    return len(changed)


def import_results(col, path):
    incoming = _read_file(path)
    notes = _indexed_notes(col)
    matching = {key: notes[key] for key in incoming if key in notes}
    changed = refresh_status(col, matching, _native_results(col, matching), incoming)
    return changed, len(incoming) - len(matching)


def export_results(col, path):
    notes = _indexed_notes(col)
    native = _native_results(col, notes)
    if len(native) > MAX_RESULTS:
        raise ValueError("A coleção excede 20 mil resultados vinculados por arquivo.")
    results = [dict(questionId=question_id, answeredAt=date, correct=correct)
               for question_id, (date, correct) in sorted(native.items())]
    contents = json.dumps(dict(format=FORMAT, version=1, source="anki", results=results), ensure_ascii=False)
    if len(contents.encode("utf-8")) > MAX_BYTES:
        raise ValueError("O arquivo excede 4 MB.")
    path.write_text(contents, encoding="utf-8")
    refresh_status(col, notes, native)
    return len(results)


def add_menu(mw):
    from aqt.qt import QAction, QFileDialog
    from aqt.utils import showInfo, showWarning

    menu = mw.form.menuTools.addMenu("Resultados EstudoPro")

    def transfer(importing):
        if not mw.col:
            return
        if importing:
            filename, _ = QFileDialog.getOpenFileName(mw, "Importar resultados do EstudoPro", "", "JSON (*.json)")
        else:
            filename, _ = QFileDialog.getSaveFileName(mw, "Exportar resultados para o EstudoPro", "anki-resultados-estudopro.json", "JSON (*.json)")
        if not filename:
            return
        try:
            path = Path(filename)
            if importing:
                changed, missing = import_results(mw.col, path)
                message = f"{changed} notas atualizadas. {missing} questões ainda não estão vinculadas a um cartão."
            else:
                count = export_results(mw.col, path)
                message = f"{count} resultados salvos no arquivo."
        except (OSError, ValueError, UnicodeError) as error:
            showWarning(str(error))
            return
        mw.reset()
        showInfo(message)

    for title, importing in (("Importar resultados do EstudoPro", True), ("Exportar resultados para o EstudoPro", False)):
        action = QAction(title, mw)
        action.triggered.connect(lambda _checked=False, importing=importing: transfer(importing))
        menu.addAction(action)
