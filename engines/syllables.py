"""Syllables: "Clap the word *elephant*. How many syllables?"

The child claps and says the number. The worked answer claps it out loud:
"el – e – phant: three claps".
"""
from ovos_teacher_core.engine import NUMBER, Param, Problem, Step

from .base import WordEngine, need


class Syllables(WordEngine):
    id = "syllables"
    grade_from, grade_to = "p4", "g2"
    params = [Param("min_syllables", "int", 1, min=1, max=6),
              Param("max_syllables", "int", 3, min=1, max=6)]
    levels = []  # curriculum/levels/syllables.yaml

    def make(self, params, rng):
        pool = [w for w in self.bank.words if w.syllables and
                params["min_syllables"] <= len(w.syllables) <= params["max_syllables"]]
        need(pool, 4, "words with their syllables")
        word = rng.choice(pool)
        n = len(word.syllables)
        data = {"word": word.text, "parts": list(word.syllables), "count": n}
        p = Problem(question="syllables", data=data, answer=n, kind=NUMBER,
                    display=f"{word.text} → ?", drawing={"kind": "syllables", "parts": list(word.syllables)},
                    steps=[Step("syllables_clap", data)],
                    hints=[Step("hint_syllables_slow", {"word": word.text}),
                           Step("hint_syllables_first", {"word": word.text, "part": word.syllables[0]})])
        p.add_mistake(n + 1, "one_too_many", nearly=True)
        if n > 1:
            p.add_mistake(n - 1, "one_too_few", nearly=True)
        p.add_mistake(len(word.text), "counted_letters")
        return p
