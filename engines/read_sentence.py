"""Read the sentence: a sentence on the screen, read aloud.

Shown, Emkay reads it word by word, each word lighting up as it is said –
like karaoke – and then says it whole. The child's reading is compared word
for word: every word read is right, one word wrong or left out is nearly.

Sentences come in steps (``sentences`` in reading.yaml).
"""
from ovos_teacher_core.engine import SCREEN, TEXT, Check, Param, Problem, Step, Verdict

from ..language import norm
from .base import WordEngine, need


def words_of(text: str):
    return [w for w in norm(text).replace("-", " ").split() if w]


class ReadSentence(WordEngine):
    id = "read_sentence"
    grade_from, grade_to = "g1", "g3"
    voice_fit = SCREEN
    params = [Param("step", "int", 1, min=1, max=10)]
    levels = []  # curriculum/levels/read_sentence.yaml

    def make(self, params, rng):
        sentences = need(self.bank.sentences.get(params["step"], []), 4, f"sentences in step {params['step']}")
        sentence = rng.choice(sentences)
        shown = sentence.split()
        steps = [Step("sentence_word", {"word": w.strip(".,!?")}) for w in shown]
        steps.append(Step("sentence_whole", {"sentence": sentence}))
        return Problem(question="read_sentence", data={"sentence": sentence}, answer=sentence, kind=TEXT,
                       display=sentence, drawing={"kind": "sentence", "words": shown},
                       steps=steps,
                       hints=[Step("hint_sentence_first", {"word": shown[0].strip(".,!?")}),
                              Step("hint_sentence_slow", {})])

    def check(self, problem, answer) -> Check:
        if answer is None:
            return Check(Verdict.WRONG)
        said, right = words_of(answer), words_of(problem.answer)
        off = _word_distance(said, right)
        if off == 0:
            return Check(Verdict.RIGHT)
        if off == 1 and len(right) >= 3:
            return Check(Verdict.NEARLY, "one_word_off")
        return Check(Verdict.WRONG)


def _word_distance(a, b) -> int:
    """Edit distance counted in words."""
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        cur = [i]
        for j, y in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (x != y)))
        prev = cur
    return prev[-1]

