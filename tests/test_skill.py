"""The skill on a fake bus: a learner, a lesson, questions in the pipeline."""
import pytest
from ovos_bus_client.message import Message
from ovos_utils.fakebus import FakeBus

from ovos_skill_reading_teacher import ReadingTeacherSkill


@pytest.fixture
def skill(tmp_path):
    ReadingTeacherSkill.__del__ = lambda self: None
    s = ReadingTeacherSkill(bus=FakeBus(), skill_id="ovos-skill-reading-teacher.test")
    s.settings["learners_file"] = str(tmp_path / "learners.json")
    s.initialize()
    s.said, s.answers = [], []
    s.speak = lambda text, *a, **k: s.said.append(text)
    s.say = lambda text, *a, **k: s.said.append(text)

    def get_response(dialog=None, *a, **k):
        s.said.append(dialog)
        return s.answers.pop(0) if s.answers else None
    s.get_response = get_response
    s.ask_yesno = lambda prompt, *a, **k: (s.said.append(prompt), s.answers.pop(0) if s.answers else None)[1]
    s.wait_for_answer = lambda: s.answers.pop(0) if s.answers else None
    s.gui = None
    yield s
    s.shutdown()


def lang(monkeypatch, value):
    monkeypatch.setattr(ReadingTeacherSkill, "lang", property(lambda self: value))


def test_a_danish_lesson_in_rhymes(skill, monkeypatch):
    lang(monkeypatch, "da-DK")
    skill.answers = ["jeg hedder Ida", "hun er fem år"] + ["ved ikke"] * 12
    skill.handle_lesson(Message("x", {"utterance": "lad os lege rimeleg"}))
    text = " ".join(t for t in skill.said if t)
    assert "Ida" in text and "rim" in text
    learner = skill.progress.learner()
    assert skill.progress.tried(learner, "reading", "rhyme") > 0


def test_an_english_lesson_in_blending(skill, monkeypatch):
    lang(monkeypatch, "en-US")
    skill.progress.add("sam", "k")
    skill.answers = ["I don't know"] * 12
    skill.handle_lesson(Message("x", {"utterance": "let's blend sounds"}))
    text = " ".join(t for t in skill.said if t)
    assert "…" in text                        # the sounds, said one by one
    assert skill.progress.tried(skill.progress.learner(), "reading", "blending") > 0


@pytest.mark.parametrize("lng,said,eid", [
    ("da-DK", "lad os lege rim", "rhyme"),
    ("da-DK", "lad os klappe stavelser", "syllables"),
    ("da-DK", "lad os lege første lyd", "sounds"),
    ("da-DK", "lad os trække lyde sammen", "blending"),
    ("da-DK", "lad os lege lydlege", None),
    ("en-US", "let's play the rhyming game", "rhyme"),
    ("en-US", "let's practise first sounds", "sounds"),
    ("en-US", "let's clap syllables", "syllables"),
    ("en-US", "let's play blending", "blending"),
])
def test_games_are_found_in_what_is_said(skill, monkeypatch, lng, said, eid):
    lang(monkeypatch, lng)
    assert skill.topic_in(said) == eid


def test_sounds_are_said_and_written(skill):
    assert skill.say_value(["s", "o", "l"], "sounds", "da-DK") == "sss … o … lll"
    assert skill.write_value(["s", "o", "l"], "sounds", "da-DK") == "s – o – l"
    assert skill.say_value(["m", "s"], "sound_options", "da-DK") == "mmm, som i mor eller sss, som i sol"
    assert skill.say_value(["mus", "hus", "sol"], "words", "da-DK") == "mus, hus eller sol"
    assert skill.say_value("yes", "answer", "en-US") == "yes"
    assert skill.say_value(["sh", "i", "p"], "sounds", "en-US") == "shhh … i … p"


def test_what_rhymes_is_answered_in_the_pipeline(skill, monkeypatch):
    lang(monkeypatch, "da-DK")
    qa = skill.quick_answer("hvad rimer på kat")
    assert qa["answer"] and "hat" in qa["answer"] and qa["conf"] >= 0.9
    assert qa["offer"] == "qa_offer_rhyme" and qa["engine"] == "rhyme"
    qa = skill.quick_answer("hvor mange stavelser er der i elefant")
    assert "3" in qa["answer"] and "e … le … fant" in qa["answer"]
    qa = skill.quick_answer("hvordan staves kat")
    assert "kå, a, te" in qa["answer"]
    assert skill.quick_answer("hvad er klokken") is None


def test_a_word_is_explained(skill, monkeypatch):
    lang(monkeypatch, "en-US")
    assert skill.concept("what is a syllable") == ("syllable", "syllables")
    assert skill.concept("what is a vowel") == ("vowel", None)
    qa = skill.quick_answer("what is a syllable")
    assert "piece of a word" in qa["answer"]


def test_yes_to_the_offer_starts_the_game(skill, monkeypatch):
    lang(monkeypatch, "da-DK")
    skill.progress.add("ida", "p4")
    skill.answers = ["ved ikke"] * 12
    skill.after_answer({"engine": "rhyme"})
    assert skill.progress.tried(skill.progress.learner(), "reading", "rhyme") > 0


def test_answering_can_be_switched_off(skill, monkeypatch):
    lang(monkeypatch, "da-DK")
    skill.settings["answer_questions"] = False
    assert skill.quick_answer("hvad rimer på kat") is None


def test_a_language_without_words_borrows_english(skill):
    assert skill.reading("sv-SE").lang == "en-US"


def test_without_a_screen_the_screen_games_are_left_out(skill, monkeypatch):
    lang(monkeypatch, "da-DK")
    skill.settings["show_board"] = False            # "write on the screen" off: a device without one
    learner = skill.progress.add("emil", "g1")
    for _ in range(5):
        eid, _, _ = skill.choose(learner)
        assert skill.engines[eid].voice_fit != "screen"
    skill.answers = ["ved ikke"] * 12
    skill.handle_lesson(Message("x", {"utterance": "lad os læse ord"}))
    assert "skærm" in " ".join(t for t in skill.said if t)


def test_dictation_asks_for_a_written_answer(skill, monkeypatch):
    lang(monkeypatch, "da-DK")
    sent = []
    skill.bus.on("speak", lambda m: sent.append(m))
    del skill.say                                   # the real say, onto the bus
    from ovos_teacher_core.lesson import Lesson
    skill._session = Lesson(skill._teacher(), skill.progress.add("ida", "g1"), "dictation")
    skill._session.problem(skill.engines["dictation"], "short")
    skill.say("Skriv ordet sol.", expect_response=True)
    assert sent[-1].data.get("answer_mode") == "either"
    skill._session = None


def test_more_questions_in_the_pipeline(skill, monkeypatch):
    lang(monkeypatch, "da-DK")
    assert "Ja" in skill.quick_answer("rimer kat og hat")["answer"]
    no = skill.quick_answer("rimer kat og sol")["answer"]
    assert no.startswith("Nej") and "rimer på" in no
    assert "5" in skill.quick_answer("hvor mange bogstaver er der i hoppe")["answer"]
    assert skill.quick_answer("hvilket bogstav kommer efter m")["answer"] == "Efter æm kommer æn."
    assert skill.quick_answer("hvordan staves sol")["offer"] == "qa_offer_spell"
    lang(monkeypatch, "en-US")
    assert skill.quick_answer("what letter comes before b")["answer"] == "Before bee comes ay."
    assert skill.quick_answer("what letter comes after b")["answer"] == "After bee comes see."
    assert skill.concept("what is a silent letter") == ("silent_letter", "spelling")


def test_parents_get_the_whole_picture_as_a_pdf(skill, monkeypatch):
    lang(monkeypatch, "da-DK")
    skill.progress.add("ida", "k")
    skill.answers = ["ved ikke"] * 12
    skill.handle_lesson(Message("x", {"utterance": "lad os rime"}))
    replies = []
    skill.bus.on("ovos.teacher.reading.report.response", lambda m: replies.append(m))
    skill.handle_panel_report(Message("ovos.teacher.reading.report", {"name": "Ida"}))
    import base64
    assert base64.b64decode(replies[-1].data["pdf"]).startswith(b"%PDF")
    assert replies[-1].data["file"].startswith("læsning")


def test_sounds_as_phonemes_where_the_voice_takes_them(skill):
    skill.settings["sounds_as_phonemes"] = True
    assert skill.say_value(["s", "o", "l"], "sounds", "da-DK") == "[[sːː]] … [[oː]] … [[lːː]]"
    assert skill.write_value(["s", "o", "l"], "sounds", "da-DK") == "s – o – l"     # the board: letters
    skill.settings["sounds_as_phonemes"] = False
    assert skill.say_value(["s", "o", "l"], "sounds", "da-DK") == "sss … o … lll"
    skill.settings["sounds_as_phonemes"] = "auto"                              # the tests' TTS takes none
    assert skill.say_value(["s"], "sounds", "da-DK") == "sss"
