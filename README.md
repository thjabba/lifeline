<img src="docs/rio/header.svg" alt="Talk to Rio: Lifeline (PlayStation 2, 2004), now with a local LLM" width="100%">

**Lifeline** is a 2004 PlayStation 2 game played with your voice: you are locked in a control room, and you guide Rio, a waitress on a space hotel full of monsters, by talking to her. It understood only a fixed list of phrases.

This mod lets you **talk to Rio freely**. Say anything: she answers in character, remembers what you told her and what happened in your game, and describes the room she is standing in. A language model running **on your own PC** writes her answers. No internet, no account, no cloud.

It is built on [S95Sedan's native PC port](https://github.com/S95Sedan/lifeline), which made all of this possible.

**[Install](#install)** · **[Troubleshooting](#troubleshooting)** · **[Add your language](docs/ADD_A_LANGUAGE.md)** · **[What's next](#whats-next)**

**Video, in English** (2 min 26 s, press play):



https://github.com/user-attachments/assets/748e5b28-9509-47ae-9bb4-cc6edebb1748



**Video, in Italian** (2 min 33 s):



https://github.com/user-attachments/assets/5880c8ab-1a21-4179-b082-414f2316ebf0



## What changes

<img src="docs/rio/then-now.svg" alt="In 2004 only listed phrases worked. With this mod any sentence gets an answer." width="100%">

- **Rio answers anything.** Ask how she feels, what she sees, what she thinks of the manager. She has her own character, taken from the game.
- **She remembers.** Your name, what you talked about, the monsters you beat, the magazine she read. Memory follows your save files: a new game starts from scratch.
- **She doesn't spoil.** She only knows what has happened so far, and she won't solve the puzzles for you.
- **Modern speech recognition.** NVIDIA FastConformer replaces the 2004 recognizer, in English and Italian. It runs on the CPU.
- **Orders in your own words.** "Go to the desk" still works at once. "Have a look at that desk" works too.
- **Subtitles**, which the original game never had, in English and Italian. The whole story mode is translated into Italian.
- **Keyboard or controller.** Any gamepad works: hold **RB** and talk.
- **The game itself is untouched.** Puzzles, fights and story are the originals. Turn off **Free Rio** and you get the original voice commands back.

<table>
<tr>
<td width="50%" align="center"><img src="docs/rio/anywhere.jpg" alt="At home. I'd take a long shower, drink a real coffee, and sleep for a week."><br><i>"If you could be anywhere else right now, where would you be?"</i></td>
<td width="50%" align="center"><img src="docs/rio/job.jpg" alt="This year I'm into oil painting."><br><i>"My name is Marco and I'm a cook. What do you do when you're not working?"</i></td>
</tr>
<tr>
<td width="50%" align="center"><img src="docs/rio/memory.jpg" alt="Marco, the cook. See? I actually listen to you, operator."><br><i>"Do you remember my name and my job?"</i></td>
<td width="50%" align="center"><img src="docs/rio/see.jpg" alt="There are some magazines, a blue glowing paper, and a few cups."><br><i>"What do you see around you?"</i></td>
</tr>
</table>

The answers in these screenshots are real and unedited. The questions were typed in for the capture. In the English video, Rio's answers are translations of ones she gave in Italian, because it was made before the English version was finished.

## How it works

<img src="docs/rio/how-it-works.svg" alt="You speak, the recognizer writes it down, known orders run at once, everything else goes to the local language model, and the program checks the answer." width="100%">

1. **You speak.** The recognizer turns your voice into text, whatever you said.
2. **If the game knows that order, it runs at once**, in about a third of a second, with the original animation and voice line. The model is not involved.
3. **Otherwise the model decides**: is it an order in other words, or are you just talking? To answer, it gets Rio's character and past, what is in the room, what has happened in your save and what you have said to each other. It is never given puzzle solutions.
4. **The program has the last word.** A question can never move the story forward. Harmless things, like walking to a table, she just does; for anything else she asks you first.

The model is [Gemma 4 31B](https://huggingface.co/unsloth/gemma-4-31B-it-qat-GGUF), running in [llama.cpp](https://github.com/ggml-org/llama.cpp). Answers usually take 2 to 3 seconds. The first one in a new room can take up to 9.

## What you need

| Part | What you need |
|---|---|
| **The game** | Your own disc image of **Lifeline, USA (SLUS-20848)**, as a single **`.iso`** file of 3,777,593,344 bytes. Other formats (BIN/CUE, CHD) must be converted to ISO first; other editions of the game don't work. No game is included here, and please don't ask for one. |
| **Graphics card** | **NVIDIA with 24 GB of memory**, about 22 GB of it free, and **driver 580 or newer**. Tested only on an RTX 4090. |
| **PC** | Windows 10 or 11, 64-bit, 32 GB of memory |
| **Disk** | **35 GB free** while installing, about 25 GB afterwards |
| **To play** | A microphone, and a keyboard or a controller |

**That graphics card is a lot, and we know it.** The next step is a smaller, distilled model for less powerful PCs, and anyone is welcome to build it: see [What's next](#whats-next).

With a smaller card you can still install everything: the game, the subtitles and the new speech recognition work, but Rio won't answer freely.

## Install

Everything goes into one folder that you choose. Nothing is installed in Windows: no registry entries, no shortcuts, no services. **To remove it, delete the folder.**

1. On this page, click **Code**, then **Download ZIP**. **Extract the whole ZIP**: it doesn't work from inside it.
2. Open the **`mod`** folder and double-click **`Install.cmd`**. If Windows shows a blue warning, click **More info**, then **Run anyway**: nothing here is signed.
3. Pick your disc image, then where to put the game.
4. Wait. Converting the disc takes 5 to 15 minutes, then it downloads about 18 GB, most of it the language model. If it stops, run it again and pick the same folder: it picks up where it left off.
5. When you read **"Done. Start ..."**, open **`lifeline.exe`** in the folder it names.
6. Start a game. Rio needs up to a minute to get ready, and the game tells you when she is. Then hold **T** (or **RB** on a controller), say *"What do you see around you?"* and let go.

The installer is a readable script, [`mod/install.py`](mod/install.py), and it checks the fingerprint of every file it downloads.

**Language:** in the game, **Options > Display > Text Language**, English or Italian. It switches subtitles, speech recognition and Rio together.

<img src="docs/rio/menu.jpg" alt="The Display menu, with Text Language set to English and Free Rio set to On" width="50%">

**Updating:** download the new ZIP and run `Install.cmd` again on the same folder. Your saves stay, and what you already have is not downloaded twice.

**Removing:** delete the game's folder. Your saves are inside it, in `user`: copy that first if you want to keep them.

<details>
<summary><b>Let a coding agent do it for you</b></summary>

Open Claude Code, or another agent that can run commands on your PC, in an empty folder, and paste this. Replace the path with yours.

```text
Install the mod from https://github.com/thjabba/lifeline on this Windows PC.
My disc image of Lifeline (USA, SLUS-20848) is at: C:\path\to\Lifeline.iso

- Read README.md and mod/install.py first, and tell me what they will do.
- Check that I have an NVIDIA card with 24 GB of memory and 35 GB of free disk space.
- Check that my NVIDIA driver is 580 or newer, and that the ISO is 3777593344 bytes.
- Clone the repository into this folder, then run (use full paths):
  powershell -NoProfile -ExecutionPolicy Bypass -File mod\install.ps1 -Iso "<my ISO>" -Folder "<this folder>\Lifeline"
  It downloads about 18 GB, so run it in the background and check on it.
  If it stops, run the same command again: it resumes.
- Don't install anything system-wide and don't download the game from anywhere.
- When it ends, run the same script with -Game "<this folder>\Lifeline" -Check
  and tell me the result. "Everything is in place." means it worked.
```

No agent? Paste this page into ChatGPT, Claude or another assistant, and it can guide you step by step.

</details>

<details>
<summary><b>I already have S95Sedan's port installed</b></summary>

Open PowerShell in the `mod` folder and run:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 -Game "C:\path\to\Lifeline"
```

It needs version 1.0.2 of the port. Your saves stay where they are, and the original program is kept as `lifeline.original.exe`. To go back, delete `rio` and `lifeline.exe`, then rename `lifeline.original.exe` to `lifeline.exe`.

</details>

<details>
<summary><b>Build it yourself</b></summary>

Build the port as described in [its own guide](docs/PORT.md), then run `mod/install.ps1` with `-Exe` pointing to your `lifeline.exe`. More in [`mod/README.md`](mod/README.md).

</details>

## Controls

The whole game can be played with a **controller** or with the **keyboard**. You always talk to Rio by voice.

| Action | Controller | Keyboard |
|---|---|---|
| **Talk to Rio** (hold, speak, release) | **RB / R1** | **T** |
| Move in menus and panels | D-pad | Arrow keys |
| Confirm / operate | A / Cross | Enter |
| Back / close | B / Circle | Escape |
| Pause, with your current objective | Start | P |
| Map | LB / L1 | M |
| Items | LT / L2 | I |
| Keywords | RT / R2 | K |
| Show the names of the things around Rio | | Tab |
| Write a note in the log, to report a problem | | F8 |

You can change them in **Options > Controls**, except Tab and F8.

<img src="docs/rio/names.jpg" alt="Tab shows the names of the things around Rio: table, hallway, holding cells, vending machines" width="50%">

## Good to know

- **Close other heavy programs.** If the graphics card runs out of memory, Rio's answers arrive late or not at all.
- **Rio's new lines are text only.** The original voice acting is untouched, and nobody's voice was cloned.
- **Free talk works in 30 rooms**, the whole story except a few short scenes. The bonus games are as they were.
- **She gets things wrong sometimes**, like any language model.
- **English has only been tested with a synthetic American voice** so far, and a strong foreign accent can confuse it. Feedback from real speakers is very welcome.

## Troubleshooting

| Problem | What to do |
|---|---|
| **"The disc could not be converted"** | The image is not Lifeline USA (SLUS-20848), or it is damaged. Check that it is a single `.iso` of 3,777,593,344 bytes. |
| **"The data pack does not open with this game"** | Same as above, or the game was converted with a different version of the port. Install again into an empty folder. |
| **The installer stops while downloading** | Run it again with the same folder. It resumes. |
| **"Free Rio won't start"**, or she never gets ready | Close other programs that use the graphics card, update the NVIDIA driver, then restart the PC: low memory is the usual cause. |
| **Rio's answers are slow or missing** | Something else is using the graphics card. She needs about 22 GB of it. |
| **She doesn't hear you, or hears something else** | Choose the microphone in **Options > Microphone** and watch the level. Hold the button before you start talking. |
| **Something is missing after installing** | In the `mod` folder, run `powershell -ExecutionPolicy Bypass -File install.ps1 -Game "C:\path\to\Lifeline" -Check` |

Still stuck? [Open an issue](https://github.com/thjabba/lifeline/issues) and say what happened. The logs are in the game's folder: `user\rio.log` and `user\rio_log\modello.log`. Read them before you post them: `rio.log` contains what you said to Rio.

## What's next

### A lighter model, for less powerful PCs

**This is the most important step.** A 24 GB card is out of reach for most people, and Rio does not need everything a general 31B model knows. A smaller model, distilled or fine-tuned on her way of talking, should run on far more PCs.

It is not done yet, and anyone can take it on. [`mod/README.md`](mod/README.md#trying-another-model) explains how to try another model, what it must be able to do, and how to use the current one as a teacher.

### Your language

English and Italian are ready. Speech models already exist for German, French, Spanish, Portuguese, Dutch, Polish, Ukrainian and others, and the tools that made the English version work for any language.

**[Add a language](docs/ADD_A_LANGUAGE.md)** explains the work step by step, with a text to give to a coding agent. You need to speak the language well; you don't need to be a programmer.

### Also welcome

AMD cards, Linux and Steam Deck (the port already runs there, this mod does not yet), and anyone who tries the game with a real English voice. Open an issue and tell us how it goes.

## Credits and legal

- **[S95Sedan](https://github.com/S95Sedan/lifeline)** made the native PC port this mod is built on. All the code outside `mod/` is theirs, or changes to theirs. The port has no license, and this fork doesn't give you one for it: [permission has been asked](https://github.com/S95Sedan/lifeline/issues/3).
- **[ThJabba](https://github.com/thjabba)** designed, directed and tested the mod. The code was written with AI coding agents (Claude Code).
- The code in [`mod/`](mod) is under the [MIT license](mod/LICENSE). That does not cover the data pack, which derives from the game.
- **The data pack** (`mod/rio-data.pack`) holds subtitles, voice commands and room descriptions derived from the game. It is locked, and opens only with files converted from your own disc.
- **Downloaded by the installer, under their own licenses:** Gemma 4 (Apache 2.0), llama.cpp (MIT), NVIDIA CUDA libraries (NVIDIA license), ONNX Runtime (MIT), Microsoft's C++ runtime (Microsoft license), Python (PSF), and the FastConformer models by NVIDIA for [English](https://huggingface.co/nvidia/stt_en_fastconformer_hybrid_large_pc) and [Italian](https://huggingface.co/nvidia/stt_it_fastconformer_hybrid_large_pc) (CC BY 4.0), exported to ONNX by [OpenVoiceOS](https://huggingface.co/OpenVoiceOS-Model-Exports).

This is a free, unofficial fan project. It is not affiliated with or endorsed by Sony Interactive Entertainment or anyone who made the game. Lifeline / Operator's Side, its characters and its artwork belong to their owners.
