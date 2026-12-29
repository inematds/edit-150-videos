"""O cérebro: as regras de edição, cada uma com o porquê, iguais para todos os vídeos.

Uma regra boa tem: o que fazer, por que, de onde veio e um valor que dá para conferir.
O estilo (vertical, aula, podcast...) herda o cérebro e só muda o que declarar, também com o porquê.
"""
import hashlib
import json
from pathlib import Path

# parâmetro: (tipo, mínimo, máximo) ou lista de escolhas
PARAMETROS = {
    "pausa_corta_s": (float, 0.2, 5.0),     # silêncio a partir deste tamanho é encurtado
    "pausa_deixa_s": (float, 0.0, 2.0),     # quanto de respiro fica no lugar
    "silencio_db": (float, -70.0, -15.0),   # abaixo disto é silêncio
    "volume_lufs": (float, -30.0, -8.0),
    "volume_folga": (float, 0.1, 3.0),
    "pico_dbtp": (float, -9.0, -0.5),
    "formato": ["9:16", "16:9", "1:1", "4:5"],
    "foco_x": (float, 0.0, 1.0),            # onde fica o rosto na largura do quadro: 0 esquerda, 1 direita
    "zoom_corte": (float, 1.0, 1.25),       # aproximação alternada para esconder o corte
    "legenda": [True, False],
    "legenda_palavras": (int, 1, 8),
    "legenda_altura": (float, 0.05, 0.95),  # 0 topo, 1 base
    "duracao_max_s": (float, 5.0, 36000.0),
}
QUADRO = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}


def _valor_ruim(nome, v):
    regra = PARAMETROS[nome]
    if isinstance(regra, list):
        return None if v in regra and not (isinstance(v, int) and not isinstance(v, bool)) else \
            f"{nome}: use um destes: {', '.join(map(str, regra))}"
    tipo, lo, hi = regra
    if isinstance(v, bool) or not isinstance(v, (int, float)) or (tipo is int and int(v) != v):
        return f"{nome}: precisa ser número"
    return None if lo <= v <= hi else f"{nome}: {v} está fora de {lo} a {hi}"


def conferir(c):
    """Lista de erros e de avisos do cérebro."""
    erros, avisos, vistos, ids = [], [], {}, set()
    for i, r in enumerate(c.get("regras", []), 1):
        nome = r.get("id") or f"regra {i}"
        if nome in ids:
            erros.append(f"{nome}: há duas regras com este nome")
        ids.add(nome)
        if len(str(r.get("regra", "")).split()) < 3:
            erros.append(f"{nome}: escreva a regra em uma frase")
        if len(str(r.get("porque", "")).split()) < 5:
            erros.append(f"{nome}: falta o porquê (sem ele a IA pergunta de novo ou adivinha)")
        if not r.get("origem"):
            avisos.append(f"{nome}: diga de onde veio (tutorial, seu melhor vídeo, sua correção)")
        for p, v in (r.get("valores") or {}).items():
            if p not in PARAMETROS:
                erros.append(f"{nome}: não conheço o valor '{p}'")
                continue
            ruim = _valor_ruim(p, v)
            if ruim:
                erros.append(f"{nome}: {ruim}")
            if p in vistos:
                erros.append(f"conflito em {p}: '{vistos[p]}' e '{nome}' mandam coisas; fique com uma")
            vistos.setdefault(p, nome)
    if not c.get("regras"):
        erros.append("o cérebro está vazio")
    faltam = [p for p in PARAMETROS if p not in vistos]
    if c.get("regras") and faltam:
        erros.append("nenhuma regra diz: " + ", ".join(faltam))
    prof = c.get("professores") or []
    if len(prof) > 1:
        avisos.append(f"{len(prof)} professores: cada um edita de um jeito. Escolha um como base "
                      "e deixe os outros para um estilo separado")
    return erros, avisos


def juntar(c, estilo=None):
    """Valores que valem para um estilo: cérebro + o que o estilo muda."""
    erros, _ = conferir(c)
    vals = {}
    for r in c.get("regras", []):
        vals.update(r.get("valores") or {})
    if estilo:
        for p, m in (estilo.get("muda") or {}).items():
            if p not in PARAMETROS:
                erros.append(f"estilo {estilo.get('nome')}: não conheço o valor '{p}'")
                continue
            if not isinstance(m, dict) or "valor" not in m or len(str(m.get("porque", "")).split()) < 5:
                erros.append(f"estilo {estilo.get('nome')}: {p} precisa de valor e porquê")
                continue
            ruim = _valor_ruim(p, m["valor"])
            if ruim:
                erros.append(f"estilo {estilo.get('nome')}: {ruim}")
            vals[p] = m["valor"]
    if not erros and vals["pausa_deixa_s"] >= vals["pausa_corta_s"]:
        erros.append("pausa_deixa_s tem de ser menor que pausa_corta_s")
    if erros:
        raise SystemExit("o cérebro não passou:\n  - " + "\n  - ".join(erros))
    return vals


def carregar(base, nome_estilo):
    base = Path(base)
    c = json.loads((base / "cerebro.json").read_text(encoding="utf-8"))
    e = json.loads((base / "estilos" / f"{nome_estilo}.json").read_text(encoding="utf-8"))
    return juntar(c, e)


def assinatura(vals):
    """Muda uma regra que altera o vídeo, muda a assinatura: só então o vídeo é refeito."""
    return hashlib.sha256(json.dumps(vals, sort_keys=True).encode()).hexdigest()[:12]
