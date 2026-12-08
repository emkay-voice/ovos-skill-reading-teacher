"""Understanding what was read: a short story, then "who …? what …? where …?".

* ``listening`` – Emkay reads the story aloud, then asks. Needs no screen:
  understanding a story you hear comes before reading one yourself.
* ``comprehension`` – the story is on the screen and the child reads it,
  then answers.

The child answers with a word, chosen from two or three. The worked answer
points to the sentence it stands in. A wrong answer that is in the story
too is the classic slip – the right story, the wrong part of it.

Stories are the language's own (``stories`` in reading.yaml): the text, its
questions and the sentence each answer is in.
"""
from ovos_teacher_core.engine import CHOICE, SCREEN, VOICE, Param, Problem, Step

from ..language import norm
from .base import WordEngine, need


class Listening(WordEngine):
    id = "listening"
    grade_from, grade_to = "p4", "g1"
    voice_fit = VOICE
    question = "listening"
    params = [Param("step", "int", 1, min=1, max=10)]
    levels = []  # curriculum/levels/listening.yaml

    def make(self, params, rng):
        stories = need([s for s in self.bank.stories if s.step == params["step"] and s.questions], 2,
                       f"stories in step {params['step']}")
        story = rng.choice(stories)
        q = rng.choice(story.questions)
        options = [q.answer, *q.others]
        rng.shuffle(options)
        whole = " ".join(story.text)
        evidence = story.text[q.source] if q.source < len(story.text) else whole
        p = Problem(question=self.question,
                    data={"title": story.title, "story": whole, "ask": q.ask, "words": options},
                    answer=q.answer, kind=CHOICE, choices=options, display=story.title,
                    drawing={"kind": "sentence", "words": whole.split()} if self.voice_fit != VOICE else None,
                    steps=[Step("story_evidence", {"evidence": evidence, "answer": q.answer})],
                    hints=[Step("hint_story_think", {"title": story.title, "ask": q.ask}),
                           Step("hint_story_evidence", {"evidence": evidence})])
        for o in q.others:
            in_story = norm(o) in norm(whole).split()
            p.add_mistake(o, "wrong_part" if in_story else "not_in_story")
        return p


class ReadingComprehension(Listening):
    id = "comprehension"
    grade_from, grade_to = "g1", "g3"
    voice_fit = SCREEN
    question = "comprehension"
    levels = []  # curriculum/levels/comprehension.yaml

