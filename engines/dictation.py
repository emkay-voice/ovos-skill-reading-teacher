"""Dictation: Emkay says a word – or a short sentence – and the child writes it.

The answer is typed on a device with a keyboard (the teacher asks for a
written answer), or spelled out loud letter by letter ("kå, a, te") where
there is none. The board shows a blank for each letter, never the word.
One letter wrong is nearly right; in a sentence, one word wrong.
"""
from ovos_teacher_core.engine import BOTH, TEXT, Check, Param, Problem, Step, Verdict, _distance

from ..language import norm
from .base import WordEngine, need


class Dictation(WordEngine):
    id = "dictation"
    grade_from, grade_to = "g1", "g3"
    voice_fit = BOTH
    params = [Param("min_letters", "int", 2, min=1, max=12),
              Param("max_letters", "int", 3, min=1, max=12),
              Param("phonetic", "bool", True),      # only words written sound by sound
              Param("sentence_step", "int", 0, min=0, max=10)]   # >0: a sentence from that step instead
    levels = []  # curriculum/levels/dictation.yaml

    def make(self, params, rng):
        b = self.bank
        if params["sentence_step"]:
            return self._sentence(params, rng)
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

    def _sentence(self, params, rng):
        sentences = need(self.bank.sentences.get(params["sentence_step"], []), 4, "sentences to write")
        sentence = rng.choice(sentences)
        blanks = " ".join("_" * len(w.strip(".,!?")) for w in sentence.split())
        return Problem(question="dictation_sentence", data={"sentence": sentence, "blanks": blanks},
                       answer=sentence, kind=TEXT, display=blanks,
                       steps=[Step("dictation_sentence_written", {"sentence": sentence})],
                       hints=[Step("hint_dictation_sentence", {"sentence": sentence})])

    def check(self, problem, answer):
        if problem.question != "dictation_sentence" or answer is None:
            return super().check(problem, answer)
        from .read_sentence import _word_distance, words_of
        off = _word_distance(words_of(answer), words_of(problem.answer))
        if off == 0:
            return Check(Verdict.RIGHT)
        return Check(Verdict.NEARLY if off == 1 else Verdict.WRONG)

    def near(self, problem, answer) -> bool:
        given, right = norm(answer), norm(problem.answer)
        return len(right) >= 3 and _distance(given, right) == 1
