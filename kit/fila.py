"""O lote: aplica o mesmo cérebro em todos os vídeos, um registro por vídeo.

- Piloto primeiro: até você aprovar 3 vídeos deste estilo, o lote inteiro não roda.
- Retoma: caiu no meio, rode de novo; o que está pronto não é refeito.
- Mudou uma regra: o piloto volta e os vídeos daquele estilo são refeitos.
- Um vídeo com erro não para os outros.
- Disco no piso ou hora do descanso: a fila espera ou para, sem apagar bruto nem pronto.
"""
import json
import os
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import cerebro, comum, editar

PILOTO = 3


def _estado(base, estilo):
    return Path(base) / "estado" / f"{estilo}.json"


def ler_estado(base, estilo):
    p = _estado(base, estilo)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"videos": {}, "aprovado": None}


def brutos(base, estilo=None):
    """Os vídeos de um estilo: bruto/<estilo>/ se a subpasta existe; senão, os que estão soltos em bruto/."""
    pasta = Path(base) / "bruto"
    if estilo and (pasta / estilo).is_dir():
        pasta = pasta / estilo
    return sorted(p for p in pasta.iterdir()
                  if p.suffix.lower() in comum.VIDEOS and not p.name.startswith("."))


def _palavras(base, bruto):
    """A transcrição fica no mesmo lugar do vídeo: bruto/aula/x.mp4 usa palavras/aula/x.json."""
    p = Path(base) / "palavras" / bruto.parent.relative_to(Path(base) / "bruto") / f"{bruto.stem}.json"
    return p if p.exists() else None


def _tranca(base):
    t = Path(base) / "estado" / "rodando.pid"
    t.parent.mkdir(parents=True, exist_ok=True)
    if t.exists():
        if os.name == "nt":                # no Windows não dá para perguntar se o processo vive
            raise SystemExit(f"já há um lote rodando nesta pasta. Se não há, apague {t}")
        try:
            os.kill(int(t.read_text()), 0)
        except (ValueError, ProcessLookupError):
            t.unlink(missing_ok=True)      # sobrou de uma queda
        else:
            raise SystemExit("já há um lote rodando nesta pasta")
    t.write_text(str(os.getpid()))
    return t


def caminho(base, estilo, nome, onde="pronto"):
    """O piloto fica em piloto/ e só vai para pronto/ quando você aprova."""
    return Path(base) / onde / estilo / f"{nome}__{estilo}.mp4"


def entrada(base, bruto, v):
    """Impressão digital do que entra: o bruto e, com legenda, as palavras."""
    pal = _palavras(base, bruto)
    return comum.digital(bruto) + (comum.digital(pal) if pal and v["legenda"] else "")


def vale(base, estilo, bruto, reg, sig, v):
    """O vídeo pronto é destas regras, deste bruto, e o arquivo está igual ao que passou na conferência."""
    if not reg or reg["situacao"] != "pronto" or reg["regras"] != sig:
        return False
    saida = caminho(base, estilo, bruto.stem, reg["onde"])
    return bool(saida.exists() and reg["bruto"] == entrada(base, bruto, v) and reg.get("arquivo") == comum.digital(saida))


def aprovar(base, estilo):
    v = cerebro.carregar(base, estilo)
    e, sig = ler_estado(base, estilo), cerebro.assinatura(v)
    piloto = brutos(base, estilo)[:PILOTO]
    prontos = [b for b in piloto if vale(base, estilo, b, e["videos"].get(b.stem), sig, v)]
    if not piloto or len(prontos) < len(piloto):
        raise SystemExit(f"o piloto tem {len(prontos)} de {len(piloto)} vídeos prontos com as regras de agora. "
                         "Rode: python3 -m kit lote <pasta> --estilo " + estilo + " --piloto")
    for b in piloto:
        reg = e["videos"][b.stem]
        if reg["onde"] == "piloto":
            editar.por_no_lugar(caminho(base, estilo, b.stem, "piloto"), caminho(base, estilo, b.stem), base)
            reg["onde"] = "pronto"
    e["aprovado"] = {"regras": sig, "itens": {b.stem: entrada(base, b, v) for b in piloto}}
    comum.gravar_json(_estado(base, estilo), e)
    print(f"piloto aprovado para '{estilo}' ({v['formato']}). Agora o lote pode rodar.")
    return 0


def lote(base, estilo, piloto=False, paralelo=2, piso_gb=60.0, trabalha_h=4.0, descansa_min=30.0,
         codificador="libx264", _livre=None, _dorme=time.sleep, _exige_aceite=True):
    comum.precisa_ffmpeg()
    base = Path(base)
    v = cerebro.carregar(base, estilo)
    sig = cerebro.assinatura(v)
    e = ler_estado(base, estilo)
    todos = brutos(base, estilo)
    if not todos:
        raise SystemExit(f"nenhum vídeo em {base / 'bruto' / estilo} nem solto em {base / 'bruto'}")
    nomes = [b.stem for b in todos]
    dobro = sorted({n for n in nomes if nomes.count(n) > 1})
    if dobro:
        raise SystemExit("dois brutos com o mesmo nome: " + ", ".join(dobro))
    ap = e.get("aprovado") or {}
    vistos = [b for b in todos if b.stem in ap.get("itens", {})]     # os aprovados que ainda estão na pasta, sem mudança
    aceito = (ap.get("regras") == sig and len(vistos) >= min(PILOTO, len(todos))
              and all(entrada(base, b, v) == ap["itens"][b.stem] for b in vistos))
    if not piloto and _exige_aceite and not aceito:          # vale até para grupo de 1 vídeo
        raise SystemExit("falta aprovar o piloto (ele ainda não rodou, ou uma regra, um vídeo ou um texto dele mudou).\n"
                         f"1. python3 -m kit lote {base} --estilo {estilo} --piloto\n"
                         f"2. assista aos vídeos em piloto/{estilo}/\n"
                         f"3. python3 -m kit aprovar {base} --estilo {estilo}")
    if piloto:
        todos = todos[:PILOTO]
    livre = _livre or (lambda: shutil.disk_usage(base).free / 1e9)
    trabalho, trava = base / "trabalho", threading.Lock()
    portao, parar = threading.Lock(), threading.Event()
    relogio = {"desde": time.time()}
    conta = {"pronto": 0, "ja_estava": 0, "erro": 0}
    tranca = _tranca(base)
    t0 = time.time()

    def espera_vez():
        with portao:                       # um por vez aqui: o descanso segura todos
            if parar.is_set():
                return False
            if livre() < piso_gb:
                for p in trabalho.glob("*.parcial.mp4") if paralelo == 1 else []:
                    p.unlink(missing_ok=True)
                if livre() < piso_gb:
                    print(f"PAREI: {livre():.0f} GB livres, e o piso é {piso_gb:.0f} GB. Nada foi apagado. "
                          "Libere espaço e rode o mesmo comando.", flush=True)
                    parar.set()
                    return False
            if trabalha_h and time.time() - relogio["desde"] > trabalha_h * 3600:
                print(f"descanso de {descansa_min:.0f} min para a máquina esfriar", flush=True)
                _dorme(descansa_min * 60)
                relogio["desde"] = time.time()
        return True

    def um(b):
        onde = "piloto" if piloto else "pronto"
        saida, pal = caminho(base, estilo, b.stem, onde), _palavras(base, b)
        reg = e["videos"].get(b.stem)
        if vale(base, estilo, b, reg, sig, v) and (piloto or reg["onde"] == "pronto"):
            with trava:
                conta["ja_estava"] += 1
            return
        if not espera_vez():
            return
        ini = time.time()
        reg = {"regras": sig, "onde": onde}
        try:
            reg["bruto"] = entrada(base, b, v)
            reg.update(editar.editar(b, saida, v, pal, trabalho, codificador,
                                     max(1, (os.cpu_count() or 4) // paralelo), base))
            reg["situacao"] = "pronto"
        except comum.Falha as x:
            reg.update(situacao="erro", erro=str(x))
        except Exception as x:             # arquivo torto não derruba os outros
            reg.update(situacao="erro", erro=f"{type(x).__name__}: {x}")
        reg["segundos"] = round(time.time() - ini, 1)
        with trava:
            e["videos"][b.stem] = reg
            conta[reg["situacao"]] += 1
            comum.gravar_json(_estado(base, estilo), e)
            n = sum(conta.values())
            print(f"[{n}/{len(todos)}] {b.name}: {reg['situacao']} em {reg['segundos']} s"
                  + (f" ({reg['erro'][:160]})" if reg["situacao"] == "erro" else ""), flush=True)

    try:
        with ThreadPoolExecutor(max(1, paralelo)) as ex:
            list(ex.map(um, todos))
    finally:
        tranca.unlink(missing_ok=True)
    seg = time.time() - t0
    e.setdefault("rodadas", []).append({"quando": time.strftime("%Y-%m-%d %H:%M"), "segundos": round(seg, 1),
                                        "paralelo": paralelo, "codificador": codificador, "piloto": piloto, **conta})
    comum.gravar_json(_estado(base, estilo), e)
    print(f"\n{conta['pronto']} prontos, {conta['ja_estava']} já estavam, {conta['erro']} com erro, em {seg / 60:.1f} min")
    return 1 if conta["erro"] or parar.is_set() else 0
