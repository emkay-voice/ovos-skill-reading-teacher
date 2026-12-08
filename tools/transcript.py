"""Play every game through, as text, for someone to read.

    python tools/transcript.py da-DK > lydlege.md

Every game at every level (the screen games as if there were a screen;
written answers as if typed), the way a lesson goes: the teacher shows one,
does one together with the child, and the child practises – here a pretend
child who gets the first one wrong in the typical way and the rest right.
Made for reviewing a language: someone who speaks it reads what Emkay says
and hears, without running Emkay. Nothing is saved.
"""
import sys
import tempfile
from os.path import dirname, join

from ovos_teacher_core import curriculum
from ovos_teacher_core.engine import CHOICE, NUMBER
from ovos_teacher_core.lesson import Lesson, Teacher
from ovos_teacher_core.progress import Progress
from ovos_teacher_core.speech import AnswerReader, Renderer

from ovos_skill_reading_teacher import language
from ovos_skill_reading_teacher.answers import Reading
from ovos_skill_reading_teacher.engines import all_engines
from ovos_skill_reading_teacher.speech import ReadingSpeech

ROOT = dirname(dirname(__file__))
LOCALE = join(ROOT, "locale")
CHILD = {"da": ("Emkay", "Barnet", "ja", "nej", "som i", ["den første", "den anden", "den tredje", "den fjerde"]),
         "en": ("Emkay", "Child", "yes", "no", "as in", ["the first one", "the second one", "the third one",
                                                         "the fourth one"])}


def said_answer(p, value, words):
    """How a child would say an answer: the word, "ja", a number, "som i sol"."""
    _, _, yes, no, as_in, places = words
    bank = language.load(LOCALE, LANG)
    if p.kind == CHOICE and value in ("yes", "no"):
        return yes if value == "yes" else no
    if p.kind == CHOICE and p.data.get("by_place"):
        return places[p.choices.index(value)]
    if p.kind == CHOICE and str(value).startswith("letter:"):
        return f"{as_in} {bank.letter_examples[value.split(':', 1)[1]]}"
    if p.kind == CHOICE and p.question.endswith("_letter"):
        return f"{as_in} {bank.sounds[value].example}"
    if p.kind == NUMBER:
        return str(value)
    return str(value)


def play(teacher, learner, eid, level, out, words):
    lesson = Lesson(teacher, learner, eid, level=level, mode="lesson", count=2, seed=7)
    turn, asked = lesson.start(), 0
    while True:
        for line in turn.lines:
            out.append(f"> **{words[0]}:** {line}  ")
        if turn.done or not turn.expect:
            break
        p, asked = lesson.last_problem, asked + 1
        if asked == 3 and p.mistakes:                 # the first one alone: a typical mistake
            value = next(iter(p.mistakes))
        else:
            value = p.answer
        heard = said_answer(p, value, words)
        out.append(f"> *{words[1]}:* {heard}  ")
        turn = lesson.respond(heard)
    out.append("")


def main(lang):
    global LANG
    LANG = lang
    words = CHILD[lang.split("-")[0]]
    bank = lambda: language.load(LOCALE, lang)
    engines = all_engines(bank)
    curriculum.load(join(ROOT, "curriculum"), engines)
    speech = ReadingSpeech(bank(), Renderer(lang, [LOCALE]).line)
    reading = Reading(LOCALE, lang)
    by_id = {e.id: e for e in engines}
    r = Renderer(lang, [LOCALE], lambda v, f, _: speech.say(v, f),
                 write_value=lambda v, f, _: speech.write(v, f))
    out = [f"# {r.line('subject').capitalize()} – {lang}", ""]
    for e in engines:
        out += [f"## {r.line('topic_' + e.id).capitalize()}", ""]
        for lvl in e.levels:
            progress = Progress(join(tempfile.mkdtemp(), "learners.json"))
            teacher = Teacher(id="reading", engines=by_id, renderer=r,
                              reader=AnswerReader(lang, lambda u, p, l: reading.answer(u, p, by_id.get(p.engine) if p else None),
                                                  [LOCALE]),
                              progress=progress, practice_count=2)
            learner = progress.add("Ida", lvl.grade)
            out += [f"### {lvl.id} ({lvl.grade})", ""]
            play(teacher, learner, e.id, lvl.id, out, words)
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "da-DK")
