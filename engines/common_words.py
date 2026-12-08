"""The most common words – the ones you should know at a glance.

* ``read`` – a common word on the screen, read aloud. Many of them aren't
  written as they sound ("the", "jeg"), so they are learnt whole, not
  sounded out.
* ``find`` – three words on the screen; Emkay says one, and the child says
  where it is: "the first one", "the second", "the last". Saying the word
  back would tell nothing, so only the place counts.

The words come in steps (``common_words`` in reading.yaml); a data package
can add a longer frequency list.
"""
from ovos_teacher_core.engine import CHOICE, SCREEN, TEXT, Param, Problem, Step

from .base import WordEngine, need


class CommonWords(WordEngine):
    id = "common_words"
    grade_from, grade_to = "k", "g2"
    voice_fit = SCREEN
    params = [Param("mode", "choice", "read", choices=["read", "find"]),
              Param("step", "int", 1, min=1, max=10),
              Param("options", "int", 3, min=2, max=4)]
    levels = []  # curriculum/levels/common_words.yaml

    def make(self, params, rng):
        common = self.bank.common_words
        words = need(common.get(params["step"], []), 4, f"common words in step {params['step']}")
        known = [w for s in sorted(common) if s <= params["step"] for w in common[s]]
        word = rng.choice(words)
        if params["mode"] == "read":
            alike = [w for w in known if w != word and w[0] == word[0]]
            p = Problem(question="common_read", data={"word": word}, answer=word, kind=TEXT,
                        display=word, drawing={"kind": "word", "parts": [word]},
                        steps=[Step("common_word", {"word": word})],
                        hints=[Step("hint_common_start", {"start": word[0]})])
            for w in alike:
                p.add_mistake(w, "looks_like_other")
            return p
        others = rng.sample([w for w in known if w != word], params["options"] - 1)
        options = [word, *others]
        rng.shuffle(options)
        place = options.index(word)
        p = Problem(question="common_find", data={"word": word, "by_place": True, "place": place + 1},
                    answer=word, kind=CHOICE, choices=options,
                    display="   ".join(options), drawing={"kind": "choices", "words": options},
                    steps=[Step("common_where", {"word": word, "place": place + 1})],
                    hints=[Step("hint_common_start", {"start": word[0]})])
        for w in others:
            p.add_mistake(w, "other_word")
        return p
