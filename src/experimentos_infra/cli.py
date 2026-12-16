import json
import sys

from .core import analisar_experimento, grafico_svg, relatorio_demo, resumo_texto
from .server import PORTA, servir

VERSAO = "1.0.0"
USO = f"""ARA 766 — Experimentos de Infra (estufa de canteiros A/B)
Mudanças validadas como experimento: efeito, p, IC95, guardrails e decisão.
Nada sai da máquina.

Uso:
  ara766 demo                       experimento determinístico de exemplo
  ara766 analisar [arquivo.json]    analisa um experimento (sem arquivo: stdin)
  ara766 analisar --json arq.json   relatório em JSON
  ara766 grafico [arquivo.svg]      gera o SVG das médias com IC95 (ou stdout)
  ara766 serve                      interface web em http://127.0.0.1:{PORTA}
  ara766 --version | --help
"""


def main(argv=None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("--help", "-h", "ajuda"):
        print(USO)
        return 0
    comando, resto = args[0], args[1:]
    try:
        if comando in ("--version", "-v"):
            print("ara766", VERSAO)
        elif comando == "demo":
            print(resumo_texto(relatorio_demo()), end="")
        elif comando == "grafico":
            if resto:
                with open(resto[0], "w", encoding="utf-8") as f:
                    f.write(grafico_svg())
            else:
                print(grafico_svg(), end="")
        elif comando == "serve":
            servir()
        elif comando == "analisar":
            json_out = "--json" in resto
            resto = [a for a in resto if a != "--json"]
            texto = (open(resto[0], encoding="utf-8").read()
                     if resto and resto[0] != "-" else sys.stdin.read())
            dados = json.loads(texto)
            exp = dados.get("experimento", dados) if isinstance(dados, dict) else dados
            rel = analisar_experimento(exp)
            if json_out:
                print(json.dumps(rel, ensure_ascii=False, indent=2))
            else:
                print(resumo_texto(rel), end="")
        else:
            print("comando desconhecido:", comando, file=sys.stderr)
            print(USO)
            return 1
    except (ValueError, TypeError, OSError) as e:
        print("erro:", e, file=sys.stderr)
        return 2
    return 0
