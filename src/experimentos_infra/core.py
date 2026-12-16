"""ARA 766 — Experimentos de Infra: mudanças validadas como experimento.

Recebe o resumo de um experimento A/B de infraestrutura (controle x
tratamento: n, média e desvio de cada grupo, mais guardrails) e devolve
efeito, erro-padrão de Welch, z, p bilateral aproximado (aproximação
normal via math.erf), IC95, MDE, n necessário aproximado e uma decisão
fundamentada: adotar, rejeitar, continuar coletando ou parar.
Tudo local/offline, só biblioteca padrão.
"""
from __future__ import annotations

import html
import math

# Quantis normais usados nas aproximações (fixos, documentados no README).
Z_95 = 1.959964          # bilateral, alfa = 0,05
Z_PODER_80 = 0.841621    # poder de 80%

EXPERIMENTO_DEMO = {
    "nome": "Novo TTL de cache (60s → 300s)",
    "hipotese": "TTL maior reduz a latência média sem estourar erro nem CPU",
    "metrica": "latência média",
    "unidade": "ms",
    "referencia": "2026-12-15",
    "menorMelhor": True,
    "controle": {"n": 320, "media": 182.4, "desvio": 64.0},
    "tratamento": {"n": 310, "media": 164.2, "desvio": 58.5},
    "guardrails": [
        {"nome": "taxa de erro (%)", "controle": 0.42, "tratamento": 0.45,
         "limiteVariacaoPct": 10.0},
        {"nome": "CPU (%)", "controle": 61.0, "tratamento": 58.0,
         "limiteVariacaoPct": 5.0},
    ],
}


def _numero(valor, campo: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ValueError(f"{campo} deve ser um número (recebido: {valor!r})")
    valor = float(valor)
    if not math.isfinite(valor):
        raise ValueError(f"{campo} deve ser finito (recebido: {valor!r})")
    return valor


def _texto(exp: dict, campo: str, padrao: str = "") -> str:
    valor = exp.get(campo, padrao)
    if not isinstance(valor, str):
        raise ValueError(f"{campo} deve ser texto (recebido: {valor!r})")
    return valor


def _grupo(exp: dict, campo: str) -> dict:
    grupo = exp.get(campo)
    if not isinstance(grupo, dict):
        raise ValueError(f"{campo} deve ser um objeto com n, media e desvio")
    n = grupo.get("n")
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError(f"{campo}.n deve ser um inteiro (recebido: {n!r})")
    if n < 2:
        raise ValueError(f"{campo}.n deve ser >= 2 para estimar o erro-padrão (recebido: {n})")
    if "media" not in grupo:
        raise ValueError(f"{campo}.media é obrigatório")
    if "desvio" not in grupo:
        raise ValueError(f"{campo}.desvio é obrigatório")
    media = _numero(grupo["media"], f"{campo}.media")
    desvio = _numero(grupo["desvio"], f"{campo}.desvio")
    if desvio <= 0:
        raise ValueError(f"{campo}.desvio deve ser > 0 (recebido: {desvio})")
    return {"n": n, "media": media, "desvio": desvio}


def _guardrails(exp: dict) -> list[dict]:
    brutos = exp.get("guardrails", [])
    if not isinstance(brutos, list):
        raise ValueError("guardrails deve ser uma lista")
    resultado = []
    for i, g in enumerate(brutos):
        if not isinstance(g, dict):
            raise ValueError(f"guardrails[{i}] deve ser um objeto")
        nome = g.get("nome")
        if not isinstance(nome, str) or not nome.strip():
            raise ValueError(f"guardrails[{i}].nome deve ser um texto não vazio")
        for campo in ("controle", "tratamento", "limiteVariacaoPct"):
            if campo not in g:
                raise ValueError(f"guardrails[{i}].{campo} é obrigatório")
        controle = _numero(g["controle"], f"guardrails[{i}].controle")
        tratamento = _numero(g["tratamento"], f"guardrails[{i}].tratamento")
        limite = _numero(g["limiteVariacaoPct"], f"guardrails[{i}].limiteVariacaoPct")
        if limite < 0:
            raise ValueError(f"guardrails[{i}].limiteVariacaoPct deve ser >= 0 (recebido: {limite})")
        if controle == 0:
            variacao = 0.0 if tratamento == 0 else None
        else:
            variacao = 100.0 * (tratamento - controle) / abs(controle)
        violado = variacao is None or abs(variacao) > limite
        resultado.append({
            "nome": nome,
            "controle": controle,
            "tratamento": tratamento,
            "limiteVariacaoPct": limite,
            "variacaoPct": None if variacao is None else round(variacao, 4),
            "violado": violado,
        })
    return resultado


def analisar_experimento(exp) -> dict:
    """Analisa um experimento A/B resumido e devolve o relatório completo."""
    if not isinstance(exp, dict):
        raise ValueError("experimento deve ser um objeto JSON")
    menor_melhor = exp.get("menorMelhor", False)
    if not isinstance(menor_melhor, bool):
        raise ValueError(f"menorMelhor deve ser true ou false (recebido: {menor_melhor!r})")
    controle = _grupo(exp, "controle")
    tratamento = _grupo(exp, "tratamento")
    guardrails = _guardrails(exp)

    efeito = tratamento["media"] - controle["media"]
    efeito_rel = (100.0 * efeito / abs(controle["media"])
                  if controle["media"] != 0 else None)
    # Erro-padrão de Welch (variâncias desiguais, sem pooling).
    erro_padrao = math.sqrt(controle["desvio"] ** 2 / controle["n"]
                            + tratamento["desvio"] ** 2 / tratamento["n"])
    z = efeito / erro_padrao
    # p bilateral pela aproximação normal: 2*(1-Phi(|z|)) = 1-erf(|z|/sqrt(2)).
    p_valor = 1.0 - math.erf(abs(z) / math.sqrt(2.0))
    margem = Z_95 * erro_padrao
    ic95 = {"inferior": efeito - margem, "superior": efeito + margem}
    # MDE: menor efeito detectável com alfa 5% bilateral e poder de 80%.
    mde = (Z_95 + Z_PODER_80) * erro_padrao
    mde_rel = (100.0 * mde / abs(controle["media"])
               if controle["media"] != 0 else None)
    # n por grupo (grupos iguais) para detectar o efeito observado.
    if efeito == 0:
        n_necessario = None
    else:
        n_necessario = math.ceil(
            (Z_95 + Z_PODER_80) ** 2
            * (controle["desvio"] ** 2 + tratamento["desvio"] ** 2)
            / efeito ** 2)

    violados = [g for g in guardrails if g["violado"]]
    significativo = p_valor < 0.05
    efeito_bom = efeito < 0 if menor_melhor else efeito > 0
    motivos: list[str] = []
    if violados:
        decisao = "parar"
        for g in violados:
            var = ("variação indefinida (controle zero)" if g["variacaoPct"] is None
                   else f"variação de {g['variacaoPct']:+.2f}%")
            motivos.append(
                f"guardrail '{g['nome']}' violado: {var}, "
                f"limite de {g['limiteVariacaoPct']:.2f}%")
        motivos.append("guardrail violado manda parar antes de qualquer adoção")
    elif significativo and efeito_bom:
        decisao = "adotar"
        motivos.append(
            f"efeito na direção desejada ({'menor é melhor' if menor_melhor else 'maior é melhor'}) "
            f"e significativo (p = {p_valor:.4g} < 0,05)")
        motivos.append("IC95 do efeito não cruza o zero")
        motivos.append("nenhum guardrail violado")
    elif significativo and not efeito_bom:
        decisao = "rejeitar"
        motivos.append(
            f"efeito significativo (p = {p_valor:.4g} < 0,05), mas na direção "
            f"contrária à desejada ({'menor é melhor' if menor_melhor else 'maior é melhor'})")
    else:
        decisao = "continuar coletando"
        motivos.append(
            f"efeito ainda não significativo (p = {p_valor:.4g} >= 0,05); "
            "o IC95 cruza o zero")
        if n_necessario is not None:
            motivos.append(
                f"para detectar um efeito deste tamanho seriam ~{n_necessario} "
                "observações por grupo (aprox., poder de 80%)")
        else:
            motivos.append("efeito observado é zero: não há tamanho de amostra "
                           "que o torne detectável")

    return {
        "nome": _texto(exp, "nome", "experimento sem nome"),
        "hipotese": _texto(exp, "hipotese"),
        "metrica": _texto(exp, "metrica", "métrica"),
        "unidade": _texto(exp, "unidade"),
        "referencia": _texto(exp, "referencia"),
        "menorMelhor": menor_melhor,
        "controle": controle,
        "tratamento": tratamento,
        "efeitoAbsoluto": round(efeito, 6),
        "efeitoRelativoPct": None if efeito_rel is None else round(efeito_rel, 4),
        "erroPadrao": round(erro_padrao, 6),
        "z": round(z, 6),
        "pValor": p_valor,
        "significativo": significativo,
        "ic95": {"inferior": round(ic95["inferior"], 6),
                 "superior": round(ic95["superior"], 6)},
        "mde": round(mde, 6),
        "mdeRelativoPct": None if mde_rel is None else round(mde_rel, 4),
        "nNecessarioPorGrupo": n_necessario,
        "guardrails": guardrails,
        "guardrailsViolados": [g["nome"] for g in violados],
        "decisao": decisao,
        "motivos": motivos,
    }


def relatorio_demo() -> dict:
    """Relatório da demo determinística (dados fictícios fixos)."""
    return analisar_experimento(EXPERIMENTO_DEMO)


def _fmt(valor, casas=2):
    if valor is None:
        return "—"
    return f"{valor:.{casas}f}".replace(".", ",")


def _fmt_sinal(valor, casas=2):
    if valor is None:
        return "—"
    return f"{valor:+.{casas}f}".replace(".", ",")


def resumo_texto(rel: dict) -> str:
    unidade = f" {rel['unidade']}" if rel["unidade"] else ""
    c, t = rel["controle"], rel["tratamento"]
    linhas = [
        f"Experimento: {rel['nome']}",
    ]
    if rel["hipotese"]:
        linhas.append(f"Hipótese: {rel['hipotese']}")
    linhas += [
        f"Métrica: {rel['metrica']}{unidade} "
        f"({'menor é melhor' if rel['menorMelhor'] else 'maior é melhor'})"
        + (f" · referência {rel['referencia']}" if rel["referencia"] else ""),
        f"  A controle:   n={c['n']} média={_fmt(c['media'])}{unidade} desvio={_fmt(c['desvio'])}",
        f"  B tratamento: n={t['n']} média={_fmt(t['media'])}{unidade} desvio={_fmt(t['desvio'])}",
        f"Efeito: {_fmt_sinal(rel['efeitoAbsoluto'])}{unidade} "
        f"({_fmt_sinal(rel['efeitoRelativoPct'])}%) · erro-padrão (Welch) "
        f"{_fmt(rel['erroPadrao'])} · z={_fmt(rel['z'])} · p={rel['pValor']:.4g}",
        f"IC95 do efeito: [{_fmt(rel['ic95']['inferior'])}; "
        f"{_fmt(rel['ic95']['superior'])}]{unidade} · MDE (80% de poder) "
        f"{_fmt(rel['mde'])}{unidade} ({_fmt(rel['mdeRelativoPct'])}%) · "
        f"n necessário aprox.: "
        f"{rel['nNecessarioPorGrupo'] if rel['nNecessarioPorGrupo'] is not None else '—'} por grupo",
    ]
    if rel["guardrails"]:
        linhas.append("Guardrails:")
        for g in rel["guardrails"]:
            estado = "VIOLADO" if g["violado"] else "ok"
            linhas.append(
                f"  {g['nome']}: {_fmt(g['controle'])} → {_fmt(g['tratamento'])} "
                f"({_fmt_sinal(g['variacaoPct'])}%, limite "
                f"{_fmt(g['limiteVariacaoPct'])}%) [{estado}]")
    linhas.append(f"Decisão: {rel['decisao'].upper()}")
    for motivo in rel["motivos"]:
        linhas.append(f"  - {motivo}")
    return "\n".join(linhas) + "\n"


def grafico_svg(exp=None) -> str:
    """SVG determinístico: médias de A e B com bigodes de IC95 da média."""
    rel = analisar_experimento(EXPERIMENTO_DEMO if exp is None else exp)
    c, t = rel["controle"], rel["tratamento"]
    unidade = rel["unidade"]
    # IC95 de cada média: média ± 1,96 * desvio/sqrt(n).
    ic_c = Z_95 * c["desvio"] / math.sqrt(c["n"])
    ic_t = Z_95 * t["desvio"] / math.sqrt(t["n"])
    topo = max(c["media"] + ic_c, t["media"] + ic_t)
    base_valor = min(0.0, c["media"] - ic_c, t["media"] - ic_t)
    amplitude = (topo - base_valor) or 1.0
    y_base, altura = 330.0, 230.0

    def y(valor):
        return y_base - (valor - base_valor) / amplitude * altura

    def barra(x, media, ic, cor, rotulo, n):
        y_media, y_topo, y_fundo = y(media), y(media + ic), y(media - ic)
        cx = x + 70
        return (
            f'<rect x="{x}" y="{y_media:.1f}" width="140" '
            f'height="{y_base - y_media:.1f}" fill="{cor}"/>'
            f'<line x1="{cx}" y1="{y_topo:.1f}" x2="{cx}" y2="{y_fundo:.1f}" '
            f'stroke="#3b2f2f" stroke-width="3"/>'
            f'<line x1="{cx - 26}" y1="{y_topo:.1f}" x2="{cx + 26}" y2="{y_topo:.1f}" '
            f'stroke="#3b2f2f" stroke-width="3"/>'
            f'<line x1="{cx - 26}" y1="{y_fundo:.1f}" x2="{cx + 26}" y2="{y_fundo:.1f}" '
            f'stroke="#3b2f2f" stroke-width="3"/>'
            f'<text x="{cx}" y="{y_topo - 12:.1f}" text-anchor="middle" '
            f'font-size="19" font-weight="bold" fill="#243b2a">'
            f'{media:.1f} {html.escape(unidade)}</text>'
            f'<text x="{cx}" y="{y_base + 28}" text-anchor="middle" '
            f'font-size="17" font-weight="bold" fill="#243b2a">{rotulo}</text>'
            f'<text x="{cx}" y="{y_base + 50}" text-anchor="middle" '
            f'font-size="14" fill="#5b6b5b">n = {n}</text>')

    efeito_txt = (f"efeito {rel['efeitoAbsoluto']:+.1f} {unidade} "
                  f"({rel['efeitoRelativoPct']:+.1f}%) · p = {rel['pValor']:.4g} · "
                  f"decisão: {rel['decisao']}")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="720" height="430" viewBox="0 0 720 430">
<rect width="720" height="430" fill="#f4f1e4"/>
<text x="360" y="42" text-anchor="middle" font-family="Verdana,sans-serif" font-size="22" font-weight="bold" fill="#243b2a">{html.escape(rel['nome'])}</text>
<text x="360" y="68" text-anchor="middle" font-family="Verdana,sans-serif" font-size="15" fill="#5b6b5b">{html.escape(rel['metrica'])} — média com bigodes de IC95</text>
<g font-family="Verdana,sans-serif">
{barra(150, c['media'], ic_c, '#b08968', 'A · controle', c['n'])}
{barra(430, t['media'], ic_t, '#4c956c', 'B · tratamento', t['n'])}
</g>
<line x1="90" y1="{y_base}" x2="630" y2="{y_base}" stroke="#6b4f35" stroke-width="4"/>
<text x="360" y="412" text-anchor="middle" font-family="Verdana,sans-serif" font-size="16" font-weight="bold" fill="#243b2a">{html.escape(efeito_txt)}</text>
</svg>
"""
