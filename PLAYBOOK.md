# Playbook: edição em lote, da pasta vazia à pasta editada

## 1. O que você vai construir

Um sistema que guarda o seu jeito de editar num arquivo de regras e aplica as mesmas regras em todos os vídeos de fala de uma pasta. Ele
roda no seu computador, faz 3 vídeos, espera o seu aceite, edita o resto e mede cada um.

```mermaid
flowchart LR
  A[aprender/ e meus/] -->|a IA tira as regras| C[cerebro.json: regra + porquê]
  C --> E[estilos/: o que muda em cada tipo]
  B[bruto/ só leitura] --> L[lote]
  P[palavras/ tempo de cada palavra] --> L
  E --> L
  L --> Q[piloto/ 3 vídeos]
  Q -->|você assiste e comenta| C
  Q -->|você aprova| R[pronto/]
  R --> M[consistência: antes e depois]
```

## 2. Antes de começar

- Python 3.10 ou mais novo e FFmpeg com `libass`. Testado em Linux, com Python 3.12. Mac e Windows: ainda não testamos.
- Claude Code, para ensinar o cérebro. Precisa de um plano pago do Claude (confira o preço no site oficial). Editar não gasta IA.
- Um transcritor que dê o tempo de cada palavra, como o Whisper, se você quiser legenda.
- Mais de 60 GB livres no disco, ou mude o limite com `--piso-gb`.
- Custo do kit: zero.

## 3. A árvore final

```
edit-150-videos/
├── kit/
│   ├── __main__.py      os comandos: novo, conferir, lote, aprovar, consistencia, pausas
│   ├── cerebro.py       confere as regras e junta cérebro + estilo
│   ├── editar.py        edita um vídeo e mede o resultado
│   ├── fila.py          piloto, aceite, lote, retomada, disco e descanso
│   ├── medir.py         consistência da pasta e pausas escondidas
│   └── comum.py         conversa com o FFmpeg, lê palavras e grava arquivos com segurança
├── modelos/             cérebro de partida e três estilos
├── prompts/             os 5 pedidos, na ordem
├── skill/               a receita que a sua IA segue
├── exemplo/             o nosso cérebro e as medidas dos 150 vídeos
├── tests/               31 testes
└── minha-edicao/        criada por você (fora do Git)
    ├── aprender/  referencias/  meus/deram-certo/  meus/falharam/
    ├── bruto/<estilo>/  palavras/<estilo>/   (ou soltos, se for um estilo só)
    ├── cerebro.json  estilos/
    └── piloto/  pronto/  anteriores/  estado/
```

## 4. Passos

### Passo 1: o kit na sua máquina

**Objetivo:** baixar e provar que funciona aí. **Quem faz:** 🧠

```bash
git clone https://github.com/inematds/edit-150-videos && cd edit-150-videos
python3 -m unittest
```

**Conferência:** a última linha diz `OK`, com 31 testes. Aqui levou 25 segundos.

Vai construir em vez de baixar? Peça ao Claude Code, numa pasta vazia, um módulo por vez, na ordem dos passos abaixo. Use este começo:

```text
Vamos construir em Python 3.10, só com a biblioteca padrão e o FFmpeg, um editor de vídeos de fala em lote. Os vídeos originais
nunca são alterados, renomeados nem apagados. Escreva o teste antes de cada função. Pare no fim de cada módulo e me mostre os testes.
```

### Passo 2: a pasta de trabalho

**Objetivo:** separar o que ensina, o que inspira e o que vai ser editado. **Quem faz:** 🧠

```bash
python3 -m kit novo minha-edicao
```

**Conferência:** `pasta pronta: minha-edicao`

Ponha em `aprender/` aulas de **um** editor; em `referencias/`, o visual que você admira; em `meus/`, de 3 a 5 vídeos seus que deram certo e de
3 a 5 que falharam; em `bruto/`, os vídeos a editar. Há mais de um tipo? Use uma subpasta por estilo: `bruto/vertical/`, `bruto/aula/`.

### Passo 3: o cérebro

**Objetivo:** cada regra com o que fazer, o porquê, a origem e um valor que dá para medir. **Quem faz:** 🤖, com você

Cole o pedido de [`prompts/02-aprender.md`](prompts/02-aprender.md). Cada regra sai assim, em `minha-edicao/cerebro.json`:

```json
{"id": "enquadramento",
 "regra": "O rosto fica no centro do quadro em pé: nesta câmera ele está um pouco à direita.",
 "porque": "No piloto o lado direito do rosto saiu cortado, porque o centro da imagem não é o centro do rosto.",
 "origem": "correção do piloto 1 (28/12/2026)",
 "valores": {"formato": "9:16", "foco_x": 0.55}}
```

Os valores que o programa entende estão em `PARAMETROS`, no começo de [`kit/cerebro.py`](kit/cerebro.py), com o mínimo e o máximo de cada um.

```bash
python3 -m kit conferir minha-edicao
```

**Conferência:** `cérebro ok: 6 regras, todas com porquê`

**Para construir:** peça ao Claude Code:

```text
Escreva cerebro.py. Uma tabela diz cada parâmetro, o tipo e os limites. conferir() recusa: regra sem porquê (menos de 5 palavras),
valor fora do limite, valor desconhecido, duas regras mandando no mesmo valor e valor que nenhuma regra define. Mais de um professor
é aviso. juntar() soma o cérebro e o estilo, e o estilo só muda valor com porquê. assinatura() é um resumo curto dos valores: mudou uma
regra, muda a assinatura.
```

### Passo 4: um estilo por tipo

**Objetivo:** herdar o cérebro e mudar só o necessário. **Quem faz:** 🤖, com você

Pedido: [`prompts/03-estilos.md`](prompts/03-estilos.md). O estilo de momento forte, inteiro:

```json
{"nome": "momento-forte", "para": "Trecho de emoção ou história, em que o silêncio faz parte", "muda": {
  "pausa_corta_s": {"valor": 1.8, "porque": "Num trecho de emoção o silêncio diz alguma coisa e não pode sumir."},
  "pausa_deixa_s": {"valor": 1.0, "porque": "Um segundo inteiro deixa a frase forte assentar antes da próxima."},
  "zoom_corte": {"valor": 1.0, "porque": "Aproximar a câmera a cada corte distrai de quem está contando."}
}}
```

**Conferência:** `python3 -m kit conferir minha-edicao` → `estilo momento-forte: ok (9:16, -14 LUFS, legenda sim)`

### Passo 5: as palavras com tempo

**Objetivo:** a legenda saber quando cada palavra é dita. **Quem faz:** ⚙️

Um arquivo por vídeo, com o mesmo nome: `bruto/v001.mp4` → `palavras/v001.json`, e `bruto/aula/x.mp4` → `palavras/aula/x.json`. Serve o JSON do Whisper com tempo por palavra, ou uma lista
`[{"word": "Oi", "start": 0.1, "end": 0.3}]`. Com o Whisper instalado, o comando é:

```bash
whisper minha-edicao/bruto/*.mp4 --language pt --word_timestamps True --output_format json --output_dir minha-edicao/palavras
```

No nosso teste as transcrições já estavam prontas, então este comando **não** foi medido por nós. Sem transcrição, mude `legenda` para `false`.

### Passo 6: editar um vídeo

**Objetivo:** pausa, quadro, legenda e volume, nesta ordem, num arquivo novo. **Quem faz:** ⚙️

O coração é `plano()`, em [`kit/editar.py`](kit/editar.py): o silêncio longo vira um respiro, metade de cada lado, e o corte cai sempre no
limite de um quadro, para fora, sem comer fala.

**Para construir:** peça ao Claude Code:

```text
Escreva editar.py. Ache o silêncio pelo som (silencedetect), não pela transcrição. Monte a lista de trechos que ficam e corte imagem e som pela
mesma lista. Recorte no formato pedido com o rosto em foco_x, alterne uma aproximação leve a cada corte, escreva a legenda em ASS com poucas
palavras e quebra no ponto, e iguale o volume com loudnorm em duas passadas. No fim, meça o arquivo pronto e reprove o que saiu da regra: formato,
volume, pico, pausa que sobrou, som e imagem com fim diferente. Reprovado não vai para a pasta final.
Teste com: som que começa atrasado, celular gravado em pé, arquivo cortado no meio, nome com espaço e aspas, vídeo sem som.
```

### Passo 7: o piloto

**Objetivo:** ver com os seus olhos o que o número não mostra. **Quem faz:** ⚙️ edita, 🧠 assiste

Um piloto para cada estilo, mesmo que ele tenha menos de 3 vídeos. O exemplo é com o `vertical`.

```bash
python3 -m kit lote minha-edicao --estilo vertical --piloto
```

**Conferência:** `3 prontos, 0 já estavam, 0 com erro`, e três arquivos em `piloto/vertical/`.

Assista com som e sem som. Cada comentário vira regra no cérebro ([`prompts/04-piloto.md`](prompts/04-piloto.md)). Rode de novo até gostar, e então:

```bash
python3 -m kit aprovar minha-edicao --estilo vertical
```

**Conferência:** `piloto aprovado para 'vertical' (9:16). Agora o lote pode rodar.`

### Passo 8: a pasta inteira

**Objetivo:** aplicar em todos, sem vigiar. **Quem faz:** ⚙️

```bash
python3 -m kit lote minha-edicao --estilo vertical --paralelo 4
```

**Conferência:** uma linha por vídeo e o total no fim. Rode o mesmo comando outra vez: ele responde `0 prontos, 5 já estavam` (no teste com 5).

**Para construir:** peça ao Claude Code:

```text
Escreva fila.py. O lote só roda com o piloto aprovado, e o aceite vale para aquelas regras e aqueles arquivos: mudou um, o piloto volta. Guarde um
registro por vídeo, gravado de uma vez só, para retomar depois de uma queda. Um vídeo com erro não para os outros. Pare com menos de 60 GB livres, sem
apagar nada. A cada 4 h, descanse 30 min. Vídeos em bruto/<estilo>/ só entram no lote daquele estilo. Dois lotes na mesma pasta ao mesmo tempo: recuse. Ao refazer, a versão antiga vai para anteriores/.
```

### Passo 9: a conferência

**Objetivo:** a mesma régua para todos. **Quem faz:** ⚙️, e você olha uma amostra

```bash
python3 -m kit consistencia minha-edicao --estilo vertical
```

**Conferência:** esta é a saída real do teste com 5 vídeos:

```
== APROVADO == 5 de 5 vídeos prontos no estilo vertical
  volume: de -20.1 a -17.7 LUFS antes; de -14.5 a -14.0 LUFS depois
  maior pausa: de 0.44 a 0.65 s antes; de 0.43 a 0.59 s depois
  tempo: 3.5 min entraram, 3.5 min saíram
  isto mede volume, pausa e formato; rosto e legenda, só olhando
```

A pausa quase não mudou porque o modelo só corta a partir de 0,6 s. Com a nossa regra, de 0,45 s, o resultado dos 150 vídeos está em
[`exemplo/prova`](exemplo/prova).

Para ver por que o corte segue o som:

```bash
python3 -m kit pausas minha-edicao/bruto/v001.mp4 minha-edicao/palavras/v001.json
```

**Conferência:** neste vídeo, `21 pausas no som, 4 aparecem no texto`.

## 5. Agendamento e monitoramento

Não há agendamento: você roda quando a pasta enche. O andamento aparece na tela, e o registro de cada vídeo fica em
`minha-edicao/estado/<estilo>.json`, com a situação, o tempo e o erro. Para parar, `Ctrl+C`. Para continuar, o mesmo comando.

## 6. Quando der errado

| O que aparece | O que é | O que fazer |
|---|---|---|
| `falta aprovar o piloto` | uma regra, um bruto ou uma transcrição do piloto mudou depois do aceite | rode o piloto, assista e aprove |
| `falta o porquê` | regra com menos de 5 palavras de motivo | escreva por que você quer assim |
| `conflito em …` | duas regras mandam no mesmo valor | fique com uma |
| `não passou na conferência: pico …` | som perto de estourar | o kit já tenta de novo com limitador; se insistir, olhe a gravação |
| `PAREI: … GB livres` | disco chegou no piso | libere espaço e rode o mesmo comando |
| números certos e vídeo ruim | a régua não vê rosto nem legenda | volte ao piloto e escreva a regra que faltou |

As falhas que encontramos ao construir estão em [`FALHAS.md`](FALHAS.md).

## 7. Próximos passos

- **Outra câmera ou outra sala:** crie um estilo para ela, com `foco_x` e `legenda_altura` próprios, e faça outro piloto.
- **Vídeo longo:** escolha os trechos antes, com [claude-edita-seu-video](https://github.com/inematds/claude-edita-seu-video).
- **Animação, música e imagem de apoio:** depois do lote, nos vídeos que merecem, com [editor-de-reels](https://github.com/inematds/editor-de-reels).
- **Outro trabalho repetido:** o método serve sem o programa. Regra com porquê, piloto de 3 com o seu olho, e só então o lote.

Rodado do zero em 29/12/2026, numa cópia limpa do repositório, com 5 vídeos: passos 1, 2, 5 (com transcrição pronta), 7, 8 e 9, mais as conferências
dos passos 3 e 4 com o cérebro de partida. Os pedidos “Para construir” descrevem o kit pronto; não refizemos o código a partir deles.
