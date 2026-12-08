"""Dictation: Emkay says a word, the child writes it.

The answer is typed on a device with a keyboard (the teacher asks for a
written answer), or spelled out loud letter by letter ("kå, a, te") where
there is none. The board shows a blank for each letter, never the word.
One letter wrong is nearly right.
"""
from ovos_teacher_core.engine import BOTH, TEXT, Param, Problem, Step, _distance

from ..language import norm
from .base import WordEngine, need


class Dictation(WordEngine):
    id = "dictation"
    grade_from, grade_to = "g1", "g3"
    voice_fit = BOTH
    params = [Param("min_letters", "int", 2, min=1, max=12),
              Param("max_letters", "int", 3, min=1, max=12),
              Param("phonetic", "bool", True)]      # only words written sound by sound
    levels = []  # curriculum/levels/dictation.yaml

    def make(self, params, rng):
        b = self.bank
        pool = [w for w in b.words if params["min_letters"] <= len(w.text) <= params["max_letters"]
                and (b.phonetic(w) or not params["phonetic"]) and w.text.isalpha()]
        need(pool, 4, "words to write")
        word = rng.choice(pool)
        data = {"word": word.text, "blanks": " ".join("_" * len(word.text))}
        hints = [Step("hint_dictation_start", {"start": word.text[0]})]
        if b.phonetic(word):
            hints.insert(0, Step("hint_dictation_sounds", {"sounds": list(word.sounds)}))
        return Problem(question="dictation", data=data, answer=word.text, kind=TEXT,
                       display=data["blanks"],
                       steps=[Step("dictation_spell", {"word": word.text, "spelled": list(word.text)})],
                       hints=hints)

    def near(self, problem, answer) -> bool:
        given, right = norm(answer), norm(problem.answer)
        return len(right) >= 3 and _distance(given, right) == 1
