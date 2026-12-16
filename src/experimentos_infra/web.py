"""Estufa de mudas com canteiros A/B: o controle e o tratamento crescem
lado a lado em canteiros de terra etiquetados com plaquinhas de madeira;
a altura das mudinhas acompanha o resultado do experimento."""
import html
import json

from .core import EXPERIMENTO_DEMO, relatorio_demo

# Variação determinística de altura entre mudinhas do mesmo canteiro.
_VARIACAO = [0.82, 1.0, 0.9, 1.08, 0.86, 0.97, 0.92, 1.04, 0.88, 1.0, 0.84, 0.95]


def _alturas(rel: dict) -> tuple[float, float]:
    """Altura-base das mudinhas: o grupo melhor cresce mais alto."""
    rel_pct = abs(rel["efeitoRelativoPct"] or 0.0)
    diferenca = min(rel_pct, 50.0) / 100.0
    efeito_bom = rel["efeitoAbsoluto"] < 0 if rel["menorMelhor"] else rel["efeitoAbsoluto"] > 0
    alta, baixa = 76.0, 76.0 * (1.0 - diferenca)
    return (baixa, alta) if efeito_bom else (alta, baixa)


def _canteiro(letra: str, titulo: str, grupo: dict, unidade: str,
              altura_base: float, cor_folha: str) -> str:
    mudinhas = []
    for i, fator in enumerate(_VARIACAO):
        altura = round(altura_base * fator)
        mudinhas.append(
            f'<span class="mudinha" style="--h:{altura}px;--folha:{cor_folha}">'
            '<i class="folha esq"></i><i class="folha dir"></i></span>')
    fileira1 = "".join(mudinhas[:6])
    fileira2 = "".join(mudinhas[6:])
    return f"""
<section class="canteiro">
  <div class="plaquinha"><b>{letra} · {titulo}</b>
    <span>n={grupo['n']} · média {grupo['media']:.1f} {html.escape(unidade)}</span>
    <span>desvio {grupo['desvio']:.1f}</span></div>
  <div class="terra">
    <div class="fileira">{fileira1}</div>
    <div class="fileira funda">{fileira2}</div>
  </div>
  <div class="tabua"></div>
</section>"""


def pagina_html() -> str:
    rel = relatorio_demo()
    altura_a, altura_b = _alturas(rel)
    guardrails = "".join(
        f'<li class="{"violado" if g["violado"] else "ok"}">{html.escape(g["nome"])}: '
        f'{g["controle"]:g} → {g["tratamento"]:g} '
        f'({g["variacaoPct"]:+.1f}%, limite {g["limiteVariacaoPct"]:g}%) '
        f'{"✗ violado" if g["violado"] else "✓ ok"}</li>'
        for g in rel["guardrails"])
    motivos = "".join(f"<li>{html.escape(m)}</li>" for m in rel["motivos"])
    demo_json = html.escape(json.dumps(EXPERIMENTO_DEMO, ensure_ascii=False, indent=2))
    return f"""<!DOCTYPE html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ARA 766 — Experimentos de Infra</title><style>
*{{box-sizing:border-box}}
body{{margin:0;background:#dfe9d8;color:#243b2a;font-family:Georgia,'Times New Roman',serif}}
.estufa{{max-width:1040px;margin:0 auto;padding:22px 16px 40px}}
.vidros{{position:relative;border:6px solid #7a5c3e;border-radius:300px 300px 14px 14px;
 background:
  repeating-linear-gradient(90deg,transparent 0 118px,rgba(122,92,62,.55) 118px 124px),
  repeating-linear-gradient(0deg,transparent 0 92px,rgba(122,92,62,.35) 92px 97px),
  linear-gradient(180deg,#eaf4f0 0%,#f7f3df 62%,#e8dfc4 100%);
 padding:44px 34px 26px;box-shadow:inset 0 0 60px rgba(255,255,255,.65)}}
h1{{margin:0;text-align:center;font-size:33px;letter-spacing:.4px}}
.sub{{text-align:center;color:#5b6b5b;margin:6px 0 4px}}
.experimento{{text-align:center;font-style:italic;color:#6b4f35;margin:0 0 18px}}
.canteiros{{display:flex;gap:26px;flex-wrap:wrap;justify-content:center;align-items:flex-end}}
.canteiro{{flex:1 1 340px;max-width:440px}}
.plaquinha{{width:230px;margin:0 auto -8px;position:relative;z-index:3;text-align:center;
 background:linear-gradient(180deg,#c9a06c,#b08968);border:2px solid #7a5c3e;border-radius:4px;
 padding:7px 10px 9px;transform:rotate(-1.6deg);box-shadow:0 3px 5px rgba(59,47,47,.35);
 font-family:Verdana,sans-serif}}
.plaquinha b{{display:block;font-size:16px;letter-spacing:1px}}
.plaquinha span{{display:block;font-size:12.5px;color:#4a3826}}
.terra{{background:
  radial-gradient(circle at 18% 30%,#5d4230 0 7px,transparent 8px),
  radial-gradient(circle at 72% 62%,#5d4230 0 6px,transparent 7px),
  radial-gradient(circle at 44% 82%,#66482f 0 8px,transparent 9px),
  linear-gradient(180deg,#6f4e33,#543a26);
 border:3px solid #43301f;border-bottom:0;border-radius:10px 10px 0 0;
 padding:16px 14px 4px;min-height:158px;display:flex;flex-direction:column;justify-content:flex-end}}
.fileira{{display:flex;justify-content:space-around;align-items:flex-end}}
.fileira.funda{{opacity:.92;margin-top:2px}}
.mudinha{{position:relative;width:5px;height:var(--h);background:#3e7d4e;border-radius:3px}}
.folha{{position:absolute;top:-4px;width:20px;height:11px;background:var(--folha);
 border-radius:100% 4px 100% 4px}}
.folha.esq{{right:2px;transform:rotate(-28deg)}}
.folha.dir{{left:2px;transform:scaleX(-1) rotate(-28deg)}}
.tabua{{height:18px;background:repeating-linear-gradient(90deg,#8a6742 0 86px,#7a5c3e 86px 90px);
 border:3px solid #43301f;border-radius:0 0 8px 8px}}
.regador{{text-align:center;margin:14px 0 0}}
.decisao{{margin:20px auto 0;max-width:760px;background:#fffdf4;border:2px dashed #7a5c3e;
 border-radius:10px;padding:14px 22px}}
.decisao h2{{margin:0 0 6px;font-size:24px}}
.decisao h2 b{{color:#2f6b3c;text-transform:uppercase}}
.decisao p{{margin:4px 0;font-family:Verdana,sans-serif;font-size:14.5px}}
.decisao ul{{margin:6px 0;padding-left:20px;font-family:Verdana,sans-serif;font-size:14px}}
.guardrails li.ok{{color:#2f6b3c}}.guardrails li.violado{{color:#a33b2e;font-weight:bold}}
.plantar{{max-width:760px;margin:22px auto 0;background:#f4f1e4;border:2px solid #7a5c3e;
 border-radius:10px;padding:16px 22px}}
textarea{{width:100%;min-height:190px;background:#fffdf4;color:#243b2a;border:1px solid #b08968;
 font-family:monospace;font-size:13px;padding:10px;border-radius:6px}}
button{{background:#4c956c;color:#fff;border:2px solid #2f6b3c;padding:10px 24px;font-size:15px;
 border-radius:6px;cursor:pointer;font-family:Verdana,sans-serif}}
pre{{background:#243b2a;color:#e8f2df;padding:14px;border-radius:8px;overflow-x:auto;
 font-size:13px;white-space:pre-wrap}}
footer{{text-align:center;color:#5b6b5b;font-size:13px;margin-top:18px}}
</style></head><body><div class="estufa"><div class="vidros">
<h1>ARA 766 · Experimentos de Infra</h1>
<p class="sub">Mudanças validadas como experimento — canteiro A contra canteiro B, na mesma estufa.</p>
<p class="experimento">{html.escape(rel['nome'])} · {html.escape(rel['metrica'])} ({html.escape(rel['unidade'])}, {'menor é melhor' if rel['menorMelhor'] else 'maior é melhor'}) · referência {html.escape(rel['referencia'])}</p>
<div class="canteiros">
{_canteiro('A', 'CONTROLE', rel['controle'], rel['unidade'], altura_a, '#7fb069')}
{_canteiro('B', 'TRATAMENTO', rel['tratamento'], rel['unidade'], altura_b, '#2f9e44')}
</div>
<div class="regador" aria-hidden="true"><svg width="92" height="58" viewBox="0 0 92 58">
<path d="M30 22 h34 v26 a6 6 0 0 1 -6 6 h-22 a6 6 0 0 1 -6 -6 z" fill="#5b8e7d" stroke="#35604f" stroke-width="2.5"/>
<path d="M30 30 L8 16 l-4 7 26 14 z" fill="#5b8e7d" stroke="#35604f" stroke-width="2.5"/>
<circle cx="7" cy="14" r="6" fill="#7fb3a3" stroke="#35604f" stroke-width="2.5"/>
<path d="M64 26 q18 -14 22 2 q-8 10 -22 6" fill="none" stroke="#35604f" stroke-width="4"/>
<path d="M36 22 q11 -14 22 0" fill="none" stroke="#35604f" stroke-width="4"/>
<g stroke="#7fb3d5" stroke-width="2.4" stroke-linecap="round">
<line x1="2" y1="26" x2="-2" y2="34"/><line x1="9" y1="27" x2="7" y2="36"/><line x1="15" y1="26" x2="15" y2="35"/></g>
</svg></div>
<section class="decisao">
<h2>Decisão: <b>{html.escape(rel['decisao'])}</b></h2>
<p>Efeito {rel['efeitoAbsoluto']:+.1f} {html.escape(rel['unidade'])} ({rel['efeitoRelativoPct']:+.1f}%) ·
IC95 [{rel['ic95']['inferior']:.1f}; {rel['ic95']['superior']:.1f}] · z={rel['z']:.2f} · p={rel['pValor']:.4g} ·
MDE {rel['mde']:.1f} {html.escape(rel['unidade'])} · n necessário ≈ {rel['nNecessarioPorGrupo']} por grupo</p>
<ul>{motivos}</ul>
<p><b>Guardrails</b></p><ul class="guardrails">{guardrails}</ul>
</section>
<section class="plantar">
<h2>Plantar outro experimento</h2>
<p>Cole o JSON do experimento (a demo já vem preenchida — ajuste os números):</p>
<textarea id="exp">{demo_json}</textarea>
<p><button id="btn">Medir as mudinhas</button></p>
<pre id="saida">O relatório aparece aqui.</pre>
</section>
</div>
<footer>ARA 766 · porta 7660 · só 127.0.0.1, nenhum dado sai da máquina</footer></div>
<script>
document.getElementById('btn').onclick=async()=>{{
 const saida=document.getElementById('saida');
 let exp;
 try{{exp=JSON.parse(document.getElementById('exp').value);}}
 catch(e){{saida.textContent='JSON inválido: '+e.message;return;}}
 const r=await fetch('/api/analisar',{{method:'POST',headers:{{'Content-Type':'application/json'}},
  body:JSON.stringify({{experimento:exp}})}});
 const d=await r.json();
 if(!r.ok){{saida.textContent='Erro: '+(d.erro||r.status);return;}}
 saida.textContent='Decisão: '+d.decisao.toUpperCase()+'\\n'+
  'efeito '+d.efeitoAbsoluto+' '+d.unidade+' ('+d.efeitoRelativoPct+'%) · IC95 ['+
  d.ic95.inferior+'; '+d.ic95.superior+'] · z='+d.z+' · p='+d.pValor+'\\n'+
  'MDE '+d.mde+' '+d.unidade+' · n necessário ≈ '+d.nNecessarioPorGrupo+' por grupo\\n'+
  d.motivos.map(m=>'- '+m).join('\\n');
}};
</script></body></html>"""
