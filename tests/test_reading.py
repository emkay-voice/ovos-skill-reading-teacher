"""The reading teacher: engines, words, texts, curriculum – and answers heard."""
from os.path import dirname, join

import pytest

from ovos_teacher_core import curriculum
from ovos_teacher_core.speech import AnswerReader
from ovos_teacher_core.testing import check_curriculum, check_dialogs, check_engine, check_locale

from ovos_skill_reading_teacher import language
from ovos_skill_reading_teacher.answers import Reading
from ovos_skill_reading_teacher.engines import all_engines

ROOT = dirname(dirname(__file__))
LOCALE, CURRICULUM = join(ROOT, "locale"), join(ROOT, "curriculum")
LANGS = ["da-DK", "en-US"]


def engines(lang):
    es = all_engines(lambda: language.load(LOCALE, lang))
    curriculum.load(CURRICULUM, es)
    return es


def by_id(lang):
    return {e.id: e for e in engines(lang)}


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("eid", ["rhyme", "syllables", "sounds", "blending"])
def test_engine(lang, eid):
    assert check_engine(by_id(lang)[eid], seeds=300) == []


@pytest.mark.parametrize("lang", LANGS)
def test_texts(lang):
    assert check_dialogs(engines(lang), LOCALE, [lang]) == []


def test_every_language_has_the_same_files():
    assert check_locale(LOCALE, LANGS) == []


def test_curriculum():
    assert check_curriculum(CURRICULUM, engines("da-DK")) == []


@pytest.mark.parametrize("lang", LANGS)
def test_the_words_hold_together(lang):
    b = language.load(LOCALE, lang)
    assert not b.reviewed                      # beta until someone who speaks it has looked
    for w in b.words:
        if w.rhyme:
            assert b.rhymes(w), f"{w.text} rhymes with nothing"
        if w.syllables:
            assert "".join(w.syllables) == w.text, f"{w.text}: syllables {w.syllables}"
    for s in b.sounds.values():
        assert s.say and s.written
    # a word that is also a command ("stop", "ja") would end the lesson
    commands = {p for phrases in AnswerReader(lang, None, [LOCALE]).vocab.values() for p in phrases}
    assert not commands & {w.text for w in b.words}


def test_engines_know_no_language():
    # the same engine, two languages: only the word list differs
    da, en = by_id("da-DK")["rhyme"], by_id("en-US")["rhyme"]
    words_da = {w.text for w in language.load(LOCALE, "da-DK").words}
    words_en = {w.text for w in language.load(LOCALE, "en-US").words}
    assert da.generate("find", 1).data["target"] in words_da
    assert en.generate("find", 1).data["target"] in words_en


def test_rhymes():
    b = language.load(LOCALE, "da-DK")
    assert b.alike("hus", "mus") and b.alike("hest", "gæst")     # the list knows gæst
    assert b.alike("hus", "trus")                                 # made-up words rhyme too
    assert not b.alike("hus", "hat") and not b.alike("hus", "hus")
    e = language.load(LOCALE, "en-US")
    assert e.alike("cake", "bake") and e.alike("bear", "chair") and not e.alike("cat", "car")


def test_syllables_and_spelling():
    b = language.load(LOCALE, "da-DK")
    assert b.count("elefant") == 3 and b.count("mariehøne") == 5
    assert b.guess_syllables("banan") == 2
    assert b.spell("kat") == ["kå", "a", "te"]
    e = language.load(LOCALE, "en-US")
    assert e.guess_syllables("cake") == 1 and e.guess_syllables("apple") == 2


def test_only_words_written_sound_by_sound_are_blended():
    e = language.load(LOCALE, "en-US")
    assert e.phonetic(e.word("ship")) and not e.phonetic(e.word("cat"))   # cat is written with c


# ---- answers heard ----------------------------------------------------------

def problem(lang, eid, level, seed=3):
    return by_id(lang)[eid].generate(level, seed)


def test_a_rhyme_found_in_a_sentence():
    rd = Reading(LOCALE, "da-DK")
    e = by_id("da-DK")["rhyme"]
    p = e.generate("find", 3)
    target = p.data["target"]
    rhyme = language.load(LOCALE, "da-DK").rhymes(language.load(LOCALE, "da-DK").word(target))[0].text
    heard = rd.answer(f"jeg tror det er {rhyme}", p, e)
    assert heard == rhyme and e.check(p, heard).right
    assert e.check(p, target).mistake == "same_word"


def test_choices_by_word_or_by_place():
    rd = Reading(LOCALE, "da-DK")
    p = problem("da-DK", "rhyme", "pick_of_three")
    assert rd.answer(p.answer, p) == p.answer
    assert rd.answer("den første", p) == p.choices[0]
    assert rd.answer("det sidste", p) == p.choices[-1]
    en = Reading(LOCALE, "en-US")
    p = problem("en-US", "rhyme", "pick_of_three")
    assert en.answer("the second one", p) == p.choices[1]


def test_yes_and_no_to_a_rhyme():
    rd = Reading(LOCALE, "da-DK")
    p = problem("da-DK", "rhyme", "hear")
    assert rd.answer("de rimer ikke", p) == "no"
    assert rd.answer("de rimer", p) == "yes"


def test_a_sound_is_chosen_by_name_or_by_its_example_word():
    rd = Reading(LOCALE, "da-DK")
    e = by_id("da-DK")["sounds"]
    p = e.generate("first_sound", 5)
    s = rd.bank.sounds[p.answer]
    assert rd.answer(f"som i {s.example}", p) == p.answer
    assert rd.answer(s.say, p) == p.answer
    assert e.check(p, rd.answer(s.example, p)).right


def test_syllables_are_counted_in_words_or_digits():
    rd = Reading(LOCALE, "da-DK")
    p = problem("da-DK", "syllables", "up_to_3")
    assert rd.answer("tre", p) == 3 and rd.answer("3 klap", p) == 3


def test_blending_one_sound_off_is_nearly():
    e = by_id("da-DK")["blending"]
    for seed in range(50):
        p = e.generate("short_words", seed)
        if p.nearly:
            assert e.check(p, p.nearly[0]).verdict == "nearly"
            return
    pytest.fail("no word with a neighbour one sound away")


# ---- questions asked of the whole assistant ----------------------------------

@pytest.mark.parametrize("lang,said,kind,word", [
    ("da-DK", "hvad rimer på kat", "rhyme", "kat"),
    ("da-DK", "Hvor mange stavelser er der i elefant?", "syllables", "elefant"),
    ("da-DK", "hvordan deler man ordet elefant", "syllables", "elefant"),
    ("da-DK", "hvordan staves rytme", "spell", "rytme"),
    ("en-US", "what rhymes with cat", "rhyme", "cat"),
    ("en-US", "how many syllables are in hippopotamus", "syllables", "hippopotamus"),
    ("en-US", "how do you spell the word rhythm", "spell", "rhythm"),
])
def test_questions_are_recognised(lang, said, kind, word):
    assert Reading(LOCALE, lang).question(said) == {"kind": kind, "word": word}


def test_other_questions_are_left_alone():
    rd = Reading(LOCALE, "da-DK")
    assert rd.question("hvad er klokken") is None
    assert rd.question("hvad er hovedstaden i norge") is None


def test_rhymes_for_unknown_words_are_written_alike():
    rd = Reading(LOCALE, "da-DK")
    assert rd.rhymes_for("kat") == (["glat", "hat", "rat", "skat"], True)
    found, sure = rd.rhymes_for("plus")       # not on the list: written alike
    assert "hus" in found and not sure
