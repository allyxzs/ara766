import json
import math
import os
import sys
import threading
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from experimentos_infra.core import (
    EXPERIMENTO_DEMO, analisar_experimento, grafico_svg, relatorio_demo,
    resumo_texto)
from experimentos_infra.server import criar_servidor

RAIZ = os.path.join(os.path.dirname(__file__), "..")


def experimento(**mudancas):
    exp = json.loads(json.dumps(EXPERIMENTO_DEMO))
    exp.update(mudancas)
    return exp


class TestNucleo(unittest.TestCase):
    def test_demo_valores_conhecidos(self):
        rel = relatorio_demo()
        self.assertAlmostEqual(rel["efeitoAbsoluto"], -18.2, places=6)
        self.assertAlmostEqual(rel["efeitoRelativoPct"], -9.9781, places=3)
        # erro-padrão de Welch: sqrt(64²/320 + 58,5²/310)
        self.assertAlmostEqual(
            rel["erroPadrao"],
            math.sqrt(64.0 ** 2 / 320 + 58.5 ** 2 / 310), places=5)
        self.assertAlmostEqual(rel["z"], -3.7275, places=3)
        self.assertAlmostEqual(rel["pValor"], 0.0001934, places=6)
        self.assertAlmostEqual(rel["ic95"]["inferior"], -27.7697, places=3)
        self.assertAlmostEqual(rel["ic95"]["superior"], -8.6303, places=3)
        self.assertAlmostEqual(rel["mde"], 13.6789, places=3)
        self.assertEqual(rel["nNecessarioPorGrupo"], 179)
        self.assertTrue(rel["significativo"])
        self.assertEqual(rel["decisao"], "adotar")
        self.assertEqual(rel["guardrailsViolados"], [])

    def test_guardrails_demo(self):
        g = relatorio_demo()["guardrails"]
        self.assertAlmostEqual(g[0]["variacaoPct"], 7.1429, places=3)
        self.assertFalse(g[0]["violado"])
        self.assertAlmostEqual(g[1]["variacaoPct"], -4.9180, places=3)
        self.assertFalse(g[1]["violado"])

    def test_decisao_rejeitar(self):
        # menor é melhor, mas o tratamento piorou com significância
        rel = analisar_experimento(experimento(
            tratamento={"n": 310, "media": 201.0, "desvio": 58.5}))
        self.assertTrue(rel["significativo"])
        self.assertEqual(rel["decisao"], "rejeitar")

    def test_decisao_continuar_coletando(self):
        rel = analisar_experimento(experimento(
            controle={"n": 40, "media": 182.4, "desvio": 64.0},
            tratamento={"n": 38, "media": 176.0, "desvio": 58.5}))
        self.assertFalse(rel["significativo"])
        self.assertLess(rel["ic95"]["inferior"], 0)
        self.assertGreater(rel["ic95"]["superior"], 0)
        self.assertEqual(rel["decisao"], "continuar coletando")
        self.assertGreater(rel["nNecessarioPorGrupo"], 40)

    def test_decisao_parar_guardrail_violado(self):
        rel = analisar_experimento(experimento(guardrails=[
            {"nome": "taxa de erro (%)", "controle": 0.42,
             "tratamento": 0.60, "limiteVariacaoPct": 10.0}]))
        self.assertEqual(rel["decisao"], "parar")
        self.assertEqual(rel["guardrailsViolados"], ["taxa de erro (%)"])
        self.assertTrue(rel["guardrails"][0]["violado"])
        self.assertAlmostEqual(rel["guardrails"][0]["variacaoPct"], 42.8571, places=3)

    def test_maior_melhor_adotar(self):
        rel = analisar_experimento({
            "nome": "Novo botão", "metrica": "conversão", "unidade": "%",
            "menorMelhor": False,
            "controle": {"n": 2000, "media": 4.1, "desvio": 1.2},
            "tratamento": {"n": 1980, "media": 4.6, "desvio": 1.25},
            "guardrails": []})
        self.assertGreater(rel["efeitoAbsoluto"], 0)
        self.assertEqual(rel["decisao"], "adotar")

    def test_efeito_zero(self):
        rel = analisar_experimento(experimento(
            tratamento={"n": 310, "media": 182.4, "desvio": 58.5}))
        self.assertEqual(rel["efeitoAbsoluto"], 0.0)
        self.assertEqual(rel["pValor"], 1.0)
        self.assertIsNone(rel["nNecessarioPorGrupo"])
        self.assertEqual(rel["decisao"], "continuar coletando")

    def test_guardrail_controle_zero(self):
        rel = analisar_experimento(experimento(guardrails=[
            {"nome": "erros fatais", "controle": 0, "tratamento": 3,
             "limiteVariacaoPct": 5.0}]))
        self.assertIsNone(rel["guardrails"][0]["variacaoPct"])
        self.assertTrue(rel["guardrails"][0]["violado"])
        self.assertEqual(rel["decisao"], "parar")

    def test_entradas_invalidas(self):
        casos = [
            "não é objeto",
            experimento(controle={"n": 1, "media": 10, "desvio": 2}),
            experimento(tratamento={"n": 10, "media": 10, "desvio": 0}),
            experimento(tratamento={"n": 10, "media": 10, "desvio": -3}),
            experimento(controle={"n": 10.5, "media": 10, "desvio": 2}),
            experimento(controle={"n": 10, "media": "dez", "desvio": 2}),
            experimento(menorMelhor="sim"),
            experimento(guardrails=[{"nome": "x", "controle": 1,
                                     "tratamento": 2, "limiteVariacaoPct": -1}]),
            experimento(guardrails=[{"controle": 1, "tratamento": 2,
                                     "limiteVariacaoPct": 5}]),
            {k: v for k, v in EXPERIMENTO_DEMO.items() if k != "controle"},
        ]
        for caso in casos:
            with self.subTest(caso=str(caso)[:60]):
                with self.assertRaises(ValueError):
                    analisar_experimento(caso)

    def test_demo_igual_exemplo(self):
        caminho = os.path.join(RAIZ, "exemplo", "experimento.json")
        with open(caminho, encoding="utf-8") as f:
            texto = f.read()
        self.assertEqual(json.loads(texto), EXPERIMENTO_DEMO)
        self.assertEqual(
            texto,
            json.dumps(EXPERIMENTO_DEMO, ensure_ascii=False, indent=2) + "\n")

    def test_grafico_deterministico_e_asset(self):
        self.assertEqual(grafico_svg(), grafico_svg())
        self.assertIn("A · controle", grafico_svg())
        self.assertIn("B · tratamento", grafico_svg())
        with open(os.path.join(RAIZ, "assets", "grafico.svg"), encoding="utf-8") as f:
            self.assertEqual(f.read(), grafico_svg())

    def test_resumo_texto(self):
        texto = resumo_texto(relatorio_demo())
        self.assertIn("Decisão: ADOTAR", texto)
        self.assertIn("-18,20 ms", texto)
        self.assertIn("taxa de erro", texto)


class TestServidor(unittest.TestCase):
    def test_health_demo_analisar_pagina(self):
        srv = criar_servidor(0)
        porta = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/health") as r:
                self.assertEqual(json.load(r),
                                 {"ok": True, "agente": "ara766", "porta": 7660})
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/demo") as r:
                demo = json.load(r)
            self.assertEqual(demo["decisao"], "adotar")
            self.assertAlmostEqual(demo["efeitoAbsoluto"], -18.2, places=6)
            # POST com {"experimento": {...}}
            req = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/analisar",
                data=json.dumps({"experimento": EXPERIMENTO_DEMO}).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req) as r:
                self.assertEqual(json.load(r)["decisao"], "adotar")
            # POST com o objeto direto
            req = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/analisar",
                data=json.dumps(EXPERIMENTO_DEMO).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req) as r:
                self.assertEqual(json.load(r)["nNecessarioPorGrupo"], 179)
            # POST inválido -> 400 com erro claro
            req = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/analisar",
                data=json.dumps({"controle": {"n": 1, "media": 1, "desvio": 1},
                                 "tratamento": {"n": 5, "media": 1, "desvio": 1}}).encode(),
                headers={"Content-Type": "application/json"})
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req)
            self.assertEqual(ctx.exception.code, 400)
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/") as r:
                pagina = r.read().decode()
            self.assertIn("Experimentos de Infra", pagina)
            self.assertIn("A · CONTROLE", pagina)
            self.assertIn("B · TRATAMENTO", pagina)
            self.assertIn("plaquinha", pagina)
        finally:
            srv.shutdown()


if __name__ == "__main__":
    unittest.main()
