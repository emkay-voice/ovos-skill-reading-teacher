"""Spelling rules: double consonants, silent letters, endings – each
language's own (``spelling_rules`` in reading.yaml).

* ``choose`` – "How do you spell *hoppe*: h-o-p-p-e or h-o-p-e?" Both are
  spelled out and shown; the child says "the first one" or spells it.
* ``write`` – the word is said and the child writes it (typed, or spelled
  out loud). The typical misspelling gets the rule, explained.

Rules come in steps (1 first); a level takes the rules of some steps. The
rule's explanation is a sentence in the language, from the data – the engine
only passes it on.
"""
from ovos_teacher_core.engine import BOTH, CHOICE, TEXT, Param, Problem, Step, _distance

from ..language import norm
from .base import WordEngine, need


class Spelling(WordEngine):
    id = "spelling"
    grade_from, grade_to = "g1", "g4"
    voice_fit = BOTH
    params = [Param("mode", "choice", "choose", choices=["choose", "write"]),
              Param("step_from", "int", 1, min=1, max=10),
              Param("step_to", "int", 1, min=1, max=10)]
    levels = []  # curriculum/levels/spelling.yaml

    def make(self, params, rng):
        rules = [r for r in self.bank.spelling_rules if params["step_from"] <= r.step <= params["step_to"]]
        need(rules, 1, "spelling rules at these steps")
        rule = rng.choice(rules)
        word, wrong = rng.choice(rule.words)
        data = {"word": word, "rule": rule.explain}
        step = Step("spelling_rule", {"word": word, "rule": rule.explain, "spelled": list(word)})
        if params["mode"] == "choose":
            options = [word, wrong]
            rng.shuffle(options)
            p = Problem(question="spelling_choose",
                        data={**data, "spellings": [list(o) for o in options], "by_place": True},
                        answer=word, kind=CHOICE, choices=options,
                        display="   ".join(options), drawing={"kind": "choices", "words": options},
                        steps=[step], hints=[Step("hint_spelling_rule", {"rule": rule.explain})])
        else:
            p = Problem(question="spelling_write", data={**data, "blanks": " ".join("_" * len(word))},
                        answer=word, kind=TEXT, display=" ".join("_" * len(word)),
                        steps=[step], hints=[Step("hint_spelling_rule", {"rule": rule.explain})])
        p.add_mistake(wrong, "spelling_rule")
        return p

    def near(self, problem, answer) -> bool:
        return problem.kind == TEXT and len(problem.answer) >= 3 and \
            _distance(norm(answer), norm(problem.answer)) == 1
