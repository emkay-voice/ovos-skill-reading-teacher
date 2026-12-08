"""Read the word: a word on the screen, and the child reads it aloud.

The most important game – here the voice can do what paper can't: Emkay
hears the child read. Speech recognition only has to decide whether it heard
*that* word, which is much easier than understanding free speech.

The worked answer sounds the word out with the letters lighting up one at a
time, then says it whole. A word one sound away ("sal" for "sol") is nearly
right; a word that only starts the same is a guess from the first letter.
"""
from ovos_teacher_core.engine import SCREEN, TEXT, Param, Problem, Step

from .base import WordEngine, need
from .blending import _one_apart


class ReadWord(WordEngine):
    id = "read_word"
    grade_from, grade_to = "k", "g2"
    voice_fit = SCREEN
    params = [Param("min_sounds", "int", 2, min=1, max=8),
              Param("max_sounds", "int", 3, min=1, max=8)]
    levels = []  # curriculum/levels/read_word.yaml

    def make(self, params, rng):
        b = self.bank
        words = [w for w in b.words if b.phonetic(w)]
        pool = [w for w in words if params["min_sounds"] <= len(w.sounds) <= params["max_sounds"]]
        need(pool, 4, "words written sound by sound")
        word = rng.choice(pool)
        parts = [b.sounds[s].written for s in word.sounds]
        steps = [Step("read_sound", {"sound": s}) for s in word.sounds]
        steps.append(Step("read_blend", {"word": word.text}))
        p = Problem(question="read_word", data={"word": word.text}, answer=word.text, kind=TEXT,
                    display=word.text, drawing={"kind": "word", "parts": parts},
                    steps=steps,
                    hints=[Step("hint_read_first", {"first": word.sounds[0]}),
                           Step("hint_read_sounds", {"sounds": list(word.sounds)})])
        for w in words:
            if _one_apart(w.sounds, word.sounds):
                p.add_mistake(w.text, "misread_one", nearly=True)
            elif w != word and w.first == word.first and len(w.sounds) > 1:
                p.add_mistake(w.text, "guessed_from_first")
        return p
