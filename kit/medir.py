"""Consistência do lote e a prova das pausas que o texto não mostra."""
from statistics import median, pstdev

from . import cerebro, comum, editar, fila


def _faixa(xs):
    if not xs:
        return None
    return {"menor": round(min(xs), 2), "meio": round(median(xs), 2), "maior": round(max(xs), 2),
            "espalha": round(max(xs) - min(xs), 2), "desvio": round(pstdev(xs), 2)}


def consistencia(base, estilo, saida=None):
    """Compara o que entrou com o que saiu. Só aprova se TODOS os brutos de agora estão prontos e na régua."""
    v = cerebro.carregar(base, estilo)
    sig = cerebro.assinatura(v)
    e = fila.ler_estado(base, estilo)["videos"]
    ok, erros, faltam, fora, ouvir = {}, {}, [], {}, {}
    todos = fila.brutos(base, estilo)
    for b in todos:
        x = e.get(b.stem)
        if x and x["situacao"] == "erro" and x["regras"] == sig:
            erros[b.name] = x["erro"]
        elif not fila.vale(base, estilo, b, x, sig, v) or x["onde"] != "pronto":
            faltam.append(b.name)
        else:
            ok[b.name] = x
            r = editar.reprova(x["depois"], v)
            if r:
                fora[b.name] = r
            if x["palavras_no_corte"]:
                ouvir[b.name] = x["palavras_no_corte"]
    ruim = bool(fora or erros or faltam or not ok)
    rel = {"estilo": estilo, "veredito": "REPROVADO" if ruim else "APROVADO", "brutos": len(todos),
           "prontos": len(ok), "com_erro": erros, "faltam": faltam, "fora_da_regua": fora,
           "ouvir_palavras_no_corte": ouvir,
           "minutos_que_entraram": round(sum(x["antes"]["duracao"] for x in ok.values()) / 60, 1),
           "minutos_que_sairam": round(sum(x["depois"]["duracao"] for x in ok.values()) / 60, 1),
           "pausas_longas_encurtadas": sum(x["antes"]["pausas_longas"] for x in ok.values()),
           "volume_lufs": {l: _faixa([x[l]["lufs"] for x in ok.values()]) for l in ("antes", "depois")},
           "maior_pausa_s": {l: _faixa([x[l]["maior_pausa"] for x in ok.values()]) for l in ("antes", "depois")}}
    if saida:
        comum.gravar_relatorio(saida, rel)
    print(f"== {rel['veredito']} == {len(ok)} de {len(todos)} vídeos prontos no estilo {estilo}")
    for nome, k, u in (("volume", "volume_lufs", "LUFS"), ("maior pausa", "maior_pausa_s", "s")):
        a, d = rel[k]["antes"], rel[k]["depois"]
        if not a:
            continue
        print(f"  {nome}: de {a['menor']} a {a['maior']} {u} antes; de {d['menor']} a {d['maior']} {u} depois")
    print(f"  tempo: {rel['minutos_que_entraram']} min entraram, {rel['minutos_que_sairam']} min saíram")
    for n, r in erros.items():
        print(f"  ERRO {n}: {r[:200]}")
    for n, r in fora.items():
        print(f"  FORA DA RÉGUA {n}: {'; '.join(r)}")
    if faltam:
        print(f"  FALTAM {len(faltam)}: {', '.join(faltam[:10])}")
    if ouvir:
        print(f"  ouça {len(ouvir)}: o texto põe palavra onde o som é silêncio ({', '.join(list(ouvir)[:5])})")
    print("  isto mede volume, pausa e formato; rosto e legenda, só olhando")
    return 1 if ruim else 0


def pausas(video, palavras, silencio_db=-35.0, minimo=0.3, saida=None):
    """Quantas pausas o som tem e quantas aparecem como espaço entre as palavras do texto."""
    ps = comum.ler_palavras(palavras)
    if len(ps) < 2:
        raise SystemExit("o arquivo de palavras tem menos de 2 palavras")
    ini, fim = ps[0]["start"], ps[-1]["end"]
    reais = [(a, b) for a, b in comum.silencios(video, silencio_db, minimo) if a > ini and b < fim]
    vaos = [(x["end"], y["start"]) for x, y in zip(ps, ps[1:]) if y["start"] > x["end"]]
    lista = []
    for a, b in reais:
        visto = sum(max(0.0, min(b, d) - max(a, c)) for c, d in vaos)
        lista.append({"de": round(a, 2), "ate": round(b, 2), "pausa": round(b - a, 2),
                      "no_texto": round(visto, 2), "aparece": visto >= (b - a) / 2})
    rel = {"pausas_no_som": len(lista), "aparecem_no_texto": sum(x["aparece"] for x in lista),
           "segundos_no_som": round(sum(x["pausa"] for x in lista), 2),
           "segundos_no_texto": round(sum(x["no_texto"] for x in lista), 2), "lista": lista}
    if saida:
        comum.gravar_relatorio(saida, rel)
    print(f"{rel['pausas_no_som']} pausas no som, {rel['aparecem_no_texto']} aparecem no texto "
          f"({rel['segundos_no_texto']} de {rel['segundos_no_som']} s)")
    return 0
