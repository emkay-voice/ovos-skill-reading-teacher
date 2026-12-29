# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-skill-reading-teacher/main/icon.png' card_color='#1E2735' width='50' height='50' style='vertical-align:bottom'/> Reading teacher

> **Alpha** – built and being tried out, not yet used day to day. It may
> still change a lot.

> **Not reviewed by professionals** – none of the texts have been read through
> by teachers or other professionals yet. Corrections are very welcome as an issue.

A patient reading teacher by voice, from pre-school to the first school
years. It starts where reading starts – with the **sound games**: rhymes,
clapping syllables, hearing the first and last sound of a word, blending
sounds into words, and listening to a story. They are what children do out
loud long before they read, so they need **no screen**: they work on any
OpenVoiceOS device, in the car, at bedtime. With a screen it goes on to
**letters, reading words and sentences aloud** – Emkay hears you read –
the most common words, **dictation, spelling rules** and **reading
comprehension**. It shows you how, plays one with you, then lets you
practise – moving up and down the levels as you learn.
Made for [Emkay](https://github.com/emkay-voice/emkay), works on any
[OpenVoiceOS](https://openvoiceos.org).

It is built on [ovos-teacher-core](https://github.com/emkay-voice/ovos-teacher-core),
the shared library behind Emkay's teachers, like the
[maths teacher](https://github.com/emkay-voice/ovos-skill-math-teacher).

[![Build](https://github.com/emkay-voice/ovos-skill-reading-teacher/actions/workflows/publish.yml/badge.svg)](https://github.com/emkay-voice/ovos-skill-reading-teacher/actions/workflows/publish.yml)

## Examples

- "Let's play sound games", "lad os lege lydlege"
- "Let's rhyme", "let's play the rhyming game"
- "Let's clap syllables"
- "Let's practise first sounds", "… last sounds"
- "Let's blend sounds", "lad os trække lyde sammen"
- "Teach me the letters", "let's read words", "let's read sentences"
- "Let's do a dictation", "let's practise spelling rules", "let's practise sight words"
- "Read me a story and ask me", "let's practise reading comprehension"
- "Give me 5 rhyming questions"
- "Rhyme quiz" – players take turns, each at their own level
- "Show me all the reading examples" – every game with one example; "show me examples of blending" – that game at every level
- "It's Sofie's turn", "how is my reading going?"
- During a game: "hint", "say it again", "I don't know", "stop"

Asked of the assistant at any time (OVOS common query):

- "What rhymes with cat?" – "Cat rhymes with bat, hat, mat …" – "Shall we play a rhyming game?"
- "How many syllables are in elephant?" – "Elephant is clapped el … e … phant. That's 3."
- "How do you spell rhythm?" – and then "shall we do a little dictation?"
- "Does cat rhyme with hat?", "how many letters are in elephant?", "what letter comes after m?"
- "What is a syllable?", "what is a vowel?", "what is a silent letter?"

## The games

| Game | Emkay says | You answer | Screen |
|---|---|---|---|
| Rhymes | "Do *sun* and *fun* rhyme?" · "Which word rhymes with *cat*: *dog* or *hat*?" · "Say a word that rhymes with *bed*." | yes/no · a word · any rhyme – made-up ones count | – |
| Syllables | "Clap the word *elephant*. How many claps?" | a number | – |
| First and last sound | "Which word starts like *moon*: *milk* or *spoon*?" · "What sound does *moon* start with? Is it mmm, as in moon, or sss, as in sun?" | a word · the sound or its example word | – |
| Blending | "Listen: sss … u … nnn. What word is it?" | the word (or one of two) | – |
| Splitting words | "How many sounds are there in *ship*?" · "What is the middle sound in *sun*?" | a number · the sound or its example word | – |
| Listening | a short story read aloud, then "Who goes to the beach with Sam?" | a word, from two or three | – |
| Letters | a letter, big: "Which letter is this? Is it em, as in moon, or en, as in nest?" · "Say a word that starts with it." | the name or the example word · any word | yes |
| Read the word | a word: "Read the word on the screen." | the word, read aloud | yes |
| Common words | "Read the word" · three words: "Find *said*. Is it the first, the second or the third?" | the word · its place | yes |
| Read the sentence | a sentence, each word lighting up as it is read | the sentence, read aloud | yes |
| Comprehension | a short story to read, then a question | a word, from two or three | yes |
| Dictation | "Write the word *sun*." or a short sentence – the board shows only blanks | typed, or spelled out loud | keyboard, or none |
| Spelling rules | "How do you spell *hoppe*: h o p p e or h o p e?" · "Write *duck*." | "the first one", or spelled · typed | – |

On a device without a screen, the screen games are left out, and asking for
one gets a sound game instead. Dictation asks for a written answer: a device
with a keyboard can open it; anywhere else the word can be spelled out loud.

**The answer is always whole words or a choice**, never with a sound
on its own: speech recognition hears "mmm" and slow "s … o … l" badly, but it
hears *moon*, *yes* and *the first one* well. A choice can be said by the word
or by its place ("the first one").

Wrong answers get a word about the typical mistake – a word that *starts*
like it when a rhyme was asked for, the number of *letters* instead of claps,
the sound from the other end of the word, b for d, the misspelling that
breaks a spelling rule (and the rule, explained), an answer from the wrong
part of the story – then another go, then the answer worked out.

On the screen, a letter is written big, a word with its sounds lighting up
as Emkay sounds it out, a sentence with each word lit as it is read.

[tools/transcript.py](https://github.com/emkay-voice/ovos-skill-reading-teacher/blob/main/tools/transcript.py) plays every game at every level as
text – a quick way to read what Emkay says in a language.

## Words and languages

The engines know no language. Everything a language needs is in
`locale/<lang>/`: the dialogs, and **`reading.yaml`** – the vowels, each
sound (how it is said on its own, how it is written, an example word), the
letters (their names, the order they are taught in), a word list with each
word's rhyme, syllables and sounds, the most common words, spelling rules,
sentences and short stories – with five fairy tales by Andersen and the
Brothers Grimm, retold short in our own words. A new language is a new `reading.yaml` and its
dialogs – [docs/new-language.md](https://github.com/emkay-voice/ovos-skill-reading-teacher/blob/main/docs/new-language.md) shows how.

Sounds and spelling can't be machine-translated: every language must be
looked over by someone who speaks it. Until then its `reading.yaml` says
`reviewed: false`, and it counts as beta. All of Emkay's 14 languages are in –
Danish, English, Swedish, Norwegian, German, Dutch, French, Spanish, Catalan,
Galician, Basque, Italian and Portuguese (Portugal and Brazil) – each with its
own words, spelling rules, sentences and the five fairy tales, and all still
waiting for that review. A language without words yet borrows the English
games.

The word lists, sentences and stories are our own. Lists from elsewhere
under CC BY or CC BY-SA (frequency lists, pronunciation dictionaries) never
go in this code – they go in a data package (registered as `reading-<lang>`),
see ovos-teacher-core's
[DATA.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/DATA.md).

## The curriculum

Our own reading of what pre-school and the first school years work on in
reading – in Denmark, England and the US alike: rhymes, syllables and
listening to stories first, then the first and the last sound and blending,
then letters, reading words, common words and dictation, then sentences,
spelling rules and reading stories yourself
([curriculum/map.yaml](https://github.com/emkay-voice/ovos-skill-reading-teacher/blob/main/curriculum/map.yaml)).

## What comes next

- Every language looked over by someone who speaks it – English and Danish
  ([#2](https://github.com/emkay-voice/ovos-skill-reading-teacher/issues/2)), and the twelve new ones, each with its own issue
  ([label `review`](https://github.com/emkay-voice/ovos-skill-reading-teacher/labels/review)).

## A guide for teachers and parents

[docs/guide](https://github.com/emkay-voice/ovos-skill-reading-teacher/blob/main/docs/guide/README.md) – what the teacher does and how it teaches, every game with its levels, a lesson as it goes and its boards, the curriculum map and the questions it answers, also as a [PDF](https://github.com/emkay-voice/ovos-skill-reading-teacher/blob/main/docs/guide/emkay-reading-teacher-guide.pdf). Made from the teacher itself by `tools/make_guide.py`.

## Safe and calm

Like every Emkay teacher, it is built on
[ovos-teacher-core](https://github.com/emkay-voice/ovos-teacher-core), and so
it has teacher-core's **safety layer**, which can't be turned off. If someone
tells something serious – someone hurts them, they are afraid at home, they
are being bullied, they want to hurt themselves – in the middle of a lesson
too, the teacher answers calmly and kindly, never asks about it and never
promises to keep it a secret, points to a grown-up they feel safe with,
gives the country's children's helpline and the emergency
number, and stops. Nothing about it is kept – not even where parents can see
the progress. The texts are not yet reviewed by people who work with
children. A grown-up who tells something gets the same answer for now; an
answer and a helpline for grown-ups is coming ([ovos-teacher-core#41](https://github.com/emkay-voice/ovos-teacher-core/issues/41)).
See [teacher-core's docs/safety.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/safety.md).

A grown-up in the home can turn on **calm mode** per learner in the control panel – short
sentences, the same words each time, the plan said first, more time to answer
– and **"I need a break"** works for everyone. See
[teacher-core's docs/calm.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/calm.md).

## Settings

In the control panel: the learners and where each of them is, how many
questions a lesson has, whether a level the learner knows starts with one
done together, whether it is written on the screen, and whether the teacher
answers questions asked of the assistant.

Sounds on their own ("sss", "mmm") can't be written so a voice says them: most
read "sss" as the letter's name. Each language therefore gives its sounds in
IPA too, and where the text-to-speech takes phonemes (Piper's `[[…]]` – on
Emkay's own Piper voices) the teacher says the sounds themselves (`sounds_as_phonemes`).
[tools/listen.py](https://github.com/emkay-voice/ovos-skill-reading-teacher/blob/main/tools/listen.py) lets you hear how a voice says them.

## Without the control panel

The settings are in `~/.config/mycroft/skills/ovos-skill-reading-teacher.emkay-voice/settings.json`:

| Setting | Default | What it does |
|---|---|---|
| `practice_count` | `6` | Questions or problems per lesson, 3–20 |
| `explain` | `"normal"` | `"normal"`: a level the learner already knows starts with one done together. `"short"`: straight to practice |
| `answer_seconds` | `60` | How long the teacher waits for an answer before asking again, 20–300 seconds |
| `answer_questions` | `true` | Answer questions about the subject when they're asked of the assistant, before Wikipedia and others, and offer to show more |
| `show_board` | `true` | Write on the screen while the teacher talks |
| `demo_pause` | `2` | "Show me all the examples": the pause between them, in seconds |
| `sounds_as_phonemes` | `"auto"` | Say sounds on their own ("sss") as phonemes: `"auto"` when the voice takes them, `true` always, `false` never |
| `learners_file` | not set | Another file for the learners and their progress than the one all the teachers share |

For example, if your voice should always be given the sounds:

```json
{
  "sounds_as_phonemes": true
}
```

OpenVoiceOS makes the file the first time the skill runs: add your line inside its `{ }` and keep
the rest. Changes work from the next lesson; restart OpenVoiceOS after changing `learners_file`.

## Category
**Education**

## Tags
#education #reading #phonics #rhymes #teacher #family

## Questions and ideas

Ask, share an idea or show what you made in [Teachers](https://github.com/orgs/emkay-voice/discussions/categories/teachers) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-skill-reading-teacher/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
