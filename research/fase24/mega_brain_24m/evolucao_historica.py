"""Fase 24-M: compara cada agente v1 x v2 (endurecido) em dados HISTÓRICOS LIMPOS e nos cenários adversos.

    python evolucao_historica.py PASTA_DADOS_1H SAIDA.json

Dados limpos = velas públicas da Binance (01/03/2025–14/12/2026), amostra a cada 18 h. Exige divergência ZERO:
um endurecimento que mude uma resposta com dado bom bloquearia entradas por engano.
"""
import json
import sys
import warnings
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

warnings.filterwarnings("ignore")
RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from comparar_abcd import ATIVOS, H, JANELA, ler  # noqa: E402

from palacio.mega_brain import agentes_robustos as R  # noqa: E402
from palacio.mega_brain import centro_treinamento as T  # noqa: E402
from palacio.mega_brain import evolucao as E  # noqa: E402
from palacio.orchestrator.analysts import Context  # noqa: E402
from palacio.risk.engine import Portfolio  # noqa: E402
from palacio.risk.limits import load_limits  # noqa: E402
from palacio.schemas import Quote  # noqa: E402

if __name__ == "__main__":
    dados = ler(Path(sys.argv[1]))
    limites = load_limits(RAIZ / "config" / "risk_limits.yaml")
    t0 = int(datetime(2025, 3, 1, tzinfo=timezone.utc).timestamp() * 1000)
    t1 = int(datetime(2026, 12, 14, 23, tzinfo=timezone.utc).timestamp() * 1000)
    idx = {s: {c.open_time: i for i, c in enumerate(v)} for s, v in dados.items()}
    horas = [t for t in sorted(set(idx[ATIVOS[0]]) & set(idx[ATIVOS[1]])) if t0 <= t <= t1][::18]
    amostra = []
    for t in horas:
        agora = datetime.fromtimestamp((t + H) / 1000, timezone.utc) + timedelta(seconds=5)
        for s in ATIVOS:
            i = idx[s][t]
            j = dados[s][max(0, i - JANELA + 1):i + 1]
            q = {x: Quote(symbol=x, price=Decimal(str(dados[x][idx[x][t]].close)), volatility_pct=Decimal("1"),
                          observed_at=agora - timedelta(seconds=5), source="historico") for x in ATIVOS}
            amostra.append(Context(symbol=s, interval="1h", candles=j, quotes=q, source="historico", now=agora,
                                   portfolio=Portfolio(cash=Decimal("10000"), peak_equity=Decimal("10000")), limits=limites))
    v2 = R.funcoes_v2()
    saida = {"amostra": f"{len(amostra)} instantes (BTC e ETH, a cada 18 h)", "agentes": {}}
    for nome, nova in v2.items():
        saida["agentes"][nome] = E.comparar(nome, T.FUNCOES[nome], nova, amostra if nome not in ("ORACLE", "PULSE", "LEVIATHAN", "MACRO") else [])
        r = saida["agentes"][nome]
        print(nome, r["veredito"], r["ok_antes"], "->", r["ok_depois"], "divergências", r["divergencias_em_dados_limpos"], flush=True)
    Path(sys.argv[2]).write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
