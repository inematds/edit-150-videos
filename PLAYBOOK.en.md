# Playbook: batch editing, from empty folder to edited folder

## 1. What you're going to build

A system that stores your editing style in a rules file and applies the same rules to every talking video in a folder. It
runs on your computer, makes 3 videos, waits for your approval, edits the rest, and measures each one.

```mermaid
flowchart LR
  A[aprender/ e meus/] -->|the AI extracts the rules| C[cerebro.json: rule + why]
  C --> E[estilos/: what changes for each type]
  B[bruto/ read-only] --> L[batch]
  P[palavras/ timing of each word] --> L
  E --> L
  L --> Q[piloto/ 3 videos]
  Q -->|you watch and comment| C
  Q -->|you approve| R[pronto/]
  R --> M[consistency: before and after]
```

## 2. Before you start

- Python 3.10 or newer and FFmpeg with `libass`. Tested on Linux, with Python 3.12. Mac and Windows: we haven't tested them yet.
- Claude Code, to teach the brain. It requires a paid Claude plan (check the price on the official website). Editing uses no AI.
- A transcriber that gives the timing of each word, such as Whisper, if you want captions.
- More than 60 GB of free disk space, or change the limit with `--piso-gb`.
- Cost of the kit: zero.

## 3. The final tree

```
edit-150-videos/
├── kit/
│   ├── __main__.py      the commands: novo, conferir, lote, aprovar, consistencia, pausas
│   ├── cerebro.py       checks the rules and merges brain + style
│   ├── editar.py        edits a video and measures the result
│   ├── fila.py          pilot, approval, batch, resume, disk, and rest
│   ├── medir.py         folder consistency and hidden pauses
│   └── comum.py         talks to FFmpeg, reads words, and saves files safely
├── modelos/             starter brain and three styles
├── prompts/             the 5 requests, in order
├── skill/               the recipe your AI follows
├── exemplo/             our brain and the measurements of the 150 videos
├── tests/               31 tests
└── minha-edicao/        created by you (outside Git)
    ├── aprender/  referencias/  meus/deram-certo/  meus/falharam/
    ├── bruto/<estilo>/  palavras/<estilo>/   (or loose, if there's only one style)
    ├── cerebro.json  estilos/
    └── piloto/  pronto/  anteriores/  estado/
```

## 4. Steps

### Step 1: the kit on your machine

**Goal:** download it and prove it works there. **Who does it:** 🧠

```bash
git clone https://github.com/inematds/edit-150-videos && cd edit-150-videos
python3 -m unittest
```

**Check:** the last line says `OK`, with 31 tests. Here it took 25 seconds.

Going to build it instead of downloading? Ask Claude Code, in an empty folder, for one module at a time, in the order of the steps below. Use this opening:

```text
Let's build a batch editor for talking-head videos in Python 3.10, using only the standard library and FFmpeg. The original videos
are never changed, renamed, or deleted. Write the test before each function. Stop at the end of each module and show me the tests.
```

### Step 2: the working folder

**Goal:** separate what teaches, what inspires, and what will be edited. **Who does it:** 🧠

```bash
python3 -m kit novo minha-edicao
```

**Check:** `pasta pronta: minha-edicao`

In `aprender/`, put lessons from **one** editor; in `referencias/`, the look you admire; in `meus/`, 3 to 5 of your videos that worked and
3 to 5 that flopped; in `bruto/`, the videos to edit. Have more than one type? Use one subfolder per style: `bruto/vertical/`, `bruto/aula/`.

### Step 3: the brain

**Goal:** every rule with what to do, why, where it came from, and a value you can measure. **Who does it:** 🤖, with you

Paste the prompt from [`prompts/02-aprender.md`](prompts/02-aprender.md). Each rule comes out like this, in `minha-edicao/cerebro.json`:

```json
{"id": "enquadramento",
 "regra": "O rosto fica no centro do quadro em pé: nesta câmera ele está um pouco à direita.",
 "porque": "No piloto o lado direito do rosto saiu cortado, porque o centro da imagem não é o centro do rosto.",
 "origem": "correção do piloto 1 (28/12/2026)",
 "valores": {"formato": "9:16", "foco_x": 0.55}}
```

The values the program understands are in `PARAMETROS`, at the top of [`kit/cerebro.py`](kit/cerebro.py), with the minimum and maximum for each one.

```bash
python3 -m kit conferir minha-edicao
```

**Check:** `cérebro ok: 6 regras, todas com porquê`

**To build it:** ask Claude Code:

```text
Write cerebro.py. A table lists each parameter, its type, and its limits. conferir() rejects: a rule without a reason (fewer than 5 words),
a value out of bounds, an unknown value, two rules controlling the same value, and a value that no rule defines. More than one teacher
is a warning. juntar() combines the brain and the style, and the style only changes a value if it gives a reason. assinatura() is a short digest of the values: change a
rule, and the signature changes.
```

### Step 4: one style per type

**Goal:** inherit the brain and change only what's needed. **Who does it:** 🤖, with you

Prompt: [`prompts/03-estilos.md`](prompts/03-estilos.md). Here's the whole style for a powerful moment:

```json
{"nome": "momento-forte", "para": "Trecho de emoção ou história, em que o silêncio faz parte", "muda": {
  "pausa_corta_s": {"valor": 1.8, "porque": "Num trecho de emoção o silêncio diz alguma coisa e não pode sumir."},
  "pausa_deixa_s": {"valor": 1.0, "porque": "Um segundo inteiro deixa a frase forte assentar antes da próxima."},
  "zoom_corte": {"valor": 1.0, "porque": "Aproximar a câmera a cada corte distrai de quem está contando."}
}}
```

**Check:** `python3 -m kit conferir minha-edicao` → `estilo momento-forte: ok (9:16, -14 LUFS, legenda sim)`

### Step 5: the timed words

**Goal:** let the captions know when each word is spoken. **Who does it:** ⚙️

One file per video, with the same name: `bruto/v001.mp4` → `palavras/v001.json`, and `bruto/aula/x.mp4` → `palavras/aula/x.json`. You can use Whisper's JSON with word-level timestamps, or a list
`[{"word": "Oi", "start": 0.1, "end": 0.3}]`. With Whisper installed, the command is:

```bash
whisper minha-edicao/bruto/*.mp4 --language pt --word_timestamps True --output_format json --output_dir minha-edicao/palavras
```

`--language pt` matches our Portuguese recordings. For audio in English, use `--language en`.

In our test the transcripts were already done, so we did **not** measure this command. Without a transcript, set `legenda` to `false`.

### Step 6: edit one video

**Goal:** pause, framing, caption, and volume, in this order, in a new file. **Who does it:** ⚙️

The core is `plano()`, in [`kit/editar.py`](kit/editar.py): a long silence becomes a short breath, half on each side, and the cut always lands on a
frame boundary, rounded outward, without clipping speech.

**To build it:** ask Claude Code:

```text
Write editar.py. Find silence by the sound (silencedetect), not by the transcript. Build the list of segments to keep and cut picture and sound using the
same list. Crop to the requested format with the face at foco_x, alternate a slight zoom-in at each cut, write the caption in ASS with few
words and a break at the period, and level the volume with two-pass loudnorm. At the end, measure the finished file and fail anything that broke a rule: format,
volume, peak, leftover pause, sound and picture ending at different times. A failed file doesn't go to the final folder.
Test with: sound that starts late, a phone video shot vertically, a file cut off halfway, a name with spaces and quotes, a video with no sound.
```

### Step 7: the pilot

**Goal:** see with your own eyes what the numbers don't show. **Who does it:** ⚙️ edits, 🧠 watches

One pilot for each style, even if it has fewer than 3 videos. The example uses `vertical`.

```bash
python3 -m kit lote minha-edicao --estilo vertical --piloto
```

**Check:** `3 prontos, 0 já estavam, 0 com erro`, and three files in `piloto/vertical/`.

Watch with sound and without sound. Each comment becomes a rule in the brain ([`prompts/04-piloto.md`](prompts/04-piloto.md)). Run it again until you like it, and then:

```bash
python3 -m kit aprovar minha-edicao --estilo vertical
```

**Check:** `piloto aprovado para 'vertical' (9:16). Agora o lote pode rodar.`

### Step 8: the whole folder

**Goal:** apply it to all of them, without babysitting. **Who does it:** ⚙️

```bash
python3 -m kit lote minha-edicao --estilo vertical --paralelo 4
```

**Check:** one line per video and the total at the end. Run the same command again: it answers `0 prontos, 5 já estavam` (in the test with 5).

**To build it:** ask Claude Code:

```text
Write fila.py. The batch only runs with an approved pilot, and the approval applies to those rules and those files: if one changes, the pilot is required again. Keep one
record per video, written all at once, so it can resume after a crash. A video with an error doesn't stop the others. Stop when there's less than 60 GB free, without
deleting anything. Every 4 h, rest for 30 min. Videos in bruto/<estilo>/ only go into that style's batch. Two batches on the same folder at the same time: refuse. When redoing, the old version goes to anteriores/.
```

### Step 9: the check

**Goal:** the same yardstick for everyone. **Who does it:** ⚙️, and you look at a sample

```bash
python3 -m kit consistencia minha-edicao --estilo vertical
```

**Check:** this is the actual output from the test with 5 videos:

```
== APROVADO == 5 de 5 vídeos prontos no estilo vertical
  volume: de -20.1 a -17.7 LUFS antes; de -14.5 a -14.0 LUFS depois
  maior pausa: de 0.44 a 0.65 s antes; de 0.43 a 0.59 s depois
  tempo: 3.5 min entraram, 3.5 min saíram
  isto mede volume, pausa e formato; rosto e legenda, só olhando
```

The pause barely changed because the template only cuts from 0.6 s up. With our rule, 0.45 s, the result for the 150 videos is in
[`exemplo/prova`](exemplo/prova).

To see why the cut follows the sound:

```bash
python3 -m kit pausas minha-edicao/bruto/v001.mp4 minha-edicao/palavras/v001.json
```

**Check:** in this video, `21 pausas no som, 4 aparecem no texto`.

## 5. Scheduling and monitoring

There's no scheduling: you run it when the folder fills up. Progress shows on screen, and each video's record is in
`minha-edicao/estado/<estilo>.json`, with the status, the time, and the error. To stop, `Ctrl+C`. To resume, run the same command.

## 6. When things go wrong

| What shows up | What it is | What to do |
|---|---|---|
| `falta aprovar o piloto` | a rule, a raw file, or a pilot transcript changed after approval | run the pilot, watch it, and approve |
| `falta o porquê` | a rule with a reason shorter than 5 words | write why you want it that way |
| `conflito em …` | two rules control the same value | keep one |
| `não passou na conferência: pico …` | audio close to clipping | the kit already retries with a limiter; if it persists, check the recording |
| `PAREI: … GB livres` | the disk hit the minimum free space | free up space and run the same command |
| right numbers and a bad video | the yardstick doesn't see faces or captions | go back to the pilot and write the missing rule |

The failures we found while building it are in [`FALHAS.md`](FALHAS.md).

## 7. Next steps

- **Another camera or another room:** create a style for it, with its own `foco_x` and `legenda_altura`, and run another pilot.
- **Long video:** pick the segments first, with [claude-edita-seu-video](https://github.com/inematds/claude-edita-seu-video).
- **Animation, music, and supporting images:** after the batch, on the videos that deserve it, with [editor-de-reels](https://github.com/inematds/editor-de-reels).
- **Another repetitive task:** the method works without the program. A rule with a reason, a pilot of 3 reviewed by your own eyes, and only then the batch.

Run from scratch on 12/29/2026, on a clean copy of the repository, with 5 videos: steps 1, 2, 5 (with a ready-made transcript), 7, 8, and 9, plus the checks
for steps 3 and 4 with the starter brain. The “To build” prompts describe the finished kit; we didn't rebuild the code from them.
