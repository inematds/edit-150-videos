# Edição em lote: ensine seu jeito uma vez, a IA edita a pasta inteira

[![Edição em lote: ensine uma vez e a IA edita a pasta inteira](guia/assets/banner.jpg)](https://inematds.github.io/edit-150-videos/guia/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

📖 **Guia de uso:** https://inematds.github.io/edit-150-videos/guia/ · 🛠️ **Construir do zero:** [playbook](PLAYBOOK.md)

## O que é

Você corrige a legenda num vídeo, e no próximo a IA erra de novo. Este kit gratuito guarda o seu jeito de editar num arquivo de regras,
o cérebro, e aplica as mesmas regras em todos os vídeos de uma pasta. Ele encurta pausas, põe o rosto no centro do quadro, coloca
legenda e iguala o volume. Serve para quem grava muitos vídeos falando para a câmera. Você precisa de um computador, do Claude Code
(a IA que trabalha dentro dele) e do FFmpeg, que é grátis. Não precisa programar.

## Peça para a sua IA fazer com você

```
Leia o repositório https://github.com/inematds/edit-150-videos (README.md e skill/edicao-em-lote/SKILL.md).
Me explique em linguagem simples o que ele faz e o que ele não faz. Não instale nem mude nada antes do meu sim.
Com o meu sim: baixe o kit, rode os testes e siga os pedidos da pasta prompts/, um por vez, parando no fim de cada um.
Não apague nenhum vídeo meu, não use serviço pago e não publique nada sem me perguntar.
```

## Como funciona

1. **Ensinar.** Você entrega aulas de um editor só, seus melhores e piores vídeos e as suas regras. A IA escreve o cérebro: o que
   fazer, por que e de onde veio.
2. **Um estilo para cada tipo.** Fala direta, aula e momento de emoção herdam o cérebro e mudam só o necessário.
3. **Piloto de 3.** Você assiste. Cada comentário seu vira regra.
4. **A pasta inteira.** Só roda depois do seu aceite. Se cair, continua de onde parou.
5. **Conferência.** Volume, pausa e formato de todos, antes e depois. O que não passa não é entregue.

## O que medimos (28/12/2026)

Rodamos o kit em 150 gravações nossas, do avatar do Nei, de até 1 minuto cada.

| | Entrou | Saiu |
|---|---|---|
| Vídeos | 150 | 150 (149 na primeira passada; 1 foi barrado pelo pico de volume e saiu na segunda) |
| Volume | de −22,0 a −17,0 LUFS | de −14,6 a −13,9 LUFS |
| Maior pausa | de 0,42 a 1,24 s | de 0,31 a 0,45 s |
| Tempo de vídeo | 99,9 min | 97,4 min |
| Trabalho do computador | | 15,3 min, em 20 núcleos, com outros programas rodando |

O tempo **não inclui** transcrever (já estava pronto) nem os minutos em que assistimos ao piloto. São gravações parecidas entre si, na
mesma câmera: com câmeras diferentes, faça um estilo para cada uma.

- **O número não vê tudo.** No [primeiro piloto](exemplo/prova/piloto-1-errado.jpg) a conferência aprovou, mas a legenda tapava a boca e
  o rosto saía cortado. Só o olho pegou. Duas regras depois, [ficou assim](exemplo/prova/piloto-aprovado.jpg), e vale para todos.
- **Sem regra, a IA repete o erro.** Pedimos o mesmo reel ao Claude 6 vezes, sem regras. As respostas foram quase iguais, e nas 6 a legenda
  ficou na altura que tapou a boca no piloto (0,70 a 0,72). Com o cérebro, as 6 seguiram a nossa altura (0,83).
- **O texto esconde as pausas.** Em 30 gravações, o som tinha 420 pausas de 0,3 s ou mais, e só 26 apareciam na transcrição do Whisper. Por isso o
  kit corta pelo som.

## Quanto custa

O kit é grátis e não chama nenhum serviço pago. Você paga o plano do Claude; confira o preço no site oficial. A IA gasta o limite do plano para aprender o
seu jeito e ler os seus comentários. Editar a pasta é trabalho do seu computador e não gasta IA.

## O que vem no kit

Este kit serve para editar muitos vídeos de fala no mesmo padrão, sem repetir correção. Para isso, você recebe:

- **[Cérebro](modelos/cerebro.json)**: modelo com 6 regras, cada uma com o porquê. Regra sem porquê ou duas regras brigando não passam.
- **[Três estilos](modelos/estilos/)**: vertical, aula e momento forte, em que o silêncio fica.
- **[Editor](kit/editar.py)**: pausas, enquadramento, legenda e volume de um vídeo.
- **[Lote](kit/fila.py)**: piloto, aceite, retomada, piso de disco e descanso do computador.
- **[Medidor](kit/medir.py)**: consistência da pasta e pausas que o texto esconde.
- **[5 pedidos prontos](prompts/)** e a **[skill](skill/edicao-em-lote/SKILL.md)** para a sua IA.
- **[Playbook](PLAYBOOK.md)**: como construir do zero, da pasta vazia ao lote rodando.
- **[Exemplo medido](exemplo/)**, com a [planilha dos 150 vídeos](exemplo/prova/medidas-por-video.csv), e **[31 testes](tests/test_kit.py)**.

## O que ele não faz

Não escolhe trechos de um vídeo longo, não troca de câmera, não põe animação, imagem de apoio nem música, e não promete visualizações.
Para editar um vídeo por vez com esses recursos: [editor-de-reels](https://github.com/inematds/editor-de-reels) e
[claude-edita-seu-video](https://github.com/inematds/claude-edita-seu-video).

---

## Instalação técnica

Precisa de Python 3.10 ou mais novo e FFmpeg com `libass`. Testado em Linux; em Mac e Windows, **ainda não testamos**. Sem dependências do pip.

```bash
git clone https://github.com/inematds/edit-150-videos && cd edit-150-videos
python3 -m unittest -v
```

Todos os vídeos são do mesmo tipo? Deixe-os soltos em `bruto/`. Há reels e aulas? Ponha cada grupo em `bruto/<estilo>/` (por exemplo,
`bruto/aula/`): cada estilo edita só os seus e tem piloto próprio.

Prepare a transcrição **antes** do piloto. A legenda precisa do tempo de cada palavra em `palavras/<nome do vídeo>.json` (ou `palavras/<estilo>/<nome>.json`), no formato `[{"word", "start", "end"}]` ou no JSON do Whisper com
tempo por palavra. Sem isso, desligue a regra `legenda`.

Nada seu é apagado: o bruto só é lido, a versão refeita manda a antiga para `anteriores/`, e com menos de 60 GB livres o lote para e avisa
(`--piso-gb`). A cada 4 h ele descansa 30 min (`--trabalha-h`, `--descansa-min`).

## O processo, do início ao fim

1. 🧠 Criar a pasta: `python3 -m kit novo minha-edicao`
2. 🧠 Pôr os vídeos em `bruto/` ou `bruto/<estilo>/` e as transcrições em `palavras/`, no mesmo lugar
3. 🧠 Ensinar o cérebro com `prompts/02-aprender.md` e conferir: `python3 -m kit conferir minha-edicao`
4. ⚙️ Piloto, um por estilo: `python3 -m kit lote minha-edicao --estilo vertical --piloto`
5. 🧠 Assistir em `piloto/vertical/`, virar comentário em regra e aprovar: `python3 -m kit aprovar minha-edicao --estilo vertical`
6. ⚙️ Lote: `python3 -m kit lote minha-edicao --estilo vertical --paralelo 4`
7. ⚙️ Conferir (usa as medidas guardadas de cada vídeo e recusa arquivo que mudou depois): `python3 -m kit consistencia minha-edicao --estilo vertical`

Feito para a comunidade · [INEMA.CLUB](https://inema.club) · Licença MIT
