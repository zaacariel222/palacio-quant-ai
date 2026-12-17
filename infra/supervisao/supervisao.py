"""Fase 24-K, item 3: supervisão com alertas pelo Telegram já configurado (sem serviço novo).

Roda no host a cada 5 minutos (palacio-supervisao.timer). Só lê dados: banco por psql, arquivos de estado e systemd.
Complementa o monitor existente (infra/alertas.sh): os problemas dele são repassados, e não verificados de novo.
Avisa só quando o conjunto de problemas MUDA (problema novo ou resolvido), como o alertas.sh. Não executa nenhuma
ação corretiva, não para nem retoma o sistema e não envia ordens.

Uso: python3 supervisao.py [--sem-envio] [--teste TEXTO]
"""
from __future__ import annotations

import glob
import re
import json
import os
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

PG = "palacio-quant-ai-postgres-1"
BOT = "palacio-quant-ai-telegram-1"
AQUI = Path(__file__).resolve().parent
SAIDA = Path(os.environ.get("PALACIO_SUPERVISAO_SAIDA", "/var/lib/palacio-24k/supervisao"))
VPS_VENCE = date(2027, 1, 14)              # confirmar no painel; atualizar aqui depois da renovação
LIMITES = {"posicao_pct": 10.0, "total_pct": 30.0, "ia_dia": 0.50, "ia_mes": 5.00}   # config/risk_limits.yaml e orçamento
INICIO_TESTE = "2026-12-16"
H = 3600


def sql(consulta: str) -> list[list[str]]:
    r = subprocess.run(["docker", "exec", "-i", PG, "sh", "-c",
                        'psql -X -q -tA -F "|" -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'],
                       input=consulta, capture_output=True, text=True, timeout=60)
    if r.returncode:
        raise RuntimeError("consulta falhou")
    return [x.split("|") for x in r.stdout.splitlines() if x.strip()]


def _idade_h(arq: str) -> float:
    return (time.time() - os.stat(arq).st_mtime) / H


def verificar(agora: datetime | None = None) -> dict[str, str]:
    agora = agora or datetime.now(timezone.utc)
    p: dict[str, str] = {}

    # 0) monitor existente: repassa os problemas dele
    est = "/var/lib/palacio-monitor/estado.json"
    try:
        if _idade_h(est) > 0.25:
            p["monitor"] = f"monitor de alertas parado (estado.json com {_idade_h(est):.1f} h)"
        for t in (json.load(open(est, encoding="utf-8")).get("problemas", [])):
            p[f"monitor:{re.sub(r'[0-9.,]+', '#', t)[:50]}"] = t
    except OSError:
        p["monitor"] = "monitor de alertas sem estado.json"

    # 1) integridade diária
    arqs = sorted(glob.glob("/var/lib/palacio-v4/integridade/20*.json"))
    if not arqs:
        p["integridade"] = "verificação de integridade sem resultado"
    else:
        ult = json.load(open(arqs[-1], encoding="utf-8"))
        if not ult.get("ok"):
            p["integridade"] = f"FALHA de integridade em {Path(arqs[-1]).stem}"
        if _idade_h(arqs[-1]) > 26:
            p["integridade_atrasada"] = f"verificação de integridade sem rodar há {_idade_h(arqs[-1]):.0f} h"

    # 2) serviços: unidades do systemd do projeto
    r = subprocess.run(["systemctl", "list-units", "--failed", "--plain", "--no-legend", "palacio-*"],
                       capture_output=True, text=True)
    for linha in r.stdout.splitlines():
        if linha.strip():
            nome = linha.split()[0]
            p[f"systemd:{nome}"] = f"rotina com falha: {nome}"

    try:
        # 3) dados atrasados (velas da produção)
        for s, mx in sql("SELECT symbol, max(open_time) FROM candles WHERE interval='1h' GROUP BY 1"):
            atraso = agora.timestamp() - (int(mx) / 1000 + H)
            if atraso > 2 * H:
                p[f"dados:{s}"] = f"dados atrasados: última vela fechada de {s} há {atraso / H:.1f} h"

        # 4) ordens duplicadas
        dup = sql(f"SELECT count(*) FROM (SELECT decision_id FROM fills WHERE created_at >= '{INICIO_TESTE}' "
                  "GROUP BY decision_id HAVING count(*) > 1) x")[0][0]
        rapidas = sql(f"SELECT count(*) FROM fills a JOIN fills b ON a.symbol=b.symbol AND a.side='BUY' AND b.side='BUY' "
                      f"AND a.id < b.id AND b.created_at::timestamptz - a.created_at::timestamptz < interval '1 hour' "
                      f"WHERE a.created_at >= '{INICIO_TESTE}'")[0][0]
        if int(dup) or int(rapidas):
            p["duplicadas"] = f"possível ordem duplicada: {dup} decisão(ões) com mais de uma execução; {rapidas} compra(s) repetida(s) em 1 h"

        # 5) divergência contábil e parada
        rec = sql(f"SELECT count(*) FROM audit WHERE event='reconciliation_failed' AND created_at >= '{INICIO_TESTE}'")[0][0]
        if int(rec):
            p["contabil"] = f"divergência contábil: {rec} falha(s) de reconciliação desde {INICIO_TESTE}"
        halt = sql("SELECT value FROM state WHERE key='halt'")
        if halt and json.loads(halt[0][0]) is True:
            p["parada"] = "parada de emergência ATIVA"

        # 6) exposição (carteira simulada oficial, preço da última vela)
        b = sql("SELECT value FROM state WHERE key='broker'")
        if b:
            port = json.loads(b[0][0])["portfolio"]
            precos = {s: float(c) for s, c in sql(
                "SELECT DISTINCT ON (symbol) symbol, close FROM candles WHERE interval='1h' ORDER BY symbol, open_time DESC")}
            pos = {s: float(q) * precos.get(s, 0.0) for s, q in port.get("positions", {}).items()}
            total = float(port["cash"]) + sum(pos.values())
            for s, v in pos.items():
                if total and v / total * 100 > LIMITES["posicao_pct"] + 0.5:
                    p[f"exposicao:{s}"] = f"exposição de {s} em {v / total * 100:.1f}% (limite {LIMITES['posicao_pct']}%)"
            if total and sum(pos.values()) / total * 100 > LIMITES["total_pct"] + 0.5:
                p["exposicao_total"] = f"exposição total em {sum(pos.values()) / total * 100:.1f}% (limite {LIMITES['total_pct']}%)"

        # 7) falhas de execução e do ciclo
        desde = (agora - timedelta(hours=3)).isoformat()
        erros = sql(f"SELECT count(*) FROM audit WHERE event IN ('cycle_error','cycle_failed_hour') AND created_at >= '{desde}'")[0][0]
        if int(erros):
            p["ciclo"] = f"falha de execução do ciclo: {erros} erro(s) nas últimas 3 h"
        desde6 = (agora - timedelta(hours=6)).isoformat()
        tec = sql(f"SELECT count(*) FROM audit WHERE event='meeting' AND created_at >= '{desde6}' "
                  "AND payload::jsonb->>'tipo_wait' = 'falha_tecnica'")[0][0]
        if int(tec) >= 3:
            p["falha_tecnica"] = f"{tec} reuniões com falha técnica nas últimas 6 h"

        # 8) consumo: orçamento de IA (alerta a 80%)
        hoje, mes = agora.date().isoformat(), agora.date().replace(day=1).isoformat()
        dia_usd, mes_usd = sql(f"SELECT coalesce(sum(cost_usd) FILTER (WHERE day = '{hoje}'),0), "
                               f"coalesce(sum(cost_usd) FILTER (WHERE day >= '{mes}'),0) FROM ai_calls")[0]
        if float(dia_usd) >= 0.8 * LIMITES["ia_dia"]:
            p["ia_dia"] = f"custo de IA hoje US$ {float(dia_usd):.2f} (limite US$ {LIMITES['ia_dia']:.2f})"
        if float(mes_usd) >= 0.8 * LIMITES["ia_mes"]:
            p["ia_mes"] = f"custo de IA no mês US$ {float(mes_usd):.2f} (limite US$ {LIMITES['ia_mes']:.2f})"
    except Exception as exc:  # noqa: BLE001
        p["banco"] = f"supervisão não conseguiu ler o banco ({type(exc).__name__})"

    # 8b) consumo: carga do processador (o disco e a memória já estão no alertas.sh)
    carga15 = os.getloadavg()[2]
    if carga15 > 2 * (os.cpu_count() or 1):
        p["carga"] = f"carga alta do processador: {carga15:.1f} (15 min)"

    # 9) vencimento da VPS
    dias = (VPS_VENCE - agora.date()).days
    for marco in (1, 3, 7, 14):
        if dias <= marco:
            p["vps"] = f"VPS vence em {dias} dia(s) ({VPS_VENCE:%d/%m/%Y}); renovar no painel"
            break

    # 10) sombra do núcleo (Fase 24-K)
    reg = Path("/var/lib/palacio-24k/sombra_nucleo/estado/registro.jsonl")
    if reg.exists() and agora < datetime(2027, 1, 18, tzinfo=timezone.utc):
        if _idade_h(str(reg)) > 2.5:
            p["sombra"] = f"sombra do núcleo sem ciclo há {_idade_h(str(reg)):.1f} h"
        with reg.open("rb") as f:
            f.seek(max(0, reg.stat().st_size - 1_048_576))
            ult = json.loads(f.read().decode("utf-8", errors="replace").strip().splitlines()[-1])
        if ult.get("tipo") == "falha":
            p["sombra_falha"] = f"sombra do núcleo com falha: {ult.get('motivo')}"
    cmp_ = Path("/var/lib/palacio-24k/sombra_nucleo/comparacao/ultimo.json")
    if cmp_.exists():
        d = json.load(cmp_.open(encoding="utf-8"))
        if d.get("defeitos_de_implementacao"):
            p["sombra_defeito"] = f"sombra: {d['defeitos_de_implementacao']} divergência(s) por DEFEITO de implementação"
    return p


def enviar(texto: str) -> str:
    r = subprocess.run(["docker", "exec", "-i", "-e", f"PALACIO_ALERTA_TEXTO={texto}", BOT, "python", "-"],
                       stdin=open(AQUI / "enviar_telegram.py", "rb"), capture_output=True, timeout=60)
    return r.stdout.decode(errors="replace").strip()[:40] or f"erro:codigo{r.returncode}"


def main(argv: list[str]) -> int:
    SAIDA.mkdir(parents=True, exist_ok=True)
    log = SAIDA / "alertas.log"
    if "--teste" in argv:
        res = enviar(argv[argv.index("--teste") + 1])
        with log.open("a", encoding="utf-8") as f:
            f.write(f"{datetime.now(timezone.utc).isoformat(timespec='seconds')} teste -> {res}\n")
        print(res)
        return 0 if res == "enviado" else 1
    agora = datetime.now(timezone.utc)
    problemas = verificar(agora)
    anterior_arq = SAIDA / "ativos.json"
    anterior = json.loads(anterior_arq.read_text(encoding="utf-8")) if anterior_arq.exists() else {}
    novos = {k: v for k, v in problemas.items() if k not in anterior}      # por chave: números que mudam não repetem o aviso
    resolvidos = [v for k, v in anterior.items() if k not in problemas]
    msg = []
    if novos:
        msg.append("⚠️ Supervisão Palácio — problema(s) novo(s):\n" + "\n".join(f"• {v}" for v in novos.values()))
    if resolvidos:
        msg.append("✅ Resolvido(s):\n" + "\n".join(f"• {v}" for v in resolvidos))
    estado = {"em": agora.isoformat(timespec="seconds"), "problemas": problemas}
    (SAIDA / "estado.json").write_text(json.dumps(estado, ensure_ascii=False, indent=1), encoding="utf-8")
    if msg:
        res = "nao_enviado" if "--sem-envio" in argv else enviar("\n\n".join(msg))
        with log.open("a", encoding="utf-8") as f:
            f.write(f"{agora.isoformat(timespec='seconds')} {res} {json.dumps(list(novos) + ['resolvido:' + r[:30] for r in resolvidos], ensure_ascii=False)}\n")
        if res == "enviado" or "--sem-envio" in argv:
            anterior_arq.write_text(json.dumps(problemas, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
