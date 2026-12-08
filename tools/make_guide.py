"""Write the teacher's guide – docs/guide/ – from the teacher itself.

    python tools/make_guide.py            # the Markdown and the boards
    python tools/make_guide.py --pdf      # and the PDF (needs weasyprint and markdown)

Every game, its levels, a lesson as it goes with the boards as Emkay shows
them, the mistakes it recognises, the curriculum map and the questions it
answers are taken from the code and the English texts, so the guide says what
the teacher really does. The chapters told in words – the introduction, how
it teaches, privacy and languages – are the hand-written files in docs/guide/
(00-…, 01-…, 20-…); this script leaves those alone and writes the rest.

It needs the skill and ovos-teacher-core installed (pip install -e ".[test]").
"""
import argparse
import os
import re
import shutil
import tempfile
from os.path import dirname, join

from ovos_teacher_core import board as core_board
from ovos_teacher_core import curriculum as cur
from ovos_teacher_core.engine import BOTH, SCREEN, VOICE
from ovos_teacher_core.lesson import Lesson, Teacher
from ovos_teacher_core.progress import Progress
from ovos_teacher_core.speech import AnswerReader, Renderer

from ovos_skill_reading_teacher import drawing, language
from ovos_skill_reading_teacher.answers import Reading
from ovos_skill_reading_teacher.engines import all_engines
from ovos_skill_reading_teacher.speech import ReadingSpeech

ROOT = dirname(dirname(os.path.abspath(__file__)))
GUIDE = join(ROOT, "docs", "guide")
PICS = join(GUIDE, "boards")
LOCALE = join(ROOT, "locale")
LANG = "en-US"
FIT = {VOICE: "by voice alone", BOTH: "by voice; typed with a keyboard", SCREEN: "needs the screen"}

BANK = language.load(LOCALE, LANG)
ENGINES = all_engines(lambda: BANK)
BY_ID = {e.id: e for e in ENGINES}
MAP = cur.load(join(ROOT, "curriculum"), ENGINES)
SPEECH = ReadingSpeech(BANK, Renderer(LANG, [LOCALE]).line)
READING = Reading(LOCALE, LANG)


def renderer(seed=3):
    import random
    return Renderer(LANG, [LOCALE], lambda v, f, _: SPEECH.say(v, f), random.Random(seed),
                    lambda v, f, _: SPEECH.write(v, f))


R = renderer()


def line(key, data=None):
    try:
        return R.line(key, data or {})
    except KeyError:
        return None


def write(path, text):
    os.makedirs(dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.rstrip() + "\n")


def board_svg(board, name):
    os.makedirs(PICS, exist_ok=True)
    svg = drawing.draw(board) or core_board.svg(board)
    with open(join(PICS, f"{name}.svg"), "w", encoding="utf-8") as f:
        f.write(svg)
    return f"boards/{name}.svg"


def said_answer(p, value):
    """How a child would say an answer."""
    if p.data.get("by_place"):
        return ["the first one", "the second one", "the third one", "the fourth one"][p.choices.index(value)]
    if str(value).startswith("letter:"):
        return f"as in {BANK.letter_examples[value.split(':', 1)[1]]}"
    if p.question.endswith(("_letter", "_middle")):
        return f"as in {BANK.sounds[value].example}"
    return {"yes": "yes", "no": "no"}.get(str(value), str(value))


def lesson(eid, level):
    """A lesson as it goes – shown, done together, then one alone, got wrong
    the typical way first – and up to three of its boards."""
    t = Teacher("reading", BY_ID, renderer(), AnswerReader(LANG, lambda u, p, l: READING.answer(
        u, p, BY_ID.get(p.engine) if p else None), [LOCALE]),
        Progress(join(tempfile.mkdtemp(), "learners.json")), practice_count=2)
    learner = t.progress.add("Ida", BY_ID[eid].level(level).grade)
    session = Lesson(t, learner, eid, level=level, mode="lesson", count=2, seed=11)
    turn, asked, out, boards = session.start(), 0, [], []
    while True:
        for said, board in zip(turn.lines, turn.boards or [None] * len(turn.lines)):
            out.append(f"> **Emkay:** {said}  ")
            # the boards of the example the teacher shows: the first problem
            if board and board.get("drawing") and (not boards or board["title"] == boards[0]["title"]):
                boards.append(board)
        if turn.done or not turn.expect:
            break
        p, asked = session.last_problem, asked + 1
        value = next(iter(p.mistakes)) if asked == 2 and p.mistakes else p.answer
        heard = said_answer(p, value)
        out.append(f"> *Child:* {heard}  ")
        turn = session.respond(heard)
    shown = [b for b in boards if b.get("step", -1) >= 0]
    picks = ([boards[0]] + [shown[i] for i in sorted({len(shown) // 2, len(shown) - 1})][-2:]) if shown \
        else boards[:1]
    return out, [board_svg(b, f"{eid}-{level}-{n}") for n, b in enumerate(picks)]


def mistakes_of(e):
    found = {}
    for lvl in e.levels:
        for seed in range(40):
            p = e.generate(lvl.id, seed)
            for given, key in p.mistakes.items():
                if key not in found:
                    text = line(f"mistake_{key}", {**p.data, "given": given, "answer": p.answer})
                    if text:
                        found[key] = text
    return found


def summary(e):
    doc = __import__(type(e).__module__, fromlist=["x"]).__doc__ or ""
    return re.sub(r"\s+", " ", doc.strip().split("\n\n")[0]).replace("``", "`")


def details(e):
    doc = __import__(type(e).__module__, fromlist=["x"]).__doc__ or ""
    return "\n\n".join(doc.strip().split("\n\n")[1:]).strip().replace("``", "`")


def game_page(e, n):
    name = line(f"topic_{e.id}").capitalize()
    out = [f"## {n}. {name}", "", summary(e), ""]
    more = details(e)
    if more:
        out += [more, ""]
    out += [f"**{FIT[e.voice_fit].capitalize()}.** Grades: {line('grade_' + e.grade_from)} to "
            f"{line('grade_' + e.grade_to)}.", "", "| Level | Grade | Settings |", "|---|---|---|"]
    for lvl in e.levels:
        knobs = "; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in lvl.params.items())
        out.append(f"| {lvl.id.replace('_', ' ')} | {line('grade_' + lvl.grade)} | {knobs} |")
    said, pics = lesson(e.id, e.levels[min(1, len(e.levels) - 1)].id)
    out += ["", "**A lesson, as it goes** (the child's second answer is wrong on purpose):", "", *said, ""]
    if pics:
        out += ["**On the screen:**", "", " ".join(f"![]({p})" for p in pics), ""]
    mistakes = mistakes_of(e)
    if mistakes:
        out += ["**Mistakes it recognises:**", ""] + [f"- *{k.replace('_', ' ')}* – \"{v}\"" for k, v in
                                                     mistakes.items()] + [""]
    return "\n".join(out)


def games_page():
    out = ["# The games", "", "| | Game | Works | Grades |", "|---|---|---|---|"]
    for n, e in enumerate(ENGINES, 1):
        out.append(f"| {n} | {line('topic_' + e.id)} | {FIT[e.voice_fit]} | "
                   f"{line('grade_' + e.grade_from)} – {line('grade_' + e.grade_to)} |")
    out.append("")
    for n, e in enumerate(ENGINES, 1):
        out += [game_page(e, n), ""]
    return "\n".join(out)


def map_page():
    out = ["# The curriculum map", "", "Our own reading of what children work on in reading, grade by grade, "
           "on teacher-core's one ladder for all countries. *Oral* goals are things to do together, away from "
           "the screen.", ""]
    for g, goals in MAP.goals.items():
        out += [f"## {line('grade_' + g).capitalize()}", ""]
        for goal in goals:
            name = line(f"goal_{goal.id}") or goal.id
            if goal.activity:
                out.append(f"- **{name}** – {line(goal.activity)}")
            else:
                games = ", ".join(f"{line('topic_' + ref.split('/')[0])} ({ref.split('/')[1].replace('_', ' ')})"
                                  for ref in goal.practise)
                out.append(f"- **{name}** – {games}")
        out.append("")
    return "\n".join(out)


def questions_page():
    from ovos_utils.fakebus import FakeBus
    from ovos_skill_reading_teacher import ReadingTeacherSkill
    ReadingTeacherSkill.lang = property(lambda self: LANG)
    ReadingTeacherSkill.__del__ = lambda self: None
    skill = ReadingTeacherSkill(bus=FakeBus(), skill_id="guide.reading")
    skill.settings["learners_file"] = join(tempfile.mkdtemp(), "learners.json")
    skill.initialize()
    asked = ["What rhymes with cat?", "Does cat rhyme with hat?", "How many syllables are in elephant?",
             "How do you spell rhythm?", "How many letters are in elephant?", "What letter comes after m?",
             "What is a syllable?", "What is a silent letter?"]
    out = ["# Questions it answers", "", "Asked of the assistant at any time – not only in a lesson – the reading "
           "teacher answers these before Wikipedia and the like, and then offers a game. Parents can switch it off "
           "in the control panel (\"Answer questions\").", ""]
    for q in asked:
        a = skill.quick_answer(q)
        if a:
            offer = f" – then: *{line(a['offer'], a.get('offer_data'))}*" if a.get("offer") else ""
            out.append(f"- \"{q}\" → \"{a['answer']}\"{offer}")
    skill.shutdown()
    return "\n".join(out) + "\n"


def index():
    hand = sorted(f for f in os.listdir(GUIDE) if re.match(r"(0\d|2\d)-.*\.md$", f))
    titles = {}
    for f in hand + ["10-games.md", "11-curriculum-map.md", "12-questions.md"]:
        with open(join(GUIDE, f), encoding="utf-8") as fh:
            titles[f] = fh.readline().lstrip("# ").split("{")[0].strip()
    out = ["# Emkay's reading teacher – a guide for teachers and parents", "",
           "**[Download the whole guide as a PDF](emkay-reading-teacher-guide.pdf)** – or read it here:", ""]
    out += [f"{n}. [{titles[f]}]({f})" for n, f in enumerate(sorted(titles), 1)]
    out += ["", "Most of this guide is made from the teacher itself by "
            "[`tools/make_guide.py`](../../tools/make_guide.py), so it says what the teacher really does. "
            "The chapters told in words are the hand-written files here."]
    return "\n".join(out)


CSS = """
@page { size: A4; margin: 18mm 16mm 20mm 16mm; }
body { font-family: "Noto Sans", "DejaVu Sans", Arial, sans-serif; font-size: 10pt; line-height: 1.5; color: #1b2430; }
h1 { font-size: 22pt; color: #0b5c8f; page-break-before: always; margin-top: 0; }
h1:first-of-type { page-break-before: avoid; }
h2 { font-size: 14pt; color: #0b5c8f; margin-top: 16pt; page-break-after: avoid; }
table { border-collapse: collapse; width: 100%; font-size: 8.5pt; margin: 6pt 0 12pt; }
th, td { border: 1px solid #d5dbe3; padding: 3pt 5pt; vertical-align: top; text-align: left; }
th { background: #eef3f8; }
blockquote { margin: 4pt 0; padding: 1pt 10pt; border-left: 3px solid #22a7f0; background: #f5f9fc; }
blockquote p { margin: 1pt 0; }
img { width: 32%; margin: 2pt 0.5%; border-radius: 6px; }
blockquote, tr, img { page-break-inside: avoid; }
"""


def build_pdf():
    import markdown
    from weasyprint import HTML
    files = [join(GUIDE, f) for f in sorted(os.listdir(GUIDE)) if re.match(r"\d\d-.*\.md$", f)]
    text = "\n\n".join(open(f, encoding="utf-8").read() for f in files)
    text = re.sub(r"\{\.\w+\}", "", text)
    html = markdown.markdown(text, extensions=["tables"])
    out = join(GUIDE, "emkay-reading-teacher-guide.pdf")
    HTML(string=f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{html}</body></html>",
         base_url=GUIDE).write_pdf(out)
    print("wrote", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pdf", action="store_true", help="also write the PDF")
    args = ap.parse_args()
    shutil.rmtree(PICS, ignore_errors=True)
    write(join(GUIDE, "10-games.md"), games_page())
    write(join(GUIDE, "11-curriculum-map.md"), map_page())
    write(join(GUIDE, "12-questions.md"), questions_page())
    write(join(GUIDE, "README.md"), index())
    print("wrote", GUIDE)
    if args.pdf:
        build_pdf()
