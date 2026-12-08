"""Rhymes: hearing them, picking them, finding them.

* ``hear`` – "Do *sun* and *fun* rhyme?" (yes or no)
* ``pick`` – "Which word rhymes with *cat*: *dog*, *hat* or *car*?"
* ``find`` – "Say a word that rhymes with *bed*." Any rhyme counts, made-up
  ones too, as in any rhyming game – only the word itself does not.
"""
from ovos_teacher_core.engine import CHOICE, TEXT, Check, Param, Problem, Step, Verdict

from .base import WordEngine, need, pick


class Rhyme(WordEngine):
    id = "rhyme"
    grade_from, grade_to = "p4", "g1"
    params = [Param("mode", "choice", "pick", choices=["hear", "pick", "find"]),
              Param("options", "int", 2, min=2, max=3),
              Param("tricky", "bool", False),          # wrong options start like the word
              Param("max_syllables", "int", 1, min=1, max=4)]
    levels = []  # curriculum/levels/rhyme.yaml

    def _pool(self, params):
        b = self.bank
        short = [w for w in b.words if w.rhyme and b.count(w) <= params["max_syllables"]]
        return [w for w in short if any(r in short for r in b.rhymes(w))], short

    def make(self, params, rng):
        b = self.bank
        pool, short = self._pool(params)
        need(pool, 2, "rhyming words")
        target = rng.choice(pool)
        rhymes = [w for w in b.rhymes(target) if w in short]
        others = [w for w in short if w != target and not b.alike(target.text, w.text)]
        need(others, params["options"], "words that don't rhyme")
        same_start = [w for w in others if w.text[0] == target.text[0]]
        return getattr(self, "_" + params["mode"])(params, rng, target, rhymes, others, same_start)

    def _hear(self, params, rng, target, rhymes, others, same_start):
        rhyming = rng.random() < 0.5
        if rhyming:
            other = rng.choice(rhymes)
        else:
            other = rng.choice(same_start if params["tricky"] and same_start else others)
        data = {"a": target.text, "b": other.text}
        p = Problem(question="rhyme_hear", data=data, answer="yes" if rhyming else "no", kind=CHOICE,
                    choices=["yes", "no"], display=f"{target.text} ~ {other.text} ?",
                    hints=[Step("hint_rhyme_listen", data)])
        if rhyming:
            p.steps = [Step("rhyme_same", data)]
            p.add_mistake("no", "missed_rhyme")
        else:
            example = rng.choice(rhymes)
            p.steps = [Step("rhyme_different", {**data, "example": example.text})]
            starts_alike = other.text[0] == target.text[0]
            p.add_mistake("yes", "same_start_hear" if starts_alike else "not_a_rhyme_hear")
        return p

    def _pick(self, params, rng, target, rhymes, others, same_start):
        right = rng.choice(rhymes)
        wrong = []
        if params["tricky"] and same_start:
            wrong.append(rng.choice(same_start))
        wrong += pick(rng, others, params["options"] - 1 - len(wrong), avoid=wrong)
        options = [right, *wrong]
        rng.shuffle(options)
        words = [w.text for w in options]
        p = Problem(question="rhyme_pick", data={"target": target.text, "words": words},
                    answer=right.text, kind=CHOICE, choices=words,
                    display=f"{target.text} ~ ?  ({', '.join(words)})",
                    steps=[Step("rhyme_pick", {"target": target.text, "answer": right.text})],
                    hints=[Step("hint_rhyme_end", {"target": target.text})])
        for w in wrong:
            p.add_mistake(w.text, "same_start" if w.text[0] == target.text[0] else "not_a_rhyme")
        return p

    def _find(self, params, rng, target, rhymes, others, same_start):
        example = rng.choice(rhymes)
        shown = [example] + pick(rng, rhymes, 2, avoid=[example])
        p = Problem(question="rhyme_find", data={"target": target.text, "example": example.text},
                    answer=example.text, kind=TEXT,
                    accepted=[w.text for w in self.bank.rhymes(target) if w != example],
                    display=f"{target.text} ~ ?",
                    steps=[Step("rhyme_find", {"target": target.text, "rhymes": [w.text for w in shown]})],
                    hints=[Step("hint_rhyme_swap", {"target": target.text}),
                           Step("hint_rhyme_start", {"target": target.text, "start": example.text[0]})])
        p.add_mistake(target.text, "same_word")
        return p

    def check(self, problem, answer) -> Check:
        result = super().check(problem, answer)
        if not result.right and problem.question == "rhyme_find" and not result.mistake \
                and self.bank.alike(problem.data["target"], str(answer)):
            return Check(Verdict.RIGHT)       # a rhyme that isn't on the list
        return result
