"""Rode com: python3 -m unittest -v (na raiz do kit). Precisa só do FFmpeg."""
import copy
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit import cerebro, comum, editar, fila, medir
from kit.__main__ import main

RAIZ = Path(__file__).resolve().parent.parent
MODELO = json.loads((RAIZ / "modelos" / "cerebro.json").read_text(encoding="utf-8"))


def fala(destino, partes=((1.0, 1), (1.2, 0), (1.0, 1)), ganho=0.05, tam="640x360"):
    """Vídeo de teste: partes (segundos, tem som?)."""
    expr, t = [], 0.0
    for d, som in partes:
        if som:
            expr.append(f"between(t,{t},{t + d})")
        t += d
    liga = "+".join(expr) or "0"
    comum.rodar(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=s={tam}:r=30:d={t}",
                 "-f", "lavfi", "-i", f"aevalsrc='{ganho}*sin(2*PI*300*t)*({liga})':s=48000:d={t}",
                 "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", "-shortest", str(destino)])


class Cerebro(unittest.TestCase):
    def test_modelo_e_estilos_passam(self):
        self.assertEqual(cerebro.conferir(MODELO)[0], [])
        for p in (RAIZ / "modelos" / "estilos").glob("*.json"):
            cerebro.juntar(MODELO, json.loads(p.read_text(encoding="utf-8")))

    def test_regra_sem_porque_reprova(self):
        c = copy.deepcopy(MODELO)
        c["regras"][0]["porque"] = ""
        self.assertTrue(any("porquê" in e for e in cerebro.conferir(c)[0]))

    def test_duas_regras_brigando_reprova(self):
        c = copy.deepcopy(MODELO)
        outra = copy.deepcopy(c["regras"][1])
        outra.update(id="volume-de-outro-curso", valores={"volume_lufs": -9})
        c["regras"].append(outra)
        self.assertTrue(any("conflito em volume_lufs" in e for e in cerebro.conferir(c)[0]))

    def test_mais_de_um_professor_avisa(self):
        c = dict(MODELO, professores=["a", "b"])
        self.assertTrue(any("professores" in a for a in cerebro.conferir(c)[1]))

    def test_valor_fora_ou_desconhecido_reprova(self):
        for v in ({"volume_lufs": 3}, {"formato": "3:7"}, {"legenda": 1}, {"brilho": 2}, {"legenda_palavras": 2.5}):
            c = copy.deepcopy(MODELO)
            c["regras"].append({"id": "x", "regra": "uma regra qualquer", "porque": "um motivo de cinco palavras",
                                "valores": v})
            self.assertTrue(any("x:" in e for e in cerebro.conferir(c)[0]), v)

    def test_estilo_precisa_de_porque(self):
        with self.assertRaises(SystemExit):
            cerebro.juntar(MODELO, {"nome": "e", "muda": {"volume_lufs": {"valor": -16}}})


class Plano(unittest.TestCase):
    v = cerebro.juntar(MODELO)

    def test_pausa_longa_vira_respiro_e_curta_fica(self):
        t = editar.plano([(1.0, 2.0), (3.0, 3.3)], 5.0, self.v)
        self.assertLess(abs(t[0][1] - 1.15) + abs(t[1][0] - 1.85), 0.04)
        self.assertEqual(len(t), 2)

    def test_silencio_nas_pontas_sai(self):
        t = editar.plano([(0.0, 2.0), (4.0, 6.0)], 6.0, self.v)
        self.assertEqual(len(t), 1)
        self.assertLess(abs(t[0][0] - 1.85) + abs(t[0][1] - 4.15), 0.04)

    def test_som_curto_entre_pausas_fica(self):
        t = editar.plano([(0.02, 1), (1.08, 2)], 3, dict(self.v, pausa_deixa_s=0))
        self.assertTrue(any(a <= 1.0 and b >= 1.08 for a, b in t), t)
        t = editar.plano([(0.02, 1), (1.01, 2)], 3, dict(self.v, pausa_deixa_s=0))
        self.assertTrue(any(a <= 1.0 and b >= 1.01 for a, b in t), t)

    def test_ultima_palavra_aparece(self):
        with tempfile.TemporaryDirectory() as d:
            editar.legenda([{"word": "fim", "start": 2.4, "end": 2.7}], [(0, 2)], self.v, Path(d) / "l.ass")
            self.assertIn("0:00:01.75,0:00:02.00", (Path(d) / "l.ass").read_text(encoding="utf-8"))

    def test_palavra_no_trecho_tirado_e_avisada(self):
        ps = [{"word": "a", "start": 1.4, "end": 1.8}, {"word": "b", "start": 1.0, "end": 1.4}]
        self.assertEqual(editar.no_corte(ps, [(0, 1.15), (2, 3)]), ["a"])

    def test_tempo_da_legenda_acompanha_o_corte(self):
        t = [(0.0, 1.15), (1.85, 5.0)]
        self.assertAlmostEqual(editar.novo_tempo(2.0, t), 1.30)
        self.assertAlmostEqual(editar.novo_tempo(1.5, t), 1.15)

    def test_legenda_nao_junta_duas_frases(self):
        ps = [{"word": w, "start": i * 0.3, "end": i * 0.3 + 0.25} for i, w in enumerate("o kit escuta. A resposta vem".split())]
        with tempfile.TemporaryDirectory() as d:
            editar.legenda(ps, [(0, 5)], self.v, Path(d) / "l.ass")
            txt = (Path(d) / "l.ass").read_text(encoding="utf-8")
        self.assertEqual([x.split("}")[1] for x in txt.splitlines() if x.startswith("Dialogue")], ["o kit escuta.", "A resposta vem"])

    def test_recorte_nunca_sai_do_quadro(self):
        for foco in (0.0, 1.0):
            w, h, x, y = map(int, editar._recorte(1920, 1080, dict(self.v, foco_x=foco), 1.08)[5:].split(",")[0].split(":"))
            self.assertTrue(0 <= x and x + w <= 1920 and 0 <= y and y + h <= 1080)


class Lote(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.b = self.d / "base com espaço"
        self.assertEqual(main(["novo", str(self.b)]), 0)
        c = json.loads((self.b / "cerebro.json").read_text(encoding="utf-8"))
        for r in c["regras"]:
            if r["id"] == "legenda":
                r["valores"]["legenda"] = False
        self.cer = c
        self.grava()

    def grava(self):
        comum.gravar_json(self.b / "cerebro.json", self.cer)

    def tearDown(self):
        shutil.rmtree(self.d)

    def roda(self, **k):
        k.setdefault("piso_gb", 0)
        k.setdefault("_exige_aceite", len(fila.brutos(self.b, "vertical")) > fila.PILOTO)   # os testes curtos pulam o aceite
        return fila.lote(self.b, "vertical", **k)

    def test_ponta_a_ponta(self):
        for i, g in enumerate((0.02, 0.05, 0.1, 0.2)):
            fala(self.b / "bruto" / f"f{i}.mp4", ganho=g)
        (self.b / "bruto" / "z-quebrado.mp4").write_bytes(b"isto nao e video")
        antes = {p.name: p.read_bytes() for p in (self.b / "bruto").iterdir()}
        with self.assertRaises(SystemExit):          # sem piloto não roda
            self.roda()
        self.assertEqual(self.roda(piloto=True), 0)
        self.assertEqual(fila.aprovar(self.b, "vertical"), 0)
        self.assertEqual(self.roda(), 1)             # 1 quebrado, os outros saem
        e = fila.ler_estado(self.b, "vertical")
        self.assertEqual(sorted(x["situacao"] for x in e["videos"].values()), ["erro"] + ["pronto"] * 4)
        self.assertEqual(e["rodadas"][-1]["ja_estava"], 3)
        for x in e["videos"].values():
            if x["situacao"] == "pronto":
                self.assertEqual((x["depois"]["largura"], x["depois"]["altura"]), (1080, 1920))
                self.assertLess(abs(x["depois"]["lufs"] + 14), 0.75)
                self.assertLess(x["depois"]["duracao"], 2.6)
        self.assertEqual(medir.consistencia(self.b, "vertical", self.d / "r.json"), 1)   # um deu erro
        r = json.loads((self.d / "r.json").read_text(encoding="utf-8"))
        self.assertEqual((r["prontos"], list(r["com_erro"]), r["fora_da_regua"]), (4, ["z-quebrado.mp4"], {}))
        self.assertEqual(antes, {p.name: p.read_bytes() for p in (self.b / "bruto").iterdir()})
        self.cer["regras"][1]["valores"]["volume_lufs"] = -16      # mudou a regra: piloto volta
        self.grava()
        with self.assertRaises(SystemExit):
            self.roda()

    def test_retoma_sem_refazer(self):
        for i in range(2):
            fala(self.b / "bruto" / f"f{i}.mp4")
        real, n = editar.editar, []

        def cai(b, *a, **k):
            n.append(b.name)
            if len(n) == 2:
                raise KeyboardInterrupt
            return real(b, *a, **k)
        with mock.patch.object(editar, "editar", cai), self.assertRaises(KeyboardInterrupt):
            self.roda(paralelo=1)
        self.assertEqual(self.roda(paralelo=1), 0)
        r = fila.ler_estado(self.b, "vertical")["rodadas"][-1]
        self.assertEqual((r["ja_estava"], r["pronto"]), (1, 1))

    def test_relatorio_nunca_cai_em_cima_de_arquivo(self):
        fala(self.b / "bruto" / "f.mp4")
        self.assertEqual(self.roda(), 0)
        antes = (self.b / "bruto" / "f.mp4").read_bytes()
        for alvo in ("bruto/f.mp4", "cerebro.json"):
            self.assertEqual(main(["consistencia", str(self.b), "--estilo", "vertical", "--saida", str(self.b / alvo)]), 1)
        self.assertEqual(antes, (self.b / "bruto" / "f.mp4").read_bytes())
        self.assertIn("regras", (self.b / "cerebro.json").read_text(encoding="utf-8"))
        for nome in ("r.json.tmp", "s.json"):                # nem por atalho
            (self.d / nome).symlink_to(self.b / "bruto" / "f.mp4")
        main(["consistencia", str(self.b), "--estilo", "vertical", "--saida", str(self.d / "r.json")])
        main(["consistencia", str(self.b), "--estilo", "vertical", "--saida", str(self.d / "s.json")])
        self.assertEqual(antes, (self.b / "bruto" / "f.mp4").read_bytes())

    def test_pronto_truncado_ou_apagado_nao_vale(self):
        fala(self.b / "bruto" / "f.mp4")
        self.assertEqual(self.roda(piloto=True), 0)
        p = fila.caminho(self.b, "vertical", "f", "piloto")
        p.write_bytes(p.read_bytes()[: p.stat().st_size // 2])
        with self.assertRaises(SystemExit):
            fila.aprovar(self.b, "vertical")
        self.assertEqual(medir.consistencia(self.b, "vertical", self.d / "vazio.json"), 1)
        self.assertEqual(json.loads((self.d / "vazio.json").read_text(encoding="utf-8"))["faltam"], ["f.mp4"])
        self.assertEqual(self.roda(piloto=True), 0)
        self.assertEqual(fila.aprovar(self.b, "vertical"), 0)
        fila.caminho(self.b, "vertical", "f").unlink()
        with self.assertRaises(SystemExit):
            fila.aprovar(self.b, "vertical")

    def test_piloto_novo_so_troca_o_pronto_no_aceite(self):
        for i in range(4):
            fala(self.b / "bruto" / f"f{i}.mp4")
        self.roda(piloto=True)
        fila.aprovar(self.b, "vertical")
        p = fila.caminho(self.b, "vertical", "f0")
        antes = p.read_bytes()
        self.cer["regras"][1]["valores"]["volume_lufs"] = -16
        self.grava()
        self.assertEqual(self.roda(piloto=True), 0)
        self.assertEqual(p.read_bytes(), antes)
        fila.aprovar(self.b, "vertical")
        self.assertNotEqual(p.read_bytes(), antes)
        self.assertIn(antes, [x.read_bytes() for x in (self.b / "anteriores").iterdir()])
        fala(self.b / "bruto" / "f1.mp4", ganho=0.1)         # trocou um bruto do piloto: precisa de novo aceite
        with self.assertRaises(SystemExit):
            self.roda()

    def test_lote_so_conta_o_que_esta_em_pronto(self):
        for i in range(4):
            fala(self.b / "bruto" / f"f{i}.mp4")
        self.roda(piloto=True)
        fila.aprovar(self.b, "vertical")
        fila.caminho(self.b, "vertical", "f0").unlink()
        self.roda(piloto=True)                               # f0 fica só em piloto/
        self.assertEqual(self.roda(), 0)
        self.assertEqual(medir.consistencia(self.b, "vertical"), 0)

    def test_imagem_que_acaba_antes_da_fala_da_erro(self):
        comum.rodar(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=2.2", "-f", "lavfi",
                     "-i", "aevalsrc='0.1*sin(2*PI*300*t)':s=48000:d=3", "-c:v", "libx264", self.b / "bruto" / "f.mp4"])
        self.assertEqual(self.roda(), 1)
        self.assertIn("antes da fala", fila.ler_estado(self.b, "vertical")["videos"]["f"]["erro"])

    def test_refazer_guarda_a_versao_de_antes(self):
        fala(self.b / "bruto" / "f.mp4")
        self.assertEqual(self.roda(), 0)
        velho = fila.caminho(self.b, "vertical", "f").read_bytes()
        self.cer["regras"][1]["valores"]["volume_lufs"] = -16
        self.grava()
        self.assertEqual(self.roda(), 0)
        self.assertEqual([p.read_bytes() for p in (self.b / "anteriores").iterdir()], [velho])

    def test_troca_no_miolo_do_bruto_e_vista(self):
        a, b = self.d / "a", self.d / "b"
        a.write_bytes(bytes(3 << 20))
        b.write_bytes(bytes(1500000) + b"x" + bytes((3 << 20) - 1500001))
        self.assertNotEqual(comum.digital(a), comum.digital(b))

    def test_som_atrasado_continua_junto_da_imagem(self):
        """Tela branca e apito no mesmo instante; o som do arquivo começa 0,5 s depois da imagem."""
        v, a, f = self.d / "v.mp4", self.d / "a.wav", self.b / "bruto" / "f.mp4"
        comum.rodar(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                     "color=black:s=640x360:r=30:d=4,drawbox=c=white:t=fill:enable='between(t,1,3)'",
                     "-c:v", "libx264", "-pix_fmt", "yuv420p", v])
        comum.rodar(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                     "aevalsrc='0.1*sin(2*PI*300*t)*between(t,0.5,2.5)':s=48000:d=3.5", a])
        comum.rodar(["ffmpeg", "-y", "-loglevel", "error", "-i", v, "-itsoffset", "0.5", "-i", a, "-map", "0:v",
                     "-map", "1:a", "-c:v", "copy", "-c:a", "aac", f])
        self.assertEqual(self.roda(), 0)
        s = fila.caminho(self.b, "vertical", "f")
        som = comum.silencios(s, -35, 0.05)[0][1]
        out = comum.rodar(["ffmpeg", "-hide_banner", "-i", s, "-vf", "blackdetect=d=0.03:pix_th=0.2", "-an", "-f", "null", "-"])
        luz = float(out.split("black_end:")[1].split()[0])
        self.assertLess(abs(som - luz), 0.07)

    def test_celular_em_pe_60fps_e_nome_dificil(self):
        cru = self.d / "cru.mp4"
        fala(cru)
        rot, dif = self.b / "bruto" / "rot.mov", self.b / "bruto" / "é'🚀 a,b;[1].mp4"
        comum.rodar(["ffmpeg", "-y", "-loglevel", "error", "-display_rotation", "90", "-i", cru, "-c", "copy", rot])
        comum.rodar(["ffmpeg", "-y", "-loglevel", "error", "-i", cru, "-r", "60", "-ac", "1", dif])
        f = comum.ficha(rot)
        self.assertEqual((f["largura"], f["altura"]), (360, 640))
        self.cer["regras"][4]["valores"]["legenda"] = True
        self.grava()
        for b in (rot, dif):
            comum.gravar_json(self.b / "palavras" / f"{b.stem}.json", [{"word": "olá", "start": 0.1, "end": 0.6}])
        self.assertEqual(self.roda(), 0)

    def test_disco_no_piso_para_sem_apagar(self):
        fala(self.b / "bruto" / "f.mp4")
        self.assertEqual(self.roda(piso_gb=60, _livre=lambda: 10), 1)
        self.assertEqual(fila.ler_estado(self.b, "vertical")["videos"], {})
        self.assertTrue((self.b / "bruto" / "f.mp4").exists())

    def test_descansa(self):
        for i in range(2):
            fala(self.b / "bruto" / f"f{i}.mp4")
        d = []
        self.assertEqual(self.roda(paralelo=1, trabalha_h=1e-9, descansa_min=30, _dorme=d.append), 0)
        self.assertEqual(d, [1800.0, 1800.0])

    def test_cada_estilo_edita_so_os_seus(self):
        (self.b / "bruto" / "aula").mkdir()
        fala(self.b / "bruto" / "f.mp4")
        fala(self.b / "bruto" / "aula" / "f.mp4", ganho=0.1)     # mesmo nome, outro vídeo
        self.assertEqual([p.parent.name for p in fila.brutos(self.b, "vertical")], ["bruto"])
        self.assertEqual([p.parent.name for p in fila.brutos(self.b, "aula")], ["aula"])
        for pasta, palavra in (("", "reel"), ("aula", "aula")):
            (self.b / "palavras" / pasta).mkdir(exist_ok=True)
            (self.b / "palavras" / pasta / "f.json").write_text(palavra)
        self.assertEqual([fila._palavras(self.b, fila.brutos(self.b, e)[0]).read_text() for e in ("vertical", "aula")],
                         ["reel", "aula"])
        with self.assertRaises(SystemExit):          # 1 vídeo só também espera o aceite
            fila.lote(self.b, "aula", piso_gb=0)
        self.assertEqual(fila.lote(self.b, "aula", piso_gb=0, piloto=True), 0)
        self.assertEqual(fila.aprovar(self.b, "aula"), 0)
        self.assertEqual(fila.lote(self.b, "aula", piso_gb=0), 0)
        self.assertEqual(self.roda(), 0)
        (self.b / "bruto" / "aula" / "f.mp4").rename(self.b / "bruto" / "aula" / "outro.mp4")
        with self.assertRaises(SystemExit):          # trocou o vídeo aprovado por outro: assiste de novo
            fila.lote(self.b, "aula", piso_gb=0)
        (self.b / "bruto" / "aula" / "outro.mp4").rename(self.b / "bruto" / "aula" / "f.mp4")
        for e, w in (("vertical", 1080), ("aula", 1920)):
            x = fila.ler_estado(self.b, e)["videos"]
            self.assertEqual([y["depois"]["largura"] for y in x.values()], [w])

    def test_dois_lotes_na_mesma_pasta(self):
        fala(self.b / "bruto" / "f.mp4")
        (self.b / "estado").mkdir()
        (self.b / "estado" / "rodando.pid").write_text(str(os.getpid()))
        with self.assertRaises(SystemExit):
            self.roda()

    def test_legenda_sem_palavras_diz_o_que_falta(self):
        self.cer["regras"][4]["valores"]["legenda"] = True
        self.grava()
        fala(self.b / "bruto" / "f.mp4")
        self.assertEqual(self.roda(), 1)
        self.assertIn("palavras", fila.ler_estado(self.b, "vertical")["videos"]["f"]["erro"])
        comum.gravar_json(self.b / "palavras" / "f.json", [])
        self.assertEqual(self.roda(), 1)
        self.assertIn("nenhuma palavra", fila.ler_estado(self.b, "vertical")["videos"]["f"]["erro"])
        comum.gravar_json(self.b / "palavras" / "f.json", [{"word": "olá", "start": 0.1, "end": 0.6},
                                                          {"word": "você", "start": 2.3, "end": 2.9}])
        self.assertEqual(self.roda(), 0)
        self.assertEqual(fila.ler_estado(self.b, "vertical")["videos"]["f"]["blocos_de_legenda"], 2)

    def test_pausas_que_o_texto_esconde(self):
        v = self.d / "p.mp4"
        fala(v)
        for fim, esperado in ((2.2, 0), (1.0, 1)):
            comum.gravar_json(self.d / "p.json", [{"word": "a", "start": 0, "end": fim}, {"word": "b", "start": 2.2, "end": 3.2}])
            self.assertEqual(medir.pausas(v, self.d / "p.json", saida=self.d / f"r{esperado}.json"), 0)
            r = json.loads((self.d / f"r{esperado}.json").read_text(encoding="utf-8"))
            self.assertEqual((r["pausas_no_som"], r["aparecem_no_texto"]), (1, esperado))


if __name__ == "__main__":
    unittest.main()
