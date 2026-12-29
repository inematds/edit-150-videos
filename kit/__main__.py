"""python3 -m kit <comando>. Comece por: python3 -m kit novo minha-edicao"""
import argparse
import json
import shutil
import sys
from pathlib import Path

from . import cerebro, comum, fila, medir

RAIZ = Path(__file__).resolve().parent.parent
PASTAS = ["aprender", "referencias", "meus/deram-certo", "meus/falharam", "bruto", "palavras", "piloto", "pronto"]


def novo(base):
    base = Path(base)
    if (base / "cerebro.json").exists():
        raise SystemExit(f"{base} já existe; não mexi em nada")
    for p in PASTAS:
        (base / p).mkdir(parents=True, exist_ok=True)
    shutil.copy(RAIZ / "modelos" / "cerebro.json", base / "cerebro.json")
    shutil.copytree(RAIZ / "modelos" / "estilos", base / "estilos", dirs_exist_ok=True)
    print(f"pasta pronta: {base}\nponha seus vídeos em {base / 'bruto'} e rode: python3 -m kit conferir {base}")
    return 0


def conferir(base):
    base = Path(base)
    c = json.loads((base / "cerebro.json").read_text(encoding="utf-8"))
    erros, avisos = cerebro.conferir(c)
    for a in avisos:
        print("aviso:", a)
    for x in erros:
        print("ERRO :", x)
    if erros:
        return 1
    for p in sorted((base / "estilos").glob("*.json")):
        v = cerebro.carregar(base, p.stem)
        print(f"estilo {p.stem}: ok ({v['formato']}, {v['volume_lufs']} LUFS, "
              f"legenda {'sim' if v['legenda'] else 'não'})")
    print(f"cérebro ok: {len(c['regras'])} regras, todas com porquê")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m kit", description="Edição em lote com um cérebro só")
    s = ap.add_subparsers(dest="cmd", required=True)
    for nome, ajuda in (("novo", "cria a pasta de trabalho"), ("conferir", "confere as regras e os porquês")):
        s.add_parser(nome, help=ajuda).add_argument("pasta")
    p = s.add_parser("lote", help="edita os vídeos da pasta bruto/")
    p.add_argument("pasta")
    p.add_argument("--estilo", required=True)
    p.add_argument("--piloto", action="store_true", help=f"só os {fila.PILOTO} primeiros")
    p.add_argument("--paralelo", type=int, default=2)
    p.add_argument("--piso-gb", type=float, default=60, help="para antes de encher o disco")
    p.add_argument("--trabalha-h", type=float, default=4, help="0 desliga o descanso")
    p.add_argument("--descansa-min", type=float, default=30)
    p.add_argument("--codificador", default="libx264", choices=["libx264", "h264_nvenc", "h264_videotoolbox"])
    p = s.add_parser("aprovar", help="aprova o piloto que você assistiu")
    p.add_argument("pasta")
    p.add_argument("--estilo", required=True)
    p = s.add_parser("consistencia", help="compara o que entrou com o que saiu")
    p.add_argument("pasta")
    p.add_argument("--estilo", required=True)
    p.add_argument("--saida")
    p = s.add_parser("pausas", help="mostra as pausas que a transcrição esconde")
    p.add_argument("video")
    p.add_argument("palavras")
    p.add_argument("--saida")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "novo":
            return novo(a.pasta)
        if a.cmd == "conferir":
            return conferir(a.pasta)
        if a.cmd == "lote":
            return fila.lote(a.pasta, a.estilo, a.piloto, a.paralelo, a.piso_gb, a.trabalha_h,
                             a.descansa_min, a.codificador)
        if a.cmd == "aprovar":
            return fila.aprovar(a.pasta, a.estilo)
        if a.cmd == "consistencia":
            return medir.consistencia(a.pasta, a.estilo, a.saida)
        return medir.pausas(a.video, a.palavras, saida=a.saida)
    except (comum.Falha, FileNotFoundError) as x:
        print("ERRO:", x)
        return 1


if __name__ == "__main__":
    sys.exit(main())
