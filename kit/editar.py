"""Edita UM vídeo pelas regras do cérebro: pausas, enquadramento, legenda e volume.

O bruto nunca é alterado. Quem decide onde cortar é o som, não a transcrição: o texto não mostra
direito onde você respirou.
"""
import hashlib
import json
import math
import re
from pathlib import Path

from . import comum
from .cerebro import QUADRO

FPS = 30                     # o vídeo sai a 30 quadros por segundo


def plano(sil, total, v):
    """Trechos que ficam. Pausa longa vira um respiro de `pausa_deixa_s`, metade de cada lado."""
    meio = v["pausa_deixa_s"] / 2
    trechos, t = [], 0.0
    for a, b in sil:
        if b - a < v["pausa_corta_s"]:
            continue
        fim, volta = a + meio, b - meio
        if a <= 0.05:                      # silêncio antes da primeira fala
            t = max(0.0, volta)
            continue
        if fim > t:                        # som curto entre duas pausas também fica
            trechos.append((t, min(fim, total)))
        t = total if b >= total - 0.05 else volta
    if total > t:
        trechos.append((t, total))
    # corte no limite do quadro, sempre para fora: imagem e som do mesmo tamanho, sem comer fala
    certo = []
    for a, b in trechos:
        a, b = math.floor(a * FPS + 1e-6), math.ceil(b * FPS - 1e-6)
        if certo and a <= certo[-1][1]:
            certo[-1][1] = max(b, certo[-1][1])
        else:
            certo.append([a, b])
    return [(round(a / FPS, 6), round(b / FPS, 6)) for a, b in certo]


def novo_tempo(t, trechos):
    """Onde um instante do bruto foi parar no vídeo cortado."""
    antes = 0.0
    for a, b in trechos:
        if t < a:
            return antes
        if t <= b:
            return antes + t - a
        antes += b - a
    return antes


def _recorte(larg, alt, v, zoom):
    w, h = QUADRO[v["formato"]]
    cw = min(larg, alt * w / h)
    ch = cw * h / w
    cw, ch = int(cw / zoom) // 2 * 2, int(ch / zoom) // 2 * 2
    x = int(min(max(0, v["foco_x"] * larg - cw / 2), larg - cw))
    y = int((alt - ch) * 0.4)
    return f"crop={cw}:{ch}:{x}:{y},scale={w}:{h}:flags=bicubic,setsar=1"


def _ass_tempo(t):
    c = max(0, round(t * 100))
    return f"{c // 360000}:{c // 6000 % 60:02d}:{c // 100 % 60:02d}.{c % 100:02d}"


def legenda(palavras, trechos, v, saida):
    """Legenda em blocos curtos, já no tempo do vídeo cortado."""
    w, h = QUADRO[v["formato"]]
    blocos, atual = [], []
    for p in palavras:
        if atual and (len(atual) >= v["legenda_palavras"] or p["start"] - atual[-1]["end"] > 0.5
                      or atual[-1]["word"][-1] in ".?!:;"):       # frase nova, bloco novo
            blocos.append(atual)
            atual = []
        atual.append(p)
    if atual:
        blocos.append(atual)
    letra = round(min(w, h) * 0.068)
    cab = ("[Script Info]\nScriptType: v4.00+\nWrapStyle: 0\nScaledBorderAndShadow: yes\n"
           f"PlayResX: {w}\nPlayResY: {h}\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, "
           "OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
           f"Style: L,DejaVu Sans,{letra},&H00FFFFFF,&H00100C0C,&H00100C0C,-1,1,{max(3, letra // 11)},0,5,60,60,0\n\n"
           "[Events]\nFormat: Layer, Start, End, Style, Text\n")
    linhas, tempos, fim = [], [], sum(b - a for a, b in trechos)
    for b in blocos:
        tempos.append([novo_tempo(b[0]["start"], trechos), novo_tempo(b[-1]["end"], trechos),
                       " ".join(x["word"] for x in b)])
    for i, (a, b, txt) in enumerate(tempos):
        prox = tempos[i + 1][0] if i + 1 < len(tempos) else b + 0.3
        a = max(0.0, min(a, fim - 0.25))   # a última palavra aparece mesmo se o texto a põe depois do fim
        b = min(max(b, a + 0.25), max(prox, a + 0.05), fim)
        txt = re.sub(r"[{}\\]", "", txt).replace("\n", " ")
        linhas.append(f"Dialogue: 0,{_ass_tempo(a)},{_ass_tempo(b)},L,"
                      f"{{\\pos({w // 2},{round(h * v['legenda_altura'])})}}{txt}")
    Path(saida).write_text(cab + "\n".join(linhas) + "\n", encoding="utf-8")
    return len(linhas)


def no_corte(palavras, trechos):
    """Palavras que o texto põe inteiras num trecho tirado. O som ali é silêncio: ou o tempo do texto
    está errado (comum), ou alguém falou muito baixo. A pessoa confere."""
    return [p["word"] for p in palavras
            if not any(p["start"] < b and p["end"] > a for a, b in trechos)]


def _grafo_som(trechos, total):
    n = len(trechos)
    p = [f"[0:a]{comum.linha_do_som(total)},asplit={n}" + "".join(f"[s{k}]" for k in range(n))]
    p += [f"[s{k}]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.015,"
         f"afade=t=out:st={max(0, b - a - 0.015):.3f}:d=0.015[a{k}]" for k, (a, b) in enumerate(trechos)]
    return p, "".join(f"[a{k}]" for k in range(len(trechos))) + f"concat=n={len(trechos)}:v=0:a=1"


def por_no_lugar(novo, destino, base):
    """Troca o arquivo sem apagar o de antes, que vai para anteriores/."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        velha = Path(base) / "anteriores" / f"{destino.stem}-{comum.digital(destino)[:10]}.mp4"
        velha.parent.mkdir(parents=True, exist_ok=True)
        destino.replace(velha)
    novo.replace(destino)


def editar(bruto, saida, v, palavras=None, trabalho=None, codificador="libx264", threads=0, base=None):
    """Edita e devolve as medidas de antes e de depois."""
    bruto, saida = Path(bruto).absolute(), Path(saida).absolute()
    f = comum.ficha(bruto)
    if not f["audio"]:
        raise comum.Falha("não tem som: sem fala não há onde medir as pausas")
    sil = comum.silencios(bruto, v["silencio_db"], 0.2, f["duracao"])
    if f["fim_imagem"] and f["fim_imagem"] < f["duracao"]:       # o som passa do fim da imagem
        t = f["fim_imagem"]
        if any(a <= t + 0.1 and b >= f["duracao"] - 0.05 for a, b in sil):
            sil = [(a, min(b, t)) for a, b in sil if a < t]      # é só silêncio: acaba junto
            f["duracao"] = t
        elif f["duracao"] - t > 0.1:
            raise comum.Falha(f"a imagem acaba {f['duracao'] - t:.1f} s antes da fala")
    lufs0, pico0 = comum.volume(bruto)
    if lufs0 < -60:
        raise comum.Falha("o som está mudo")
    trechos = plano(sil, f["duracao"], v)
    if not trechos:
        raise comum.Falha("não sobrou fala depois do corte")
    dur = sum(b - a for a, b in trechos)
    if dur > v["duracao_max_s"]:
        raise comum.Falha(f"ficou com {dur:.0f} s e a regra permite {v['duracao_max_s']:.0f} s")

    som, junta = _grafo_som(trechos, f["duracao"])
    alvo = f"I={v['volume_lufs']}:TP={v['pico_dbtp'] - 0.5}:LRA=11"
    med = comum.rodar(["ffmpeg", "-hide_banner", "-nostats", "-i", bruto, "-filter_complex",
                       ";".join(som + [junta + f",loudnorm={alvo}:print_format=json[o]"]),
                       "-map", "[o]", "-f", "null", "-"])
    m = json.loads(med[med.rfind("{"):med.rfind("}") + 1])
    segundo = (f",loudnorm={alvo}:linear=true:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
               f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']},"
               "aresample=48000[ao]")

    n = len(trechos)
    grafo = [f"[0:v]scale=iw*sar:ih,setsar=1,fps={FPS}:start_time=0,tpad=stop_mode=clone:stop_duration=0.1,split={n}"
             + "".join(f"[q{k}]" for k in range(n))]
    imgs = ""
    for k, (a, b) in enumerate(trechos):
        z = v["zoom_corte"] if k % 2 else 1.0
        grafo.append(f"[q{k}]trim={a}:{b},setpts=PTS-STARTPTS,{_recorte(f['largura'], f['altura'], v, z)}[v{k}]")
        imgs += f"[v{k}]"
    fim = f"{imgs}concat=n={len(trechos)}:v=1:a=0"
    trabalho = Path(trabalho or saida.parent).absolute()
    trabalho.mkdir(parents=True, exist_ok=True)
    saida.parent.mkdir(parents=True, exist_ok=True)
    blocos, perdidas = 0, []
    if v["legenda"]:
        if not palavras:
            raise comum.Falha("a regra pede legenda e falta o arquivo de palavras (pasta palavras/)")
        ps = comum.ler_palavras(palavras)
        if not ps:
            raise comum.Falha(f"o arquivo {Path(palavras).name} não tem nenhuma palavra")
        perdidas = no_corte(ps, trechos)
        # nome neutro: aspas, vírgula e colchete no nome do vídeo quebrariam o comando
        ass = trabalho / f"legenda-{hashlib.sha256(saida.name.encode()).hexdigest()[:12]}.ass"
        blocos = legenda(ps, trechos, v, ass)
        fim += f",ass={ass.name}"
    grafo += [fim + ",format=yuv420p[vo]"] + som
    tmp = trabalho / f"{saida.stem}.parcial.mp4"
    cod = {"libx264": ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"],
           "h264_nvenc": ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "23"],
           "h264_videotoolbox": ["-c:v", "h264_videotoolbox", "-b:v", "8M"]}[codificador]
    # a compressão do som às vezes levanta o pico; só nesse caso, segunda tentativa com limitador
    teto = 10 ** ((v["pico_dbtp"] - 1.5) / 20)
    for limita in ("", f"alimiter=limit={teto:.4f}:level=false:attack=2:release=50,"):
        ultimo = junta + segundo.replace("aresample=48000", limita + "aresample=48000")
        comum.rodar(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", bruto, "-filter_complex",
                     ";".join(grafo + [ultimo]), "-map", "[vo]", "-map", "[ao]", *cod, "-threads", threads, "-c:a", "aac",
                     "-b:a", "160k", "-movflags", "+faststart", tmp], pasta=trabalho)
        comum.inteiro(tmp)
        depois = medir(tmp, v)
        erros = reprova(depois, v, dur)
        if depois["pico"] <= v["pico_dbtp"]:
            break
    if erros:
        raise comum.Falha("não passou na conferência: " + "; ".join(erros))
    dig = comum.digital(tmp)
    por_no_lugar(tmp, saida, base or saida.parent)
    longas = [b - a for a, b in sil if b - a >= v["pausa_corta_s"]]
    return {"antes": {"duracao": round(f["duracao"], 2), "lufs": lufs0, "pico": pico0,
                      "maior_pausa": round(max([b - a for a, b in sil] or [0]), 2),
                      "pausas_longas": len(longas)},
            "depois": depois, "trechos": len(trechos), "blocos_de_legenda": blocos,
            "palavras_no_corte": perdidas, "arquivo": dig}


def medir(arquivo, v):
    f = comum.ficha(arquivo)
    sil = comum.silencios(arquivo, v["silencio_db"], 0.2, f["duracao"])
    i, p = comum.volume(arquivo)
    dif = abs((f["fim_imagem"] or 0) - (f["fim_som"] or 0))
    return {"diferenca_som_imagem": round(dif, 3), "duracao": round(f["duracao"], 2), "largura": f["largura"], "altura": f["altura"], "lufs": i,
            "pico": p, "maior_pausa": round(max([b - a for a, b in sil] or [0]), 2)}


def reprova(m, v, dur=None):
    """A mesma régua para todos. Lista vazia = passou."""
    e = []
    if (m["largura"], m["altura"]) != QUADRO[v["formato"]]:
        e.append(f"formato {m['largura']}×{m['altura']}")
    if abs(m["lufs"] - v["volume_lufs"]) > v["volume_folga"]:
        e.append(f"volume {m['lufs']} LUFS (alvo {v['volume_lufs']} ±{v['volume_folga']})")
    if m["pico"] > v["pico_dbtp"]:
        e.append(f"pico {m['pico']} dBTP (máximo {v['pico_dbtp']})")
    if m["maior_pausa"] > v["pausa_corta_s"] + 0.1:
        e.append(f"sobrou pausa de {m['maior_pausa']} s")
    if m["diferenca_som_imagem"] > 0.1:
        e.append(f"som e imagem acabam com {m['diferenca_som_imagem']} s de diferença")
    if dur is not None and abs(m["duracao"] - dur) > 0.35:
        e.append(f"durou {m['duracao']} s e o plano era {dur:.2f} s")
    return e
