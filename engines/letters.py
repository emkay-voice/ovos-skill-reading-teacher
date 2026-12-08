"""Letters, shown big on the screen.

* ``pick`` – "Which letter is it? Is it m, as in mum, or n, as in nest?" The
  child says the letter's name or the example word.
* ``word`` – "Say a word that starts with this letter." Any word counts. A
  word that starts with a letter that looks alike (b for d) is the classic
  mix-up and gets its own word.

Letters come in each language's own teaching order (``letter_order``):
``first`` and ``count`` pick a stretch of it, so later levels bring new
letters and earlier ones come back.
"""
from ovos_teacher_core.engine import CHOICE, SCREEN, TEXT, Check, Param, Problem, Step, Verdict

from ..language import norm
from .base import WordEngine, need

LETTER = "letter:"


class Letters(WordEngine):
    id = "letters"
    grade_from, grade_to = "k", "g1"
    voice_fit = SCREEN
    params = [Param("mode", "choice", "pick", choices=["pick", "word"]),
              Param("first", "int", 0, min=0, max=40),     # where in the letter order
              Param("count", "int", 6, min=2, max=40),     # how many letters from there
              Param("options", "int", 2, min=2, max=3),
              Param("capitals", "bool", False)]
    levels = []  # curriculum/levels/letters.yaml

    def _letters(self, params, upto=False):
        order = self.bank.letter_order
        start = 0 if upto else params["first"]
        return [c for c in order[start:params["first"] + params["count"]] if c in self.bank.letters]

    def make(self, params, rng):
        b = self.bank
        letters = self._letters(params)
        if params["mode"] == "word":          # only letters some word starts with ("x" has none)
            letters = [c for c in letters if self._starting(c)]
        need(letters, 1, "letters at this level")
        known = self._letters(params, upto=True)          # every letter met so far
        letter = rng.choice(letters)
        shown = letter.upper() if params["capitals"] else letter
        drawing = {"kind": "letter", "text": shown}
        if params["mode"] == "pick":
            alike = [o for o in known if (letter, o) in b.look_alike]
            others = [o for o in known if o != letter and o not in alike]
            wrong = alike[:1] if alike and rng.random() < 0.5 else []
            wrong += rng.sample(others, min(len(others), params["options"] - 1 - len(wrong)))
            need(wrong, params["options"] - 1, "letters to choose between")
            # a letter as an answer is "letter:m" – said by its name, not as the sound "mmm"
            options = [LETTER + c for c in [letter, *wrong]]
            rng.shuffle(options)
            p = Problem(question="letter_pick", data={"letter_options": options, "letter": letter},
                        answer=LETTER + letter,
                        kind=CHOICE, choices=options, display=shown, drawing=drawing,
                        steps=[Step("letter_is", {"letter": letter, "example": b.letter_examples.get(letter, "")})],
                        hints=[Step("hint_letter_example", {"example": b.letter_examples.get(letter, "")})])
            for o in wrong:
                p.add_mistake(LETTER + o, "looks_alike" if (letter, o) in b.look_alike else "other_letter")
            return p
        examples = self._starting(letter)
        p = Problem(question="letter_word", data={"letter": letter, "examples": examples},
                    answer=examples[0], kind=TEXT, accepted=examples[1:], display=shown, drawing=drawing,
                    steps=[Step("letter_words", {"letter": letter, "examples": examples})],
                    hints=[Step("hint_letter_name", {"letter": letter}),
                           Step("hint_letter_example", {"example": examples[0]})])
        return p

    def _starting(self, letter):
        """Up to three words that start with ``letter``."""
        b = self.bank
        words = [w.text for w in b.words if norm(w.text).startswith(letter)]
        example = b.letter_examples.get(letter, "")
        if example.startswith(letter) and example not in words:
            words.insert(0, example)
        return words[:3]

    def check(self, problem, answer) -> Check:
        if problem.question != "letter_word" or answer is None:
            return super().check(problem, answer)
        letter, word = problem.data["letter"], norm(answer)
        if word.startswith(letter):
            return Check(Verdict.RIGHT)                  # any word that starts with it
        if word and (letter, word[0]) in self.bank.look_alike:
            return Check(Verdict.WRONG, "looks_alike_word")
        return Check(Verdict.WRONG)
