"""Blending sounds into a word: "s – u – n. What word is it?"

The teacher says the sounds one by one; the child says the whole word (or,
at the start, picks it from two or three). Only words written sound by sound
are used, so the board can light the letters up as the sounds are said.

A word one sound away ("sun" for "sum") is nearly right.
"""
from ovos_teacher_core.engine import CHOICE, TEXT, Param, Problem, Step

from .base import WordEngine, need, pick


def _one_apart(a, b) -> bool:
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1


class Blending(WordEngine):
    id = "blending"
    grade_from, grade_to = "k", "g1"
    params = [Param("mode", "choice", "word", choices=["word", "pick"]),
              Param("min_sounds", "int", 2, min=2, max=6),
              Param("max_sounds", "int", 3, min=2, max=6),
              Param("options", "int", 2, min=2, max=3)]
    levels = []  # curriculum/levels/blending.yaml

    def make(self, params, rng):
        b = self.bank
        words = [w for w in b.words if b.phonetic(w)]
        pool = [w for w in words if params["min_sounds"] <= len(w.sounds) <= params["max_sounds"]]
        need(pool, 4, "words written sound by sound")
        word = rng.choice(pool)
        close = [w for w in words if _one_apart(w.sounds, word.sounds)]
        data = {"sounds": list(word.sounds), "word": word.text}
        hints = [Step("hint_blending_fast", {"sounds": list(word.sounds)})]
        rhymes = [w for w in b.rhymes(word)]
        if rhymes:
            hints.append(Step("hint_blending_rhyme", {"rhyme": rng.choice(rhymes).text}))
        else:
            hints.append(Step("hint_blending_first", {"first": word.sounds[0], "count": len(word.sounds)}))
        # with a screen: a blank per sound, then the letters lit as the sounds are said again
        steps = [Step("segment_sound", {"sound": s}) for s in word.sounds] + [Step("blending_join", dict(data))]
        p = Problem(question="blending_" + params["mode"], data=data, answer=word.text,
                    display=" – ".join("_" * len(b.sounds[s].written) for s in word.sounds) + " → ?",
                    drawing={"kind": "word", "parts": [b.sounds[s].written for s in word.sounds], "hidden": True},
                    steps=steps, hints=hints)
        if params["mode"] == "pick":
            same_length = [w for w in pool if len(w.sounds) == len(word.sounds) and w != word]
            wrong = pick(rng, close, params["options"] - 1)
            wrong += pick(rng, same_length, params["options"] - 1 - len(wrong), avoid=wrong)
            need(wrong, params["options"] - 1, "words to choose between")
            options = [word, *wrong]
            rng.shuffle(options)
            p.kind, p.choices = CHOICE, [w.text for w in options]
            p.data["words"] = p.choices
        else:
            p.kind = TEXT
        for w in close:
            p.add_mistake(w.text, "one_sound_off", nearly=True)
        return p
