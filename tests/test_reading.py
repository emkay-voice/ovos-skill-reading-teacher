"""The reading teacher: engines, words, texts, curriculum – and answers heard."""
from os.path import dirname, join

import pytest

from ovos_teacher_core import curriculum
from ovos_teacher_core.speech import AnswerReader
from ovos_teacher_core.testing import check_curriculum, check_dialogs, check_engine, check_locale

from ovos_skill_reading_teacher import language
from ovos_skill_reading_teacher.language import norm
from ovos_skill_reading_teacher.answers import Reading
from ovos_skill_reading_teacher.engines import all_engines

ROOT = dirname(dirname(__file__))
LOCALE, CURRICULUM = join(ROOT, "locale"), join(ROOT, "curriculum")
LANGS = ["da-DK", "en-US", "sv-SE", "nb-NO", "de-DE", "nl-NL", "fr-FR", "es-ES", "ca-ES", "gl-ES", "eu-ES", "it-IT", "pt-PT", "pt-BR"]


def engines(lang):
    es = all_engines(lambda: language.load(LOCALE, lang))
    curriculum.load(CURRICULUM, es)
    return es


def by_id(lang):
    return {e.id: e for e in engines(lang)}


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("eid", ["rhyme", "syllables", "sounds", "blending", "segmenting", "letters", "read_word", "dictation",
                                 "common_words", "spelling", "read_sentence",
                                 "listening", "comprehension"])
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
        assert w.rhyme is None or isinstance(w.rhyme, str), f"{w.text}: rhyme {w.rhyme!r} (quote it in YAML)"
        if w.rhyme:
            assert b.rhymes(w), f"{w.text} rhymes with nothing"
        if w.syllables:
            assert "".join(w.syllables) == w.text, f"{w.text}: syllables {w.syllables}"
    for s in b.sounds.values():
        assert s.say and s.written and s.ipa
    # a word that is also a command ("stop", "ja") would end the lesson
    commands = {p for phrases in AnswerReader(lang, None, [LOCALE]).vocab.values() for p in phrases}
    assert not commands & {w.text for w in b.words}
    assert not commands & {w for ws in b.common_words.values() for w in ws}
    assert not commands & {x for r in b.spelling_rules for pair in r.words for x in pair}
    reader = AnswerReader(lang, lambda u, p, l: u, [LOCALE])
    for sentences in b.sentences.values():
        for sentence in sentences:           # read aloud, a sentence must not sound like "stop" or "yes"
            assert reader.command(sentence) is None, sentence
    for story in b.stories:
        assert len(story.questions) >= 2
        for q in story.questions:
            assert q.source < len(story.text) and len(q.others) >= 1
            assert not commands & {norm(x) for x in (q.answer, *q.others)}
    for r in b.spelling_rules:
        assert r.explain and len(r.words) >= 4
        assert all(right != wrong for right, wrong in r.words)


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
    assert b.spelled("kå a te") == "kat" and b.spelled("kat") is None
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
    ("da-DK", "hvor mange bogstaver er der i elefant", "letter_count", "elefant"),
    ("da-DK", "hvilket bogstav kommer efter m", "letter_after", "m"),
    ("en-US", "what letter comes before d", "letter_before", "d"),
])
def test_questions_are_recognised(lang, said, kind, word):
    assert Reading(LOCALE, lang).question(said) == {"kind": kind, "word": word}


def test_two_words_in_one_question():
    assert Reading(LOCALE, "da-DK").question("rimer kat og hat") == {"kind": "rhyme_pair", "word": "kat", "other": "hat"}
    assert Reading(LOCALE, "en-US").question("does cat rhyme with hat") == {"kind": "rhyme_pair", "word": "cat",
                                                                          "other": "hat"}


def test_other_questions_are_left_alone():
    rd = Reading(LOCALE, "da-DK")
    assert rd.question("hvad er klokken") is None
    assert rd.question("hvad er hovedstaden i norge") is None


def test_rhymes_for_unknown_words_are_written_alike():
    rd = Reading(LOCALE, "da-DK")
    assert rd.rhymes_for("kat") == (["glat", "hat", "rat", "skat"], True)
    found, sure = rd.rhymes_for("plus")       # not on the list: written alike
    assert "hus" in found and not sure


# ---- letters, reading words, dictation --------------------------------------

def test_a_letter_by_name_or_example_word():
    rd = Reading(LOCALE, "da-DK")
    e = by_id("da-DK")["letters"]
    p = e.generate("first_six", 4)
    letter = p.answer.split(":")[1]
    assert rd.answer(rd.bank.letters[letter], p) == p.answer
    assert rd.answer(f"som i {rd.bank.letter_examples[letter]}", p) == p.answer


def test_any_word_with_the_letter_counts():
    e = by_id("da-DK")["letters"]
    p = e.generate("words_for_letters", 2)
    letter = p.data["letter"]
    assert e.check(p, letter + "xyz").right
    assert not e.check(p, "zzz" if letter != "z" else "yyy").right


def test_b_for_d_is_the_classic_mix_up():
    e = by_id("en-US")["letters"]
    for seed in range(200):
        p = e.generate("words_for_all", seed)
        if p.data["letter"] == "d":
            assert e.check(p, "bed").mistake == "looks_alike_word"
            return
    pytest.fail("no d")


def test_reading_a_word_lights_its_sounds():
    e = by_id("en-US")["read_word"]
    p = e.generate("two_and_three", 1)
    assert p.drawing["kind"] == "word" and "".join(p.drawing["parts"]) == p.answer
    assert len(p.steps) == len(p.drawing["parts"]) + 1      # one per sound, then the word


def test_dictation_spelled_out_loud():
    rd = Reading(LOCALE, "da-DK")
    e = by_id("da-DK")["dictation"]
    p = e.generate("short", 3)
    spoken = " ".join(rd.bank.letters[c] for c in p.answer)
    assert rd.answer(spoken, p, e) == p.answer
    assert p.display == " ".join("_" * len(p.answer))       # never the word itself
    wrong = p.answer[:-1] + ("a" if p.answer[-1] != "a" else "e")
    assert e.check(p, wrong).verdict == "nearly"


def test_the_board_draws_letters_and_words():
    from ovos_skill_reading_teacher import drawing
    svg = drawing.draw({"drawing": {"kind": "letter", "text": "m"}, "current": "Hvilket bogstav?", "asking": True})
    assert ">m</text>" in svg
    svg = drawing.draw({"drawing": {"kind": "word", "parts": ["s", "o", "l"]}, "step": 1, "current": "o"})
    assert svg.count("<rect") == 2 + 2        # the frame, and two sounds lit
    assert drawing.draw({"title": "x"}) is None


# ---- common words and spelling rules -----------------------------------------

def test_common_words_are_found_by_place_only():
    rd = Reading(LOCALE, "da-DK")
    p = problem("da-DK", "common_words", "first_find")
    assert rd.answer("den " + ["første", "anden", "tredje"][p.data["place"] - 1], p) == p.answer
    assert rd.answer(p.answer, p) is None              # saying the word back tells nothing


def test_spelling_by_place_or_spelled_out():
    rd = Reading(LOCALE, "da-DK")
    e = by_id("da-DK")["spelling"]
    p = e.generate("first_choose", 2)
    i = p.choices.index(p.answer)
    assert rd.answer(["den første", "den anden"][i], p) == p.answer
    assert rd.answer(" ".join(rd.bank.letters[c] for c in p.answer), p) == p.answer
    wrong = [c for c in p.choices if c != p.answer][0]
    assert e.check(p, wrong).mistake == "spelling_rule"
    assert p.data["rule"]                              # the rule, said in the language


def test_a_data_package_adds_words():
    ours = {"words": {"sol": {"rhyme": "ol"}}, "common_words": {1: ["og"]}}
    extra = {"words": {"sol": {"rhyme": "x"}, "stol": {"rhyme": "ol"}}, "common_words": {1: ["og", "i"], 4: ["dog"]},
             "credits": ["Words from somewhere (CC BY)"]}
    merged = language.merge(ours, extra)
    assert merged["words"]["sol"] == {"rhyme": "ol"} and "stol" in merged["words"]     # ours win
    assert merged["common_words"] == {1: ["og", "i"], 4: ["dog"]}
    assert language.Bank(merged).credits == ["Words from somewhere (CC BY)"]


def test_a_sentence_is_read_word_for_word():
    rd = Reading(LOCALE, "da-DK")
    e = by_id("da-DK")["read_sentence"]
    p = e.generate("longer", 1)
    heard = rd.answer(p.answer.lower().rstrip("."), p, e)
    assert e.check(p, heard).right
    words = heard.split()
    assert e.check(p, " ".join(words[:-1])).verdict == "nearly"          # one word left out
    assert not e.check(p, " ".join(words[:2])).right
    assert len(p.steps) == len(p.drawing["words"]) + 1                   # word by word, then whole


def test_a_story_and_a_question():
    rd = Reading(LOCALE, "en-US")
    e = by_id("en-US")["listening"]
    for seed in range(40):
        p = e.generate("longer", seed)
        assert p.answer in p.choices and p.data["story"] and p.data["ask"]
        assert rd.answer(f"I think it's {p.answer}", p) == p.answer
        for wrong, mistake in p.mistakes.items():
            assert mistake in ("wrong_part", "not_in_story")
    assert by_id("en-US")["listening"].voice_fit == "voice"         # heard: no screen needed
    assert by_id("en-US")["comprehension"].voice_fit == "screen"    # read: on the screen


# ---- splitting words, more on the screen, sentences to write, fairy tales ------

def test_counting_sounds_not_letters():
    e = by_id("en-US")["segmenting"]
    for seed in range(100):
        p = e.generate("count_longer", seed)
        if p.data["word"] == "fish":                    # f i sh: three sounds, four letters
            assert p.answer == 3 and e.check(p, 4).mistake == "one_sound_too_many"
            return
    p = e.generate("count_short", 0)
    assert p.answer == len(p.data["sounds"])


def test_the_middle_sound():
    rd = Reading(LOCALE, "da-DK")
    e = by_id("da-DK")["segmenting"]
    p = e.generate("middle", 3)
    word = rd.bank.word(p.data["word"])
    assert p.answer == word.sounds[1]
    assert rd.answer(f"som i {rd.bank.sounds[p.answer].example}", p) == p.answer


def test_the_screen_hides_what_is_asked():
    from ovos_skill_reading_teacher import drawing
    p = by_id("da-DK")["blending"].generate("short_words", 1)
    hidden = drawing.draw({"drawing": p.drawing, "step": -1})
    assert p.answer not in hidden and "<rect" in hidden            # blanks, not the word
    p = by_id("da-DK")["syllables"].generate("up_to_3", 1)
    whole = drawing.draw({"drawing": p.drawing, "step": -1})
    clapped = drawing.draw({"drawing": p.drawing, "step": 0})
    assert whole.count("<path") == 0 and clapped.count("<path") == len(p.drawing["parts"])   # an arc a clap


def test_a_sentence_to_write():
    rd = Reading(LOCALE, "en-US")
    e = by_id("en-US")["dictation"]
    p = e.generate("short_sentences", 2)
    assert "_" in p.display and p.answer not in p.display
    heard = rd.answer(p.answer.lower(), p, e)
    assert e.check(p, heard).right
    assert e.check(p, " ".join(heard.split()[1:])).verdict == "nearly"


@pytest.mark.parametrize("lang", LANGS)
def test_fairy_tales_retold(lang):
    b = language.load(LOCALE, lang)
    tales = [s for s in b.stories if s.step == 3]
    assert len(tales) == 5
    p = by_id(lang)["listening"].generate("fairy_tales", 0)
    assert p.data["title"] in [t.title for t in tales]


@pytest.mark.parametrize("lang", LANGS)
def test_no_word_is_listed_twice(lang):
    # YAML keeps the last of two keys that are the same, silently
    import yaml

    class Strict(yaml.SafeLoader):
        pass

    def mapping(loader, node, deep=False):
        keys = [loader.construct_object(k, deep=deep) for k, _ in node.value]
        twice = {k for k in keys if keys.count(k) > 1}
        assert not twice, f"{lang}: listed twice: {sorted(map(str, twice))}"
        return yaml.SafeLoader.construct_mapping(loader, node, deep)

    Strict.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
    with open(join(LOCALE, lang, "reading.yaml"), encoding="utf-8") as f:
        yaml.load(f, Loader=Strict)
