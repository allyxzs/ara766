# ARA 766 — Experimentos de Infra

![demo](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="logo ARA 766">

**Mudanças validadas como experimento: canteiro A contra canteiro B na mesma estufa — efeito, p, IC95, guardrails e uma decisão fundamentada antes de adotar qualquer mudança de infra.**

O ARA 766 recebe o resumo de um experimento A/B (controle x tratamento: `n`, média e desvio de cada grupo, mais guardrails) e calcula efeito absoluto e relativo, erro-padrão de Welch, `z`, p bilateral aproximado, IC95 do efeito, MDE (menor efeito detectável com 80% de poder), n necessário aproximado por grupo e os guardrails violados — fechando com a decisão: **adotar**, **rejeitar**, **continuar coletando** ou **parar** (guardrail violado). Só biblioteca padrão do Python, determinístico e 100% local.

![print da estufa de canteiros A/B](assets/print.png)

## Exemplo real (demo)

`./bin/ara766 demo` analisa `exemplo/experimento.json` (dados fictícios fixos, referência 2026-12-15 — novo TTL de cache, latência média em ms):

```text
Experimento: Novo TTL de cache (60s → 300s)
Hipótese: TTL maior reduz a latência média sem estourar erro nem CPU
Métrica: latência média ms (menor é melhor) · referência 2026-12-15
  A controle:   n=320 média=182,40 ms desvio=64,00
  B tratamento: n=310 média=164,20 ms desvio=58,50
Efeito: -18,20 ms (-9,98%) · erro-padrão (Welch) 4,88 · z=-3,73 · p=0.0001934
IC95 do efeito: [-27,77; -8,63] ms · MDE (80% de poder) 13,68 ms (7,50%) · n necessário aprox.: 179 por grupo
Guardrails:
  taxa de erro (%): 0,42 → 0,45 (+7,14%, limite 10,00%) [ok]
  CPU (%): 61,00 → 58,00 (-4,92%, limite 5,00%) [ok]
Decisão: ADOTAR
  - efeito na direção desejada (menor é melhor) e significativo (p = 0.0001934 < 0,05)
  - IC95 do efeito não cruza o zero
  - nenhum guardrail violado
```

Como a decisão é tomada, nesta ordem:

1. **parar** — algum guardrail variou (em módulo) mais que o seu `limiteVariacaoPct`;
2. **adotar** — efeito significativo (p < 0,05) na direção desejada (`menorMelhor` diz qual é);
3. **rejeitar** — efeito significativo na direção contrária;
4. **continuar coletando** — ainda não significativo; o relatório estima quantas observações por grupo seriam necessárias para detectar um efeito do tamanho observado.

![gráfico das médias com IC95](assets/grafico.svg)

## Formato do experimento (JSON)

```json
{
  "nome": "Novo TTL de cache (60s → 300s)",
  "hipotese": "TTL maior reduz a latência média sem estourar erro nem CPU",
  "metrica": "latência média",
  "unidade": "ms",
  "referencia": "2026-12-15",
  "menorMelhor": true,
  "controle":   {"n": 320, "media": 182.4, "desvio": 64.0},
  "tratamento": {"n": 310, "media": 164.2, "desvio": 58.5},
  "guardrails": [
    {"nome": "taxa de erro (%)", "controle": 0.42, "tratamento": 0.45, "limiteVariacaoPct": 10.0},
    {"nome": "CPU (%)", "controle": 61.0, "tratamento": 58.0, "limiteVariacaoPct": 5.0}
  ]
}
```

Entradas inválidas (`n < 2`, `desvio <= 0`, tipos errados, limite de guardrail negativo…) geram erro claro, sem relatório pela metade.

## Como rodar (CLI)

Requer Python 3.10+ (só biblioteca padrão).

```bash
./bin/ara766 demo                              # experimento determinístico de exemplo
./bin/ara766 analisar exemplo/experimento.json # analisa um experimento
cat experimento.json | ./bin/ara766 analisar   # ou pelo stdin
./bin/ara766 analisar --json experimento.json  # relatório em JSON (CI/scripts)
./bin/ara766 grafico assets/grafico.svg        # regenera o gráfico SVG (determinístico)
./bin/ara766 serve                             # interface web local
./bin/ara766 --version
```

## Interface web

`./bin/ara766 serve` abre a **estufa de mudas** em <http://127.0.0.1:7660>: os canteiros de terra A (controle) e B (tratamento) lado a lado sob os vidros, com plaquinhas de madeira etiquetando cada grupo, fileiras de mudinhas cuja altura acompanha o resultado, o regador entre os canteiros, a decisão com os motivos e os guardrails — e um campo para colar outro experimento em JSON e medir na hora.

API JSON (só localhost):

- `GET /api/health` → `{"ok":true,"agente":"ara766","porta":7660}`
- `GET /api/demo` → relatório da demo
- `POST /api/analisar` com `{"experimento":{...}}` ou o objeto do experimento direto → relatório completo

## Ressalva honesta

É uma **aproximação normal simples** (erro-padrão de Welch + quantis normais fixos 1,96 e 0,84; p bilateral via `math.erf`), pensada para decidir rápido a partir de resumos `n`/média/desvio. Ela **não substitui uma análise estatística completa**: não trata distribuições muito assimétricas, métricas de cauda (p95/p99), correlação entre observações, testes sequenciais/peeking, nem múltiplas comparações. Para decisões críticas, valide com os dados crus e o método adequado.

## Testes

```bash
make test    # python3 -m unittest discover -s tests -v
make check   # testes + gráfico byte a byte + demo + analisar o exemplo
```

## Privacidade

Tudo roda localmente: sem rede externa, sem CDN, sem telemetria e sem dependências. O servidor escuta só em `127.0.0.1:7660` e os números do seu experimento nunca saem da máquina.

## Licença

MIT © 2026 allyxzs. Família ARA 7xx — Engenharia & Qualidade.
