"""M9 missão 3: reproduz o diagnóstico a partir de research/m9/bateria_real_agregada.json. Uso: python research/m9/diagnosticar.py (sem rede, sem API)."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.evolucao import ev_professor as P  # noqa: E402

d = P.diagnosticar(P.carregar(RAIZ / "research/m9/bateria_real_agregada.json"))
d["deficiencia_principal"] = P.deficiencia_principal(d)
(RAIZ / "research/m9/RESULTADO_DIAGNOSTICO.json").write_text(json.dumps(d, ensure_ascii=False, indent=1, default=list), encoding="utf-8")
for k, v in d["hipoteses"].items():
    print(v["veredito"], "|", k, "| dif", v["dif"], "p_holm", v["p_holm"])
