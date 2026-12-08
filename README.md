# <img src='icon.png' card_color='#1E2735' width='50' height='50' style='vertical-align:bottom'/> Reading teacher

> **Concept** – an idea being tried out: built, but not yet used day to day.
> It may change a lot, or be dropped. Not in the Emkay store yet.

A patient reading teacher by voice. It starts where reading starts – with the
**sound games**: rhymes, clapping syllables, hearing the first and last sound
of a word, and blending sounds into words. They are what children do out loud
long before they read, so they need **no screen**: they work on any
OpenVoiceOS device, in the car, at bedtime. It shows you how, plays one with
you, then lets you practise – moving up and down the levels as you learn.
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
- "Give me 5 rhyming questions"
- "Rhyme quiz" – children take turns, each at their own level
- "Show me all the reading examples" – every game with one example; "show me examples of blending" – that game at every level
- "It's Sofie's turn", "how is my reading going?"
- During a game: "hint", "say it again", "I don't know", "stop"

Asked of the assistant at any time (OVOS common query):

- "What rhymes with cat?" – "Cat rhymes with bat, hat, mat …" – "Shall we play a rhyming game?"
- "How many syllables are in elephant?" – "Elephant is clapped el … e … phant. That's 3."
- "How do you spell rhythm?"
- "What is a syllable?", "what is a vowel?"

## The sound games

| Game | Emkay says | The child answers |
|---|---|---|
| Rhymes | "Do *sun* and *fun* rhyme?" · "Which word rhymes with *cat*: *dog* or *hat*?" · "Say a word that rhymes with *bed*." | yes/no · a word · any rhyme – made-up ones count |
| Syllables | "Clap the word *elephant*. How many claps?" | a number |
| First and last sound | "Which word starts like *moon*: *milk* or *spoon*?" · "What sound does *moon* start with? Is it mmm, as in moon, or sss, as in sun?" | a word · the sound or its example word |
| Blending | "Listen: sss … u … nnn. What word is it?" | the word (or one of two) |

**The child always answers with whole words or a choice**, never with a sound
on its own: speech recognition hears "mmm" and slow "s … o … l" badly, but it
hears *moon*, *yes* and *the first one* well. A choice can be said by the word
or by its place ("the first one").

Wrong answers get a word about the typical mistake – a word that *starts*
like it when a rhyme was asked for, the number of *letters* instead of claps,
the sound from the other end of the word – then another go, then the answer
worked out.

[tools/transcript.py](tools/transcript.py) plays every game at every level as
text – a quick way to read what Emkay says in a language.

## Words and languages

The engines know no language. Everything a language needs is in
`locale/<lang>/`: the dialogs, and **`reading.yaml`** – the vowels, each
sound (how it is said on its own, how it is written, an example word), the
letters' names, and a word list with each word's rhyme, syllables and sounds.
A new language is a new `reading.yaml` and its dialogs.

Sounds and spelling can't be machine-translated: every language must be
looked over by someone who speaks it. Until then its `reading.yaml` says
`reviewed: false`, and it counts as beta. **English and Danish** come first –
both still waiting for that review. A language without words yet borrows the
English games.

The word lists are our own. Lists from elsewhere under CC BY or CC BY-SA
(frequency lists, pronunciation dictionaries) never go in this code – they go
in a data package, see ovos-teacher-core's
[DATA.md](https://github.com/emkay-voice/ovos-teacher-core/blob/main/docs/DATA.md).

## The curriculum

Our own reading of what pre-school, the year before school and grade 1 work on
with sounds – in Denmark, England and the US alike: rhymes and syllables
first, then the first and the last sound, then blending
([curriculum/map.yaml](curriculum/map.yaml)).

## What comes next

1. **The sound games** (this) – voice only.
2. Letters, "read the word" and dictation, with the screen and a keyboard.
3. Spelling rules, the most common words, and more answers in the pipeline.
4. Sentences read word by word, and the whole picture for parents in the control panel.
5. Reading comprehension, and more languages – each looked over by someone who speaks it.

## Settings

In the control panel: the learners and where each of them is, how many
questions a lesson has, whether a level the learner knows starts with one
done together, whether it is written on the screen, and whether the teacher
answers questions asked of the assistant.

## Category
**Education**

## Tags
#education #reading #phonics #rhymes #teacher #kids

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
