# Add a language

The mod was written in Italian, then taken to English with the steps below. The same road leads to any language that has a suitable speech model. Nobody has walked it for a third language yet, so expect a few bumps, and please open an issue when you hit one.

You don't need to know Italian or C++. A coding agent can do most of the work. What it can't do is judge whether Rio sounds natural: **you need to speak the language well**, and you need the mod installed and working.

## What it takes

| Part | Size | Who can do it |
|---|---|---|
| Subtitles, menus, item descriptions | about 7,000 lines | Agent, checked by you |
| Rio's character, room descriptions, rules for understanding orders | about 56,000 table entries, many of them repeated or very short | Agent, checked by you |
| Voice commands: the phrases that mean each order | 239 lists | Agent, with a script |
| Speech recognition | one model, often ready to download | Download |
| The game's menu and language switch | a few C++ files | Agent |

**Is there a speech model?** The game runs NVIDIA FastConformer hybrid models exported to ONNX. [OpenVoiceOS](https://huggingface.co/OpenVoiceOS-Model-Exports/models?search=fastconformer) has ready exports for German, French, Spanish, Portuguese, Dutch, Polish, Ukrainian, Croatian, Arabic, Persian and more. You need `model.int8.onnx` and `vocab.txt`. Check the license of the one you pick.

## Get ready

1. Install the mod. The folder `rio` inside the game then holds everything, unlocked. That is your workshop.
2. Copy `mod/strumenti` into it, so that you have `rio/strumenti/lingua.py`.
3. Work on a copy of `rio`, and keep it under git from the first minute.

The examples use French, `fr`. Open a terminal in your copy of `rio`, and use the Python that is already there: `python\python.exe`.

## 1. Rio's brain and the rooms

```text
python\python.exe -X utf8 strumenti\lingua.py estrai fr     writes the tables to translate into lingue/fr
python\python.exe -X utf8 strumenti\lingua.py manca fr      lists what is missing or broken
python\python.exe -X utf8 strumenti\lingua.py genera fr     builds cervello_fr and stanze_fr
```

You translate only what is in `lingue/fr`. The folders `cervello_fr` and `stanze_fr` are generated: never edit them by hand. Running `estrai` again keeps what you have already done.

- `codice/*.txt`: strings from the program. Each block has the Italian, then your version. `=` means "same as Italian", `???` means "to do".
- `dati/*.jsonl`: room data, facts, memories. Fill in `fr`; `true` means "same as Italian".
- `pezzi/*.py`: whole functions, for where the grammar differs and not just the words.
- `file/...`: whole files that replace the Italian ones.

Compare with `lingue/en`, which is complete. `lingue/en/GUIDA.md` has the detailed rules (in Italian).

**Translate what a rule does, not its words.** Many entries are patterns that tell an order from a question, a refusal or a story: "read the magazine", "did you read the magazine?", "don't read it", "I read it yesterday". Work out what each one is for, then write the one your language needs.

## 2. Subtitles and menus

Make a folder `french/` like `italian/`. In each file, keep the numbers and keys, and translate the last text column.

| File | What it holds |
|---|---|
| `voices.tsv` | Subtitles: line number, then text. `\|` splits a long line in parts, `/` starts a new row |
| `movies.tsv` | Movie subtitles, with start and end times |
| `voci_consulto.tsv` | Rio's advice |
| `menu.tsv`, `texts.tsv`, `mappe.tsv`, `parole_chiave.tsv` | Menus, items, maps, keywords |

`english/voices.tsv` has the original English lines, which are a better source than the Italian ones. `art.bin` holds a few menu images redrawn in Italian: you can leave it out.

## 3. Voice commands

`french/commands/` needs the same 239 files as `english/commands/`. Each line that starts with `F` is one phrase:

```text
F   _heal_yourself   0   1   1   1   Recover   heal yourself
    key              |   |   |   |   |         what the player says
                     |   |   |   |   the game's own order: never change it
                     |   |   |   whether the phrase is a complete order
                     |   |   whether it is an infinitive or imperative
                     |   how many parts the order has
                     number of the order in this list: keep it
```

Columns are separated by tabs. For every order, write the ways people would really say it: with and without the article, polite, short. A phrase must never mean two different orders in the same file. Lines starting with `P`, `M`, `S`, `C` and `L` are words that may surround an order, such as "please" and "now".

`strumenti/elenchi_inglesi.py` shows how the English lists were built. It relies on files that are not published, so use it as an example, not as a tool.

## 4. Speech recognition

Put `model.int8.onnx` and `vocab.txt` in `french/voice/`.

## 5. The game

Look for every place that knows about Italian and English, starting from `project/shared/src/app/rio_language.cpp`:

- `config.cpp`, `pc_options.cpp`, `pc_options_rows.cpp`: the new choice in **Text Language**;
- `rio_language.cpp`, `rio_libera.cpp`, `usable.cpp`, `rooms.cpp`: which folders to use;
- `asset_directory.cpp`, `subtitles.cpp`, `italian_backend.cpp`: subtitles, commands and speech model;
- `spoken_en.cpp`: the rules that tell an order from a question. Your language needs its own, giving the same answers as `detto.py`.

Then build the port ([guide](PORT.md)) and install your program with `mod/install.ps1 -Exe`.

## 6. Test

1. **Orders first.** Write at least 100 sentences that are *not* orders: questions, refusals, stories, "what if". None of them may move the story forward. This matters more than anything else.
2. The phrases of every list must be recognized as themselves.
3. Ask Rio about herself, the room, what just happened, what comes next. She must never say what hasn't happened yet.
4. Play the first rooms by voice.

When it works, open a pull request. **Don't commit subtitles, commands or room data in the clear**: they derive from the game, so they go in the locked pack (`close_pack` in `mod/datapack.py`). If in doubt, ask in an issue first.

## Text for a coding agent

```text
I want to add French to the Lifeline mod at https://github.com/thjabba/lifeline.
The mod is installed at: C:\path\to\Lifeline

- Read docs/ADD_A_LANGUAGE.md and mod/README.md, then lingue/en/GUIDA.md.
- Work on a copy of the "rio" folder, under git. Don't touch my installation.
- Start with one room, the first one (013), plus the shared tables. Stop there
  and let me read about 30 of Rio's lines before you go on.
- Treat patterns as rules to rethink in French, not as text to translate.
- Before anything else, write the sentences that are not orders and check that
  none of them moves the story forward.
- Tell me what you did not test.
```
