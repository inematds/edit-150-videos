"""Funções comuns: ffmpeg, medidas e leitura de arquivos.

As medidas de silêncio e a leitura de palavras vêm do kit irmão, também gratuito (MIT):
https://github.com/inematds/editor-de-reels
"""
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

VIDEOS = (".mp4", ".mov", ".mkv", ".m4v", ".webm")


class Falha(Exception):
    """Erro de um vídeo. O lote anota e segue para o próximo."""


def precisa_ffmpeg():
    for b in ("ffmpeg", "ffprobe"):
        if not shutil.which(b):
            raise SystemExit(f"falta o {b}. Instale o FFmpeg (https://ffmpeg.org) e rode de novo.")


def rodar(cmd, limite_s=1800, pasta=None):
    """Roda um comando e devolve o que ele escreveu (o ffmpeg escreve as medidas no stderr)."""
    try:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, timeout=limite_s,
                           stdin=subprocess.DEVNULL, cwd=pasta)
    except subprocess.TimeoutExpired:
        raise Falha(f"passou de {limite_s} s: {cmd[0]}")
    if r.returncode:
        raise Falha(f"{cmd[0]} falhou ({r.returncode}): {r.stderr.strip()[-600:]}")
    return r.stderr + r.stdout


def ficha(arquivo):
    """Duração, tamanho do quadro já girado (celular em pé) e onde acaba cada faixa."""
    d = json.loads(re.search(r"\{.*\}", rodar(["ffprobe", "-v", "error", "-show_entries",
                   "format=duration:stream=codec_type,width,height,sample_aspect_ratio,start_time,duration:"
                   "stream_tags=rotate:stream_side_data=rotation", "-of", "json", arquivo]), re.S).group(0))
    v = [s for s in d["streams"] if s["codec_type"] == "video"]
    if not v:
        raise Falha("não tem imagem")
    v, a = v[0], [s for s in d["streams"] if s["codec_type"] == "audio"]
    larg, alt = v["width"], v["height"]
    n, _, m = str(v.get("sample_aspect_ratio", "1:1")).partition(":")
    if n.isdigit() and m.isdigit() and int(n) and int(m) and n != m:
        larg = int(larg * int(n) / int(m))
    giro = next((x["rotation"] for x in v.get("side_data_list", []) if "rotation" in x),
                v.get("tags", {}).get("rotate", 0))
    if round(abs(float(giro))) % 180 == 90:
        larg, alt = alt, larg

    def fim(s):
        try:
            return float(s.get("start_time") or 0) + float(s["duration"])
        except (KeyError, ValueError):
            return None
    return {"duracao": float(d["format"]["duration"]), "largura": larg, "altura": alt, "audio": bool(a),
            "fim_imagem": fim(v), "fim_som": fim(a[0]) if a else None}


def linha_do_som(total):
    """Som na mesma linha do tempo da imagem: atraso no começo ou falta no fim vira silêncio."""
    return f"aresample=48000:async=1:first_pts=0,apad=whole_dur={total:.3f}"


def silencios(arquivo, limiar_db, minimo, total=None):
    """Trechos em silêncio, medidos no som (não no texto da transcrição)."""
    total = total or ficha(arquivo)["duracao"]
    out = rodar(["ffmpeg", "-hide_banner", "-nostats", "-i", arquivo, "-vn", "-af", linha_do_som(total) +
                 f",silencedetect=noise={limiar_db}dB:d={minimo}", "-f", "null", "-"])
    ini, res = None, []
    for m in re.finditer(r"silence_(start|end): (-?[\d.]+)", out):
        if m.group(1) == "start":
            ini = max(0.0, float(m.group(2)))
        elif ini is not None:
            res.append((ini, float(m.group(2))))
            ini = None
    if ini is not None:
        res.append((ini, total))
    return res


def volume(arquivo):
    """Volume médio (LUFS) e pico real (dBTP) de um arquivo pronto."""
    out = rodar(["ffmpeg", "-hide_banner", "-nostats", "-i", arquivo, "-vn", "-af",
                 "ebur128=peak=true:framelog=quiet", "-f", "null", "-"])
    fim = out[out.rfind("Summary:"):]
    i, p = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", fim), re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", fim)
    if not i or not p:
        raise Falha("não consegui medir o volume")
    return float(i.group(1)), float(p.group(1))


def ler_palavras(caminho):
    """Aceita [{word,start,end}], {"words": [...]} ou {"segments": [{"words": [...]}]}."""
    d = json.loads(Path(caminho).read_text(encoding="utf-8"))
    if isinstance(d, dict) and "words" in d:
        d = d["words"]
    elif isinstance(d, dict) and "segments" in d:
        d = [w for s in d["segments"] for w in s.get("words", [])]
    out = []
    for w in d:
        t = (w.get("word") or w.get("text") or "").strip()
        if t:
            out.append({"word": t, "start": float(w["start"]), "end": float(w["end"])})
    return out


def digital(caminho):
    """Impressão digital do arquivo inteiro."""
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        while bloco := f.read(1 << 22):
            h.update(bloco)
    return h.hexdigest()


def inteiro(arquivo):
    """Abre o vídeo do começo ao fim. Arquivo truncado ou torto dá erro aqui."""
    rodar(["ffmpeg", "-v", "error", "-xerror", "-i", arquivo, "-f", "null", "-"])


def gravar_relatorio(caminho, dados):
    """Relatório nunca cai em cima de outro arquivo."""
    p = Path(caminho)
    try:
        if p.suffix.lower() != ".json":
            raise FileExistsError
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "x", encoding="utf-8") as f:      # "x" só cria; nunca abre o que já existe, nem atalho
            f.write(json.dumps(dados, ensure_ascii=False, indent=2) + "\n")
    except FileExistsError:
        raise Falha(f"não gravei o relatório em {p}: use um nome novo terminado em .json")


def gravar_json(caminho, dados):
    """Grava inteiro ou não grava: queda no meio não deixa arquivo pela metade."""
    p = Path(caminho)
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=p.parent, suffix=".tmp", delete=False, encoding="utf-8") as f:
        f.write(json.dumps(dados, ensure_ascii=False, indent=2) + "\n")
    Path(f.name).replace(p)
