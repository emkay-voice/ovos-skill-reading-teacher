"""Hearing the child's answer, and answering questions asked of the assistant.

The child always answers with whole words or a choice – "mus", "den første",
"ja", "som i sol" – never with a single sound, which speech recognition
hears badly. Everything a language needs (filler words, "the first one",
the question patterns) is in the teacher's locale.
"""
import re
from typing import Optional

from ovos_teacher_core.engine import CHOICE, NUMBER, TEXT
from ovos_teacher_core.skill import default_parse

from . import language
from .engines.letters import LETTER
from .language import norm

#: answers given in writing: typed, or spelled out loud
WRITTEN = {"dictation", "dictation_sentence", "spelling_write"}
ORDINALS = (("choice_first", 0), ("choice_second", 1), ("choice_third", 2), ("choice_last", -1))


#: the questions asked of the whole assistant, most particular first
KINDS = ("rhyme_pair", "rhyme", "syllables", "letter_count", "letter_after", "letter_before", "spell")


class Reading:
    """One language's way of hearing answers and questions."""

    def __init__(self, locale_root: str, lang: str):
        self.lang = lang
        self.root = locale_root
        self.bank = language.load(locale_root, lang)

    def vocab(self, name):
        return language.vocab(self.root, self.lang, name)

    def _has(self, text: str, name: str) -> bool:
        t = f" {norm(text)} "
        return any(f" {norm(p)} " in t for p in self.vocab(name))

    # ---- answers in a lesson -----------------------------------------------
    def answer(self, utterance: str, problem, engine=None):
        """What the child answered, as the engine checks it – or None."""
        if problem is None or problem.kind == NUMBER:
            return default_parse(utterance, problem, self.lang)
        text = norm(utterance)
        if not text:
            return None
        if problem.kind == CHOICE:
            return self._choice(utterance, problem)
        if problem.kind == TEXT:
            if problem.question in ("read_sentence", "dictation_sentence"):
                return text                                  # the whole sentence, read
            if problem.question in WRITTEN:
                spelled = self.bank.spelled(utterance)     # spelled out loud: "kå, a, te"
                if spelled:
                    return spelled
            said = text.split()
            if engine is not None:
                for w in reversed(said):           # the word that is right, if one is ("på" too)
                    if engine.check(problem, w).right:
                        return w
            words = [w for w in said if w not in set(self.vocab("filler"))] or said
            return words[-1]
        return text

    def _choice(self, utterance, problem):
        choices = list(problem.choices)
        if choices == ["yes", "no"]:
            # "de rimer ikke" / "de rimer" – ja and nej are heard by teacher-core
            if self._has(utterance, "rhyme_no"):
                return "no"
            if self._has(utterance, "rhyme_yes"):
                return "yes"
            return None
        for name, i in ORDINALS:
            if self._has(utterance, name) and len(choices) > abs(i) - (i < 0):
                return choices[i]
        if problem.data.get("by_place"):
            # the words are on the screen: only where it is, or (spelling) the
            # letters said out loud or typed, tells which the child means
            if problem.question == "spelling_choose":
                said = self.bank.spelled(utterance) or norm(utterance)
                return said if said in choices else None
            return None
        if all(c.startswith(LETTER) for c in choices):
            found = self.bank.letter_heard(utterance, [c[len(LETTER):] for c in choices])
            return LETTER + found if found else None
        if all(c in self.bank.sounds for c in choices) and problem.question.endswith(("_letter", "_middle")):
            return self.bank.sound_heard(utterance, choices)
        said = f" {norm(utterance)} "
        found = [(said.rfind(f" {norm(c)} "), c) for c in choices if f" {norm(c)} " in said]
        return max(found)[1] if found else None     # the last one said ("ice cream" too)

    # ---- questions asked of the whole assistant ----------------------------
    def question(self, utterance: str) -> Optional[dict]:
        """("rhyme" | "syllables" | "spell", word) for "hvad rimer på kat",
        "hvor mange stavelser er der i elefant", "hvordan staves rytme"."""
        text = re.sub(r"[^\w\s-]", "", (utterance or "").lower()).strip()
        for kind in KINDS:
            for rx in language.templates(self.root, self.lang, f"qa_{kind}"):
                m = rx.search(text)
                if m:
                    return {"kind": kind, **m.groupdict()}
        return None

    def rhymes_for(self, word: str, most: int = 5):
        """Rhymes for a word from the list – (words, sure)."""
        b = self.bank
        w = b.word(word)
        if w and w.rhyme:
            found = b.rhymes(w)
        else:
            found = [x for x in b.words if b.alike(word, x.text)]
        found.sort(key=lambda x: (b.count(x), x.text))
        return [x.text for x in found[:most]], bool(w and w.rhyme)

    def concept(self, utterance: str) -> Optional[str]:
        """The word asked about – "hvad er en stavelse" – or None."""
        for concept in ("rhyme", "syllable", "vowel", "consonant", "silent_letter"):
            if self._has(utterance, f"concept_{concept}"):
                return concept
        return None
