"""The reading teacher: sounds, letters and words, from pre-school on.

Built on ovos-teacher-core, which does the teaching – the lesson (I show you,
we do one together, you practise), quick practice, the quiz, levels, reviews
and learners. This skill brings the reading: the engines, the words of each
language (locale/<lang>/reading.yaml), how sounds are said and answers heard.

Milestone 1 is the sound games – rhymes, syllables, the first and last sound,
blending – which need no screen.
"""
from os.path import dirname, join

from ovos_teacher_core.lesson import Lesson
from ovos_teacher_core.skill import TeacherSkill
from ovos_teacher_core.speech import Renderer
from ovos_utils import classproperty
from ovos_utils.process_utils import RuntimeRequirements

from . import language
from .answers import Reading
from .engines import all_engines
from .speech import ReadingSpeech

FALLBACK = "en-US"
#: the engine a concept's example comes from
CONCEPT_ENGINES = {"rhyme": "rhyme", "syllable": "syllables", "vowel": None, "consonant": None}
#: the game offered after an answer in the pipeline
QA_GAMES = {"rhyme": "rhyme", "syllables": "syllables"}


class ReadingTeacherSkill(TeacherSkill):
    teacher_id = "reading"

    @classproperty
    def runtime_requirements(self):
        # everything happens on the device: no network needed at any time
        return RuntimeRequirements(
            internet_before_load=False, network_before_load=False,
            requires_internet=False, requires_network=False,
            no_internet_fallback=True, no_network_fallback=True)

    @property
    def curriculum_dir(self):
        return join(dirname(__file__), "curriculum")

    @property
    def locale_root(self):
        return join(dirname(__file__), "locale")

    # ---- the language being taught ------------------------------------------
    def reading(self, lang=None) -> Reading:
        """The words and the ways of hearing them, for a language – English
        when a language has no words yet."""
        lang = lang or self.lang
        if not hasattr(self, "_readings"):
            self._readings = {}
        if lang not in self._readings:
            has = language.load(self.locale_root, lang) is not None
            self._readings[lang] = Reading(self.locale_root, lang if has else FALLBACK)
        return self._readings[lang]

    def make_engines(self):
        # the engines read the words of whatever language is spoken right now
        return all_engines(lambda: self.reading().bank)

    def _speech(self, lang) -> ReadingSpeech:
        if not hasattr(self, "_speeches"):
            self._speeches = {}
        if lang not in self._speeches:
            words = Renderer(lang, [self.locale_root])
            self._speeches[lang] = ReadingSpeech(self.reading(lang).bank, words.line)
        return self._speeches[lang]

    def say_value(self, value, field, lang):
        return self._speech(lang).say(value, field)

    def write_value(self, value, field, lang):
        return self._speech(lang).write(value, field)

    def parse_answer(self, utterance, problem, lang):
        engine = self.engines.get(problem.engine) if problem is not None else None
        return self.reading(lang).answer(utterance, problem, engine)

    # ---- words and questions -------------------------------------------------
    def concept(self, utterance):
        # "hvad er en stavelse": explained, with an example to try
        found = self.reading().concept(utterance or "")
        return (found, CONCEPT_ENGINES[found]) if found else None

    def answer_question(self, utterance):
        """ "Hvad rimer på kat?", "hvor mange stavelser er der i elefant?",
        "hvordan staves rytme?" – answered from the word list, with an offer
        to play the game afterwards."""
        rd = self.reading()
        q = rd.question(utterance or "")
        if not q:
            return None
        word, r = q["word"], self._teacher().renderer
        if q["kind"] == "rhyme":
            rhymes, sure = rd.rhymes_for(word)
            if not rhymes:
                return None
            answer, conf = r.line("qa_rhymes", {"word": word, "rhymes": rhymes}), 0.9 if sure else 0.7
        elif q["kind"] == "syllables":
            w = rd.bank.word(word)
            if w and w.syllables:
                answer, conf = r.line("qa_syllables", {"word": word, "count": len(w.syllables),
                                                       "parts": list(w.syllables)}), 0.9
            else:
                answer, conf = r.line("qa_syllables_guess", {"word": word,
                                                             "count": rd.bank.guess_syllables(word)}), 0.6
        else:
            # TODO: teacher-core's shared spelling helper, when it comes
            return {"answer": r.line("qa_spell", {"word": word, "letters": rd.bank.spell(word)}), "conf": 0.9}
        return {"answer": answer, "conf": conf, "offer": f"qa_offer_{q['kind']}",
                "offer_data": {"word": word}, "engine": QA_GAMES[q["kind"]]}

    def after_answer(self, data):
        # "ja" to "skal vi lege rimeleg?": a lesson in that game
        eid = data.get("engine")
        if eid not in self.engines:
            return super().after_answer(data)
        learner = self._learner()
        if learner:
            self.run(Lesson(self._teacher(), learner, eid))
