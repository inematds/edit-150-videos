# Playbook: edición por lotes, de la carpeta vacía a la carpeta editada

## 1. Lo que vas a construir

Un sistema que guarda tu forma de editar en un archivo de reglas y aplica las mismas reglas a todos los videos hablados de una carpeta. Se
ejecuta en tu computadora, hace 3 videos, espera tu aprobación, edita el resto y mide cada uno.

```mermaid
flowchart LR
  A[aprender/ e meus/] -->|la IA extrae las reglas| C[cerebro.json: regla + porqué]
  C --> E[estilos/: lo que cambia en cada tipo]
  B[bruto/ solo lectura] --> L[lote]
  P[palavras/ tiempo de cada palabra] --> L
  E --> L
  L --> Q[piloto/ 3 videos]
  Q -->|tú miras y comentas| C
  Q -->|tú apruebas| R[pronto/]
  R --> M[consistencia: antes y después]
```

## 2. Antes de empezar

- Python 3.10 o más nuevo y FFmpeg con `libass`. Probado en Linux, con Python 3.12. Mac y Windows: todavía no los probamos.
- Claude Code, para enseñarle al cerebro. Necesita un plan de pago de Claude (consulta el precio en el sitio oficial). Editar no gasta IA.
- Un transcriptor que dé el tiempo de cada palabra, como Whisper, si quieres subtítulos.
- Más de 60 GB libres en el disco, o cambia el límite con `--piso-gb`.
- Costo del kit: cero.

## 3. El árbol final

```
edit-150-videos/
├── kit/
│   ├── __main__.py      los comandos: novo, conferir, lote, aprovar, consistencia, pausas
│   ├── cerebro.py       revisa las reglas y une cerebro + estilo
│   ├── editar.py        edita un video y mide el resultado
│   ├── fila.py          piloto, aprobación, lote, reanudación, disco y descanso
│   ├── medir.py         consistencia de la carpeta y pausas ocultas
│   └── comum.py         se comunica con FFmpeg, lee palabras y guarda archivos de forma segura
├── modelos/             cerebro inicial y tres estilos
├── prompts/             los 5 pedidos, en orden
├── skill/               la receta que sigue tu IA
├── exemplo/             nuestro cerebro y las medidas de los 150 videos
├── tests/               31 pruebas
└── minha-edicao/        la creas tú (fuera de Git)
    ├── aprender/  referencias/  meus/deram-certo/  meus/falharam/
    ├── bruto/<estilo>/  palavras/<estilo>/   (o sueltos, si es un solo estilo)
    ├── cerebro.json  estilos/
    └── piloto/  pronto/  anteriores/  estado/
```

## 4. Pasos

### Paso 1: el kit en tu máquina

**Objetivo:** descargarlo y comprobar que funciona ahí. **Quién lo hace:** 🧠

```bash
git clone https://github.com/inematds/edit-150-videos && cd edit-150-videos
python3 -m unittest
```

**Verificación:** la última línea dice `OK`, con 31 pruebas. Aquí tardó 25 segundos.

¿Vas a construirlo en vez de descargarlo? Pídele a Claude Code, en una carpeta vacía, un módulo a la vez, en el orden de los pasos de abajo. Usa este comienzo:

```text
Vamos a construir en Python 3.10, solo con la biblioteca estándar y FFmpeg, un editor por lotes de videos hablados. Los videos originales
nunca se modifican, renombran ni borran. Escribe la prueba antes de cada función. Detente al final de cada módulo y muéstrame las pruebas.
```

### Paso 2: la carpeta de trabajo

**Objetivo:** separar lo que enseña, lo que inspira y lo que se va a editar. **Quién lo hace:** 🧠

```bash
python3 -m kit novo minha-edicao
```

**Verificación:** `pasta pronta: minha-edicao`

Pon en `aprender/` clases de **un** editor; en `referencias/`, el estilo visual que admiras; en `meus/`, de 3 a 5 videos tuyos que funcionaron bien y de
3 a 5 que fallaron; en `bruto/`, los videos a editar. ¿Hay más de un tipo? Usa una subcarpeta por estilo: `bruto/vertical/`, `bruto/aula/`.

### Paso 3: el cerebro

**Objetivo:** cada regla con qué hacer, el porqué, el origen y un valor que se pueda medir. **Quién lo hace:** 🤖, contigo

Pega el pedido de [`prompts/02-aprender.md`](prompts/02-aprender.md). Cada regla sale así, en `minha-edicao/cerebro.json`:

```json
{"id": "enquadramento",
 "regra": "O rosto fica no centro do quadro em pé: nesta câmera ele está um pouco à direita.",
 "porque": "No piloto o lado direito do rosto saiu cortado, porque o centro da imagem não é o centro do rosto.",
 "origem": "correção do piloto 1 (28/12/2026)",
 "valores": {"formato": "9:16", "foco_x": 0.55}}
```

Los valores que el programa entiende están en `PARAMETROS`, al principio de [`kit/cerebro.py`](kit/cerebro.py), con el mínimo y el máximo de cada uno.

```bash
python3 -m kit conferir minha-edicao
```

**Verificación:** `cérebro ok: 6 regras, todas com porquê`

**Para construir:** pídele a Claude Code:

```text
Escribe cerebro.py. Una tabla indica cada parámetro, el tipo y los límites. conferir() rechaza: regla sin porqué (menos de 5 palabras),
valor fuera del límite, valor desconocido, dos reglas que mandan sobre el mismo valor y valor que ninguna regla define. Más de un profesor
es una advertencia. juntar() suma el cerebro y el estilo, y el estilo solo cambia un valor con porqué. assinatura() es un resumen corto de los valores: si cambia una
regla, cambia la firma.
```

### Paso 4: un estilo por tipo

**Objetivo:** heredar el cerebro y cambiar solo lo necesario. **Quién lo hace:** 🤖, contigo

Pedido: [`prompts/03-estilos.md`](prompts/03-estilos.md). El estilo de momento fuerte, completo:

```json
{"nome": "momento-forte", "para": "Trecho de emoção ou história, em que o silêncio faz parte", "muda": {
  "pausa_corta_s": {"valor": 1.8, "porque": "Num trecho de emoção o silêncio diz alguma coisa e não pode sumir."},
  "pausa_deixa_s": {"valor": 1.0, "porque": "Um segundo inteiro deixa a frase forte assentar antes da próxima."},
  "zoom_corte": {"valor": 1.0, "porque": "Aproximar a câmera a cada corte distrai de quem está contando."}
}}
```

**Verificación:** `python3 -m kit conferir minha-edicao` → `estilo momento-forte: ok (9:16, -14 LUFS, legenda sim)`

### Paso 5: las palabras con tiempo

**Objetivo:** que el subtítulo sepa cuándo se dice cada palabra. **Quién lo hace:** ⚙️

Un archivo por video, con el mismo nombre: `bruto/v001.mp4` → `palavras/v001.json`, y `bruto/aula/x.mp4` → `palavras/aula/x.json`. Sirve el JSON de Whisper con tiempo por palabra, o una lista
`[{"word": "Oi", "start": 0.1, "end": 0.3}]`. Con Whisper instalado, el comando es:

```bash
whisper minha-edicao/bruto/*.mp4 --language pt --word_timestamps True --output_format json --output_dir minha-edicao/palavras
```

`--language pt` corresponde a nuestras grabaciones en portugués. Para audio en español, usa `--language es`.

En nuestra prueba las transcripciones ya estaban listas, así que **no** medimos este comando. Sin transcripción, cambia `legenda` a `false`.

### Paso 6: editar un video

**Objetivo:** pausa, encuadre, subtítulos y volumen, en este orden, en un archivo nuevo. **Quién lo hace:** ⚙️

El corazón es `plano()`, en [`kit/editar.py`](kit/editar.py): el silencio largo se convierte en un respiro, mitad de cada lado, y el corte cae siempre en
el límite de un cuadro, hacia fuera, sin comerse el habla.

**Para construir:** pídele a Claude Code:

```text
Escribe editar.py. Encuentra el silencio por el sonido (silencedetect), no por la transcripción. Arma la lista de fragmentos que se quedan y corta imagen y sonido con la
misma lista. Recorta en el formato pedido con el rostro en foco_x, alterna un acercamiento ligero en cada corte, escribe los subtítulos en ASS con pocas
palabras y corte en el punto, e iguala el volumen con loudnorm en dos pasadas. Al final, mide el archivo terminado y rechaza lo que se salga de la regla: formato,
volumen, pico, pausa sobrante, sonido e imagen con final distinto. Lo rechazado no va a la carpeta final.
Prueba con: sonido que empieza con retraso, celular grabado en vertical, archivo cortado por la mitad, nombre con espacio y comillas, video sin sonido.
```

### Paso 7: el piloto

**Objetivo:** ver con tus propios ojos lo que el número no muestra. **Quién lo hace:** ⚙️ edita, 🧠 mira

Un piloto para cada estilo, aunque tenga menos de 3 videos. El ejemplo es con el `vertical`.

```bash
python3 -m kit lote minha-edicao --estilo vertical --piloto
```

**Verificación:** `3 prontos, 0 já estavam, 0 com erro`, y tres archivos en `piloto/vertical/`.

Míralos con sonido y sin sonido. Cada comentario se convierte en una regla en el cerebro ([`prompts/04-piloto.md`](prompts/04-piloto.md)). Ejecútalo de nuevo hasta que te guste, y entonces:

```bash
python3 -m kit aprovar minha-edicao --estilo vertical
```

**Verificación:** `piloto aprovado para 'vertical' (9:16). Agora o lote pode rodar.`

### Paso 8: la carpeta entera

**Objetivo:** aplicarlo a todos, sin vigilar. **Quién lo hace:** ⚙️

```bash
python3 -m kit lote minha-edicao --estilo vertical --paralelo 4
```

**Verificación:** una línea por video y el total al final. Ejecuta el mismo comando otra vez: responde `0 prontos, 5 já estavam` (en la prueba con 5).

**Para construir:** pídele a Claude Code:

```text
Escribe fila.py. El lote solo se ejecuta con el piloto aprobado, y la aprobación vale para esas reglas y esos archivos: si cambia uno, el piloto vuelve. Guarda un
registro por video, grabado de una sola vez, para retomar después de una caída. Un video con error no detiene a los demás. Detente con menos de 60 GB libres, sin
borrar nada. Cada 4 h, descansa 30 min. Los videos en bruto/<estilo>/ solo entran en el lote de ese estilo. Dos lotes en la misma carpeta al mismo tiempo: recházalo. Al rehacer, la versión antigua va a anteriores/.
```

### Paso 9: la verificación

**Objetivo:** la misma vara para todos. **Quién lo hace:** ⚙️, y tú miras una muestra

```bash
python3 -m kit consistencia minha-edicao --estilo vertical
```

**Verificación:** esta es la salida real de la prueba con 5 videos:

```
== APROVADO == 5 de 5 vídeos prontos no estilo vertical
  volume: de -20.1 a -17.7 LUFS antes; de -14.5 a -14.0 LUFS depois
  maior pausa: de 0.44 a 0.65 s antes; de 0.43 a 0.59 s depois
  tempo: 3.5 min entraram, 3.5 min saíram
  isto mede volume, pausa e formato; rosto e legenda, só olhando
```

La pausa casi no cambió porque el modelo solo corta a partir de 0,6 s. Con nuestra regla, de 0,45 s, el resultado de los 150 videos está en
[`exemplo/prova`](exemplo/prova).

Para ver por qué el corte sigue el sonido:

```bash
python3 -m kit pausas minha-edicao/bruto/v001.mp4 minha-edicao/palavras/v001.json
```

**Verificación:** en este video, `21 pausas no som, 4 aparecem no texto`.

## 5. Programación y monitoreo

No se ejecuta automáticamente: lo ejecutas cuando la carpeta se llena. El avance aparece en la pantalla, y el registro de cada video queda en
`minha-edicao/estado/<estilo>.json`, con la situación, el tiempo y el error. Para detenerlo, `Ctrl+C`. Para continuar, el mismo comando.

## 6. Cuando algo salga mal

| Lo que aparece | Qué es | Qué hacer |
|---|---|---|
| `falta aprovar o piloto` | una regla, un bruto o una transcripción del piloto cambió después de la aprobación | ejecuta el piloto, míralo y apruébalo |
| `falta o porquê` | regla con menos de 5 palabras de motivo | escribe por qué lo quieres así |
| `conflito em …` | dos reglas mandan sobre el mismo valor | quédate con una |
| `não passou na conferência: pico …` | sonido a punto de saturar | el kit ya lo intenta de nuevo con limitador; si insiste, revisa la grabación |
| `PAREI: … GB livres` | el disco llegó al mínimo | libera espacio y ejecuta el mismo comando |
| números correctos y video malo | la vara no ve el rostro ni los subtítulos | vuelve al piloto y escribe la regla que faltó |

Las fallas que encontramos al construirlo están en [`FALHAS.md`](FALHAS.md).

## 7. Próximos pasos

- **Otra cámara u otra sala:** crea un estilo para ella, con `foco_x` y `legenda_altura` propios, y haz otro piloto.
- **Video largo:** elige los fragmentos antes, con [claude-edita-seu-video](https://github.com/inematds/claude-edita-seu-video).
- **Animación, música e imágenes de apoyo:** después del lote, en los videos que lo merezcan, con [editor-de-reels](https://github.com/inematds/editor-de-reels).
- **Otro trabajo repetitivo:** el método sirve sin el programa. Regla con su porqué, piloto de 3 con tu ojo, y solo entonces el lote.

Ejecutado desde cero el 29/12/2026, en una copia limpia del repositorio, con 5 videos: pasos 1, 2, 5 (con transcripción lista), 7, 8 y 9, más las verificaciones
de los pasos 3 y 4 con el cerebro inicial. Los pedidos “Para construir” describen el kit terminado; no rehicimos el código a partir de ellos.
