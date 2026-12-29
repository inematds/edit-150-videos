# Batch editing: teach your style once, and the AI edits the whole folder

[![Batch editing: teach once and the AI edits the whole folder](guia/assets/banner-en.jpg)](https://inematds.github.io/edit-150-videos/guia/en/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

📖 **User guide:** https://inematds.github.io/edit-150-videos/guia/en/ · 🛠️ **Build from scratch:** [playbook](PLAYBOOK.en.md)

## What it is

You fix the captions on one video, and on the next one the AI gets them wrong again. This free kit saves your editing style in a rules file,
the brain, and applies the same rules to every video in a folder. It shortens pauses, centers the face in the frame, adds
captions, and evens out the volume. It's for people who record lots of videos talking to the camera. You need a computer, Claude Code
(the AI that works inside it), and FFmpeg, which is free. You don't need to know how to code.

## Ask your AI to do it with you

```
Read the repository https://github.com/inematds/edit-150-videos (README.md and skill/edicao-em-lote/SKILL.md).
Explain to me in plain language what it does and what it doesn't do. Don't install or change anything before I say yes.
Once I say yes: download the kit, run the tests, and follow the requests in the prompts/ folder, one at a time, stopping at the end of each.
Don't delete any of my videos, don't use any paid service, and don't publish anything without asking me.
```

## How it works

1. **Teach.** You hand over lessons from a single editor, your best and worst videos, and your rules. The AI writes the brain: what
   to do, why, and where it came from.
2. **One style for each type.** Straight talk, lessons, and emotional moments inherit the brain and change only what's needed.
3. **Pilot of 3.** You watch. Each comment you make becomes a rule.
4. **The whole folder.** It only runs after you approve. If it crashes, it picks up where it left off.
5. **Check.** Volume, pauses, and format of every video, before and after. Whatever fails isn't delivered.

## What we measured (12/28/2026)

We ran the kit on 150 recordings of our own, featuring Nei's avatar, up to 1 minute each.

| | In | Out |
|---|---|---|
| Videos | 150 | 150 (149 on the first pass; 1 was blocked for peak volume and came out on the second) |
| Volume | from −22.0 to −17.0 LUFS | from −14.6 to −13.9 LUFS |
| Longest pause | from 0.42 to 1.24 s | from 0.31 to 0.45 s |
| Video length | 99.9 min | 97.4 min |
| Computer work | | 15.3 min, on 20 cores, with other programs running |

The time **does not include** transcription (it was already done) or the minutes we spent watching the pilot. These recordings are similar to each other, shot on the
same camera: with different cameras, make one style for each.

- **Numbers don't see everything.** In the [first pilot](exemplo/prova/piloto-1-errado.jpg), the check passed, but the captions covered the mouth and
  the face was cut off. Only the human eye caught it. Two rules later, [it looked like this](exemplo/prova/piloto-aprovado.jpg), and they apply to every video.
- **Without rules, the AI repeats the mistake.** We asked Claude for the same reel 6 times, with no rules. The answers were nearly identical, and in all 6 the captions
  sat at the height that covered the mouth in the pilot (0.70 to 0.72). With the brain, all 6 followed our height (0.83).
- **Text hides the pauses.** In 30 recordings, the audio had 420 pauses of 0.3 s or longer, and only 26 showed up in the Whisper transcript. That's why the
  kit cuts based on the audio.

## How much it costs

The kit is free and doesn't call any paid service. You pay for your Claude plan; check the price on the official website. The AI uses your plan's limit to learn
your style and read your comments. Editing the folder is your computer's job and uses no AI.

## What's in the kit

This kit is for editing many talking-head videos to the same standard, without repeating corrections. For that, you get:

- **[Brain](modelos/cerebro.json)**: a template with 6 rules, each with its reason. A rule without a reason, or two rules that clash, won't pass.
- **[Three styles](modelos/estilos/)**: vertical, lesson, and strong moment, where the silence stays.
- **[Editor](kit/editar.py)**: pauses, framing, captions, and volume for one video.
- **[Batch](kit/fila.py)**: pilot, approval, resume, minimum free disk space, and computer rest breaks.
- **[Meter](kit/medir.py)**: consistency across the folder and pauses that the text hides.
- **[5 ready-made prompts](prompts/)** and the **[skill](skill/edicao-em-lote/SKILL.md)** for your AI.
- **[Playbook](PLAYBOOK.en.md)**: how to build from scratch, from an empty folder to a running batch.
- **[Measured example](exemplo/)**, with the [spreadsheet of the 150 videos](exemplo/prova/medidas-por-video.csv), and **[31 tests](tests/test_kit.py)**.

## What it doesn't do

It doesn't pick clips from a long video, switch cameras, or add animation, B-roll, or music, and it doesn't promise views.
To edit one video at a time with those features: [editor-de-reels](https://github.com/inematds/editor-de-reels) and
[claude-edita-seu-video](https://github.com/inematds/claude-edita-seu-video).

---

## Technical installation

You need Python 3.10 or newer and FFmpeg with `libass`. Tested on Linux; on Mac and Windows, **we haven't tested it yet**. No pip dependencies.

```bash
git clone https://github.com/inematds/edit-150-videos && cd edit-150-videos
python3 -m unittest -v
```

Are all your videos the same type? Leave them loose in `bruto/`. Do you have reels and lessons? Put each group in `bruto/<estilo>/` (for example,
`bruto/aula/`): each style edits only its own videos and has its own pilot.

Prepare the transcript **before** the pilot. Captions need the timing of each word in `palavras/<video name>.json` (or `palavras/<style>/<name>.json`), in the format `[{"word", "start", "end"}]` or in Whisper's JSON with
word-level timing. Without it, turn off the `legenda` rule.

Nothing of yours gets deleted: the raw footage is only read, a redone version sends the old one to `anteriores/`, and with less than 60 GB free the batch stops and warns you
(`--piso-gb`). Every 4 h it rests for 30 min (`--trabalha-h`, `--descansa-min`).

## The process, from start to finish

1. 🧠 Create the folder: `python3 -m kit novo minha-edicao`
2. 🧠 Put the videos in `bruto/` or `bruto/<estilo>/` and the transcripts in `palavras/`, in the same place
3. 🧠 Teach the brain with `prompts/02-aprender.md` and check it: `python3 -m kit conferir minha-edicao`
4. ⚙️ Pilot, one per style: `python3 -m kit lote minha-edicao --estilo vertical --piloto`
5. 🧠 Watch it in `piloto/vertical/`, turn comments into rules, and approve: `python3 -m kit aprovar minha-edicao --estilo vertical`
6. ⚙️ Batch: `python3 -m kit lote minha-edicao --estilo vertical --paralelo 4`
7. ⚙️ Check (uses the saved measurements for each video and rejects files that changed afterward): `python3 -m kit consistencia minha-edicao --estilo vertical`

Made for the community · [INEMA.CLUB](https://inema.club) · MIT License
