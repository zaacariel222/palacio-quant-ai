"""M9 missão 6: roda o laboratório de funding. Uso: python laboratorio.py <pasta_funding_fora_do_git> <BTCUSDT_1h.csv local>. Imprime e grava só agregados."""
import csv
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.evolucao import ev_fontes as F  # noqa: E402

pasta, csv_velas = Path(sys.argv[1]), Path(sys.argv[2])
a, b = json.loads((pasta / "funding_1.json").read_text()), json.loads((pasta / "funding_2.json").read_text())
ft = {x["fundingTime"]: float(x["fundingRate"]) for x in a + b}
funding = sorted((t, r) for t, r in ft.items() if t < F.CORTE_MS)
with csv_velas.open() as f:
    velas = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4])) for r in list(csv.reader(f))[1:]]
velas = [v for v in velas if v[0] < F.CORTE_MS and v[0] >= funding[0][0] - 40 * F.H]
lac = sum(1 for x, y in zip(velas, velas[1:]) if y[0] - x[0] != F.H)
linhas = F.montar(funding, velas)
res = F.avaliar(linhas)
res["qualidade"] = {"eventos_funding": len(funding), "primeiro": funding[0][0], "ultimo": funding[-1][0], "lacunas_em_velas": lac, "linhas_montadas": len(linhas)}
(RAIZ / "research/m9/fontes/RESULTADO_FUNDING.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
