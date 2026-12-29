# Edición por lotes: enseña tu estilo una vez, la IA edita toda la carpeta

[![Edición por lotes: enseña una vez y la IA edita toda la carpeta](guia/assets/banner-es.jpg)](https://inematds.github.io/edit-150-videos/guia/es/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

📖 **Guía de uso:** https://inematds.github.io/edit-150-videos/guia/es/ · 🛠️ **Construir desde cero:** [playbook](PLAYBOOK.es.md)

## Qué es

Corriges el subtítulo en un video, y en el siguiente la IA se equivoca otra vez. Este kit gratuito guarda tu forma de editar en un archivo de reglas,
el cerebro, y aplica las mismas reglas a todos los videos de una carpeta. Acorta las pausas, centra el rostro en el cuadro, pone
subtítulos e iguala el volumen. Sirve para quien graba muchos videos hablando a la cámara. Necesitas una computadora, Claude Code
(la IA que trabaja dentro de ella) y FFmpeg, que es gratis. No necesitas programar.

## Pide a tu IA que lo haga contigo

```
Lee el repositorio https://github.com/inematds/edit-150-videos (README.md y skill/edicao-em-lote/SKILL.md).
Explícame en lenguaje sencillo qué hace y qué no hace. No instales ni cambies nada antes de mi sí.
Con mi sí: descarga el kit, ejecuta las pruebas y sigue los pedidos de la carpeta prompts/, uno a la vez, deteniéndote al final de cada uno.
No borres ningún video mío, no uses servicios pagos y no publiques nada sin preguntarme.
```

## Cómo funciona

1. **Enseñar.** Entregas clases de un solo editor, tus mejores y peores videos y tus reglas. La IA escribe el cerebro: qué
   hacer, por qué y de dónde salió.
2. **Un estilo para cada tipo.** Habla directa, clase y momento de emoción heredan el cerebro y cambian solo lo necesario.
3. **Piloto de 3.** Tú los miras. Cada comentario tuyo se vuelve una regla.
4. **Toda la carpeta.** Solo se ejecuta después de tu aprobación. Si se interrumpe, continúa desde donde se detuvo.
5. **Revisión.** Volumen, pausa y formato de todos, antes y después. Lo que no pasa no se entrega.

## Lo que medimos (28/12/2026)

Ejecutamos el kit en 150 grabaciones nuestras, del avatar de Nei, de hasta 1 minuto cada una.

| | Entró | Salió |
|---|---|---|
| Videos | 150 | 150 (149 en la primera pasada; 1 fue bloqueado por el pico de volumen y salió en la segunda) |
| Volumen | de −22,0 a −17,0 LUFS | de −14,6 a −13,9 LUFS |
| Pausa más larga | de 0,42 a 1,24 s | de 0,31 a 0,45 s |
| Tiempo de video | 99,9 min | 97,4 min |
| Trabajo de la computadora | | 15,3 min, en 20 núcleos, con otros programas en ejecución |

El tiempo **no incluye** la transcripción (ya estaba lista) ni los minutos en que miramos el piloto. Son grabaciones parecidas entre sí, con la
misma cámara: con cámaras distintas, haz un estilo para cada una.

- **El número no lo ve todo.** En el [primer piloto](exemplo/prova/piloto-1-errado.jpg) la revisión lo aprobó, pero el subtítulo tapaba la boca y
  el rostro salía cortado. Solo el ojo lo detectó. Dos reglas después, [quedó así](exemplo/prova/piloto-aprovado.jpg), y vale para todos.
- **Sin reglas, la IA repite el error.** Le pedimos el mismo reel a Claude 6 veces, sin reglas. Las respuestas fueron casi iguales, y en las 6 el subtítulo
  quedó a la altura que tapó la boca en el piloto (0,70 a 0,72). Con el cerebro, las 6 siguieron nuestra altura (0,83).
- **El texto esconde las pausas.** En 30 grabaciones, el sonido tenía 420 pausas de 0,3 s o más, y solo 26 aparecían en la transcripción de Whisper. Por eso el
  kit corta según el sonido.

## Cuánto cuesta

El kit es gratis y no llama a ningún servicio de pago. Tú pagas el plan de Claude; consulta el precio en el sitio oficial. La IA gasta el límite del plan para aprender
tu estilo y leer tus comentarios. Editar la carpeta es trabajo de tu computadora y no gasta IA.

## Qué incluye el kit

Este kit sirve para editar muchos videos hablados con el mismo estándar, sin repetir correcciones. Para eso, recibes:

- **[Cerebro](modelos/cerebro.json)**: plantilla con 6 reglas, cada una con su porqué. No se aceptan reglas sin porqué ni dos reglas que se contradigan.
- **[Tres estilos](modelos/estilos/)**: vertical, clase y momento fuerte, en el que el silencio se queda.
- **[Editor](kit/editar.py)**: pausas, encuadre, subtítulos y volumen de un video.
- **[Lote](kit/fila.py)**: piloto, aprobación, reanudación, límite mínimo de disco y descanso de la computadora.
- **[Medidor](kit/medir.py)**: consistencia de la carpeta y pausas que el texto oculta.
- **[5 pedidos listos](prompts/)** y la **[skill](skill/edicao-em-lote/SKILL.md)** para tu IA.
- **[Playbook](PLAYBOOK.es.md)**: cómo construirlo desde cero, de la carpeta vacía al lote en marcha.
- **[Ejemplo medido](exemplo/)**, con la [hoja de cálculo de los 150 videos](exemplo/prova/medidas-por-video.csv), y **[31 pruebas](tests/test_kit.py)**.

## Qué no hace

No elige fragmentos de un video largo, no cambia de cámara, no añade animaciones, imágenes de apoyo ni música, y no promete visualizaciones.
Para editar un video a la vez con esas funciones: [editor-de-reels](https://github.com/inematds/editor-de-reels) y
[claude-edita-seu-video](https://github.com/inematds/claude-edita-seu-video).

---

## Instalación técnica

Necesita Python 3.10 o más reciente y FFmpeg con `libass`. Probado en Linux; en Mac y Windows, **todavía no lo hemos probado**. Sin dependencias de pip.

```bash
git clone https://github.com/inematds/edit-150-videos && cd edit-150-videos
python3 -m unittest -v
```

¿Todos los videos son del mismo tipo? Déjalos sueltos en `bruto/`. ¿Hay reels y clases? Pon cada grupo en `bruto/<estilo>/` (por ejemplo,
`bruto/aula/`): cada estilo edita solo los suyos y tiene su propio piloto.

Prepara la transcripción **antes** del piloto. Los subtítulos necesitan el tiempo de cada palabra en `palavras/<nombre del video>.json` (o `palavras/<estilo>/<nombre>.json`), en el formato `[{"word", "start", "end"}]` o en el JSON de Whisper con
tiempo por palabra. Sin eso, desactiva la regla `legenda`.

No se borra nada tuyo: el material en bruto solo se lee, la versión rehecha envía la anterior a `anteriores/`, y con menos de 60 GB libres el lote se detiene y avisa
(`--piso-gb`). Cada 4 h descansa 30 min (`--trabalha-h`, `--descansa-min`).

## El proceso, de principio a fin

1. 🧠 Crear la carpeta: `python3 -m kit novo minha-edicao`
2. 🧠 Poner los videos en `bruto/` o `bruto/<estilo>/` y las transcripciones en `palavras/`, en el mismo lugar
3. 🧠 Enseñar al cerebro con `prompts/02-aprender.md` y verificar: `python3 -m kit conferir minha-edicao`
4. ⚙️ Piloto, uno por estilo: `python3 -m kit lote minha-edicao --estilo vertical --piloto`
5. 🧠 Ver el resultado en `piloto/vertical/`, convertir los comentarios en reglas y aprobar: `python3 -m kit aprovar minha-edicao --estilo vertical`
6. ⚙️ Lote: `python3 -m kit lote minha-edicao --estilo vertical --paralelo 4`
7. ⚙️ Verificar (usa las medidas guardadas de cada video y rechaza los archivos que hayan cambiado después): `python3 -m kit consistencia minha-edicao --estilo vertical`

Hecho para la comunidad · [INEMA.CLUB](https://inema.club) · Licencia MIT
