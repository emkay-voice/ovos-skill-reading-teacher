"""The first and the last sound of a word.

* ``word`` – "Which word starts with the same sound as *moon*: *milk* or
  *spoon*?" The child answers with a whole word.
* ``letter`` – "What sound does *moon* start with? Is it m, as in *mum*, or
  s, as in *sun*?" The child may say the sound's name or its example word –
  never just a sound on its own, which speech recognition hears badly.

``where`` is ``first`` or ``last``. Tricky options are the classic mix-ups:
a word that rhymes (it ends alike, but starts differently), or the sound
from the other end of the word.
"""
from ovos_teacher_core.engine import CHOICE, Param, Problem, Step

from .base import WordEngine, need, pick


class Sounds(WordEngine):
    id = "sounds"
    grade_from, grade_to = "p4", "g1"
    params = [Param("where", "choice", "first", choices=["first", "last"]),
              Param("mode", "choice", "word", choices=["word", "letter"]),
              Param("options", "int", 2, min=2, max=3),
              Param("tricky", "bool", False)]
    levels = []  # curriculum/levels/sounds.yaml

    @staticmethod
    def _at(word, where):
        return word.first if where == "first" else word.last

    def make(self, params, rng):
        b, where = self.bank, params["where"]
        words = [w for w in b.words if w.sounds]
        if params["mode"] == "word":
            pool = [w for w in words if sum(self._at(o, where) == self._at(w, where) for o in words) > 1]
            need(pool, 2, "words that share a sound")
            return self._word(params, rng, rng.choice(pool), words)
        examples = [s for s in b.sounds.values() if s.example]
        # not an example word itself: "lus starts with l, as in lus" says nothing
        used = {s.example for s in examples}
        pool = [w for w in words if b.sounds[self._at(w, where)].example and w.text not in used]
        need(pool, 2, "words whose sound has an example")
        need(examples, params["options"], "sounds with an example word")
        return self._letter(params, rng, rng.choice(pool), examples)

    def _drawing(self, word, where):
        """The word whole; worked out, its first or last sound lit."""
        b = self.bank
        if not b.phonetic(word):
            return None
        return {"kind": "word", "parts": [b.sounds[s].written for s in word.sounds], "together": True,
                "mark": 0 if where == "first" else -1}

    def _word(self, params, rng, word, words):
        b, where = self.bank, params["where"]
        sound = self._at(word, where)
        right = rng.choice([w for w in words if w != word and self._at(w, where) == sound])
        others = [w for w in words if w != word and self._at(w, where) != sound]
        if where == "first":   # the mix-up: a word that ends alike
            tricky = [w for w in others if b.alike(word.text, w.text) or w.last == word.last]
        else:                  # the mix-up: a word that starts alike
            tricky = [w for w in others if w.first == word.first]
        wrong = [rng.choice(tricky)] if params["tricky"] and tricky else []
        wrong += pick(rng, others, params["options"] - 1 - len(wrong), avoid=wrong)
        need(wrong, params["options"] - 1, "words with another sound")
        options = [right, *wrong]
        rng.shuffle(options)
        texts = [w.text for w in options]
        p = Problem(question=f"sound_{where}_word", data={"word": word.text, "words": texts, "sound": sound},
                    answer=right.text, kind=CHOICE, choices=texts, drawing=self._drawing(word, where),
                    display=f"{word.text} → ?  ({', '.join(texts)})",
                    steps=[Step(f"sound_{where}_same", {"word": word.text, "answer": right.text, "sound": sound})],
                    hints=[Step(f"hint_sound_{where}", {"word": word.text})])
        for w in wrong:
            mix_up = "rhymes_instead" if where == "first" else "starts_alike"
            p.add_mistake(w.text, mix_up if w in tricky else "other_sound")
        return p

    def _letter(self, params, rng, word, examples):
        where = params["where"]
        sound = self._at(word, where)
        other_end = word.last if where == "first" else word.first
        others = [s.id for s in examples if s.id != sound]
        wrong = [other_end] if params["tricky"] and other_end in others else []
        wrong += [s for s in pick(rng, others, params["options"] - 1 - len(wrong), avoid=wrong)]
        options = [sound, *wrong]
        rng.shuffle(options)
        example = self.bank.sounds[sound].example
        p = Problem(question=f"sound_{where}_letter", data={"word": word.text, "sound_options": options},
                    answer=sound, kind=CHOICE, choices=options, drawing=self._drawing(word, where),
                    display=f"{word.text} → ?  ({' / '.join(options)})",
                    steps=[Step(f"sound_{where}_is", {"word": word.text, "sound": sound, "example": example})],
                    hints=[Step(f"hint_sound_{where}", {"word": word.text})])
        for s in wrong:
            p.add_mistake(s, f"other_end_{where}" if s == other_end else "other_sound")
        return p
