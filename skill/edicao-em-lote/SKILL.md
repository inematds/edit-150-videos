---
name: edicao-em-lote
description: Edita muitos vídeos de fala no mesmo padrão. Use quando a pessoa pedir para editar vários vídeos, uma pasta de vídeos, um lote de reels ou cortes, ou quando reclamar que a IA repete o mesmo erro de edição a cada vídeo.
---

# Edição em lote

A pessoa ensina o jeito dela uma vez. Você guarda em `cerebro.json` e aplica igual em todos.

## Regras

1. **Aprender antes de editar.** Siga `prompts/` na ordem: ferramentas, aprender, estilos, piloto, lote.
2. **Toda regra tem porquê e origem.** Sem o porquê você não sabe o que fazer no caso que a regra não previu.
3. **Um professor por estilo.** Aulas que discordam: mostre as duas e deixe a pessoa escolher.
4. **Correção vira regra.** Mude `cerebro.json`, nunca só o vídeo. Um comentário vale para todos os próximos.
5. **O número não vê tudo.** A régua aprova volume, pausa e formato. Boca tapada e rosto cortado só o olho pega: por isso o piloto.
6. **Só a pessoa aprova o piloto.** Nunca rode `aprovar` sem ela escrever que aprovou, em qualquer idioma. Fale no idioma da pessoa e traduza as mensagens do programa.
7. **Um grupo por estilo.** Vídeos de tipos diferentes ficam em `bruto/<estilo>/`, com piloto, aceite e lote próprios. Transcrição no mesmo lugar: `palavras/<estilo>/`.
8. **O som manda no corte.** A transcrição esconde a maior parte das pausas (`python3 -m kit pausas`).
9. **Bruto é intocável.** Não apague, não renomeie, não grave por cima. Mudar de subpasta, só com o sim da pessoa. Faltou disco: pare e pergunte.
10. **Nada pago, instalado ou publicado sem o sim da pessoa.**

## Comandos

| Comando | Para quê |
|---|---|
| `python3 -m kit novo <pasta>` | cria a pasta de trabalho |
| `python3 -m kit conferir <pasta>` | regra sem porquê, valor impossível ou duas regras brigando |
| `python3 -m kit lote <pasta> --estilo <e> --piloto` | edita só os 3 primeiros |
| `python3 -m kit aprovar <pasta> --estilo <e>` | libera o lote (só com o sim da pessoa) |
| `python3 -m kit lote <pasta> --estilo <e>` | edita todos; rodar de novo continua de onde parou |
| `python3 -m kit consistencia <pasta> --estilo <e>` | antes e depois de todos |
| `python3 -m kit pausas <video> <palavras.json>` | pausas que o texto esconde |

## O que o kit não faz sozinho

Escolher trechos de um vídeo longo, trocar de câmera, pôr animação, imagem de apoio ou música. Para isso, edite um a um com
https://github.com/inematds/editor-de-reels ou https://github.com/inematds/claude-edita-seu-video.
