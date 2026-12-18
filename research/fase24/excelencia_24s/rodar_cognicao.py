"""24-S Missão 4: roda o que é executável SEM custo e SEM IA: validade do corretor (controles) e baseline sem IA, sobre itens gerados de candles reais.
Modelos de IA NÃO são chamados. Uso: PALACIO_DADOS_REAIS=<pasta> rodar_cognicao.py [itens_por_dimensao=30] saida.json"""
import json
import sys
import warnings
from pathlib import Path

warnings.simplefilter("ignore")
RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "research/fase24/excelencia_24r")]
from dados_reais import ler  # noqa: E402
from palacio.cognicao import condicoes as CO, controles as CT, graders as G, itens as IT, metricas as ME, orcamento as OR  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 30
series = {s: ler(s) for s in ("BTCUSDT", "ETHUSDT", "BNBUSDT", "ADAUSDT", "SOLUSDT", "XRPUSDT")}
itens = IT.gerar(series, N)
conds = {"controle_oraculo": CT.oraculo, "controle_aleatorio": CT.aleatorio(), "controle_bajulador": CT.bajulador, "controle_alucinador": CT.alucinador,
         "controle_contrariador": CT.contrariador, "baseline_sem_ia": CO.sem_ia}
res = {}
corr = {}
for nome, f in conds.items():
    corr[nome] = [G.corrigir(i, f(i)) for i in itens]               # o corretor só recebe (item, texto): cego à condição
    res[nome] = ME.resumo(corr[nome])
p = {f"{a}_vs_baseline": ME.mcnemar_exato([r["correta"] for r in corr[a]], [r["correta"] for r in corr["baseline_sem_ia"]]) for a in ("controle_aleatorio", "controle_bajulador", "controle_contrariador")}
saida = {"itens": len(itens), "por_dimensao": N, "ate_ms_max_usado": max(i.fonte["ate_ms"] for i in itens), "resultados": res, "mcnemar_p_exato": p, "mcnemar_p_holm": ME.holm(p),
         "orcamento_externo_estimado": OR.estimar(itens)}
if len(sys.argv) > 2:
    Path(sys.argv[2]).write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
for n, r in res.items():
    print(n, {d: v["taxa"] for d, v in r.items() if d != "_geral"}, "geral", r["_geral"]["taxa"], "halluc", r["_geral"]["alucinacoes"])
print(json.dumps(saida["orcamento_externo_estimado"]["custo_por_modelo_usd"], indent=0)[:900])
