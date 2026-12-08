"""Taking a word apart into its sounds – the other way round from blending.

* ``count`` – "How many sounds are there in *ship*?" The child says a
  number. Counting letters instead ("four") is the classic mix-up where a
  sound is written with two letters (sh, ck).
* ``middle`` – "What is the middle sound in *sun*? Is it u, as in umbrella,
  or s, as in sun?" Three-sound words; the child says the sound's name or
  its example word.

Both need no screen. With one, the worked answer lights the word's sounds
up one at a time.
"""
from ovos_teacher_core.engine import CHOICE, NUMBER, VOICE, Param, Problem, Step

from .base import WordEngine, need


class Segmenting(WordEngine):
    id = "segmenting"
    grade_from, grade_to = "k", "g1"
    voice_fit = VOICE
    params = [Param("mode", "choice", "count", choices=["count", "middle"]),
              Param("min_sounds", "int", 2, min=2, max=6),
              Param("max_sounds", "int", 3, min=2, max=6),
              Param("options", "int", 2, min=2, max=3)]
    levels = []  # curriculum/levels/segmenting.yaml

    def make(self, params, rng):
        b = self.bank
        if params["mode"] == "middle":
            pool = [w for w in b.words if len(w.sounds) == 3 and b.sounds[w.sounds[1]].example]
        else:
            pool = [w for w in b.words if params["min_sounds"] <= len(w.sounds) <= params["max_sounds"]]
        need(pool, 4, "words with their sounds")
        word = rng.choice(pool)
        n = len(word.sounds)
        parts = [b.sounds[s].written for s in word.sounds] if b.phonetic(word) else None
        drawing = {"kind": "word", "parts": parts, "together": True} if parts else None
        steps = [Step("segment_sound", {"sound": s}) for s in word.sounds]
        if params["mode"] == "count":
            p = Problem(question="segment_count", data={"word": word.text, "sounds": list(word.sounds)},
                        answer=n, kind=NUMBER, display=f"{word.text} → ?", drawing=drawing, steps=steps,
                        hints=[Step("hint_segment_slow", {"word": word.text}),
                               Step("hint_segment_first", {"word": word.text, "first": word.sounds[0]})])
            p.add_mistake(n + 1, "one_sound_too_many", nearly=True)
            p.add_mistake(n - 1, "one_sound_too_few", nearly=True)
            p.add_mistake(len(word.text), "counted_letters_not_sounds")
            return p
        middle = word.sounds[1]
        ends = [s for s in (word.sounds[0], word.sounds[2]) if s != middle and b.sounds[s].example]
        others = [s for s in b.sounds if s != middle and s not in ends and b.sounds[s].example]
        wrong = ends[:params["options"] - 1]
        wrong += rng.sample(others, params["options"] - 1 - len(wrong))
        options = [middle, *wrong]
        rng.shuffle(options)
        if drawing:
            drawing["mark"] = 1
        p = Problem(question="segment_middle", data={"word": word.text, "sound_options": options},
                    answer=middle, kind=CHOICE, choices=options, display=f"{word.text} → ?", drawing=drawing,
                    steps=steps + [Step("segment_middle_is", {"word": word.text, "sound": middle})],
                    hints=[Step("hint_segment_slow", {"word": word.text})])
        for s in wrong:
            p.add_mistake(s, "first_or_last" if s in ends else "other_sound")
        return p
