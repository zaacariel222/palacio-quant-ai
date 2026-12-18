"""24-S, Missão 1 — correção EXPERIMENTAL do registro de oportunidades (a produção NÃO é alterada).

Causa raiz medida na VPS (somente leitura): o cron `palacio-oportunidades` roda a cada hora (minuto :20) e `registrar_oportunidades` reavalia TODAS as
reuniões desde a ativação, tentando `INSERT` de cada (reunião, horizonte). A idempotência era feita por exceção: o `UNIQUE(meeting_id, horizonte_h)` rejeita
a linha repetida e o `except Exception: pass` engole o erro. Resultado: a cada hora, tantos ERROS no log do PostgreSQL quantas linhas já existem
(188 → 280 por hora em 24 h = 5.424), cada tentativa consome um valor da sequência (id máximo 10.140 para 284 linhas), e QUALQUER outro erro
(conexão, tipo, coluna) é engolido como se fosse "já registrada".

Esta versão: (1) lê as chaves já registradas numa consulta só; (2) pula as repetidas sem tocar no banco; (3) usa `ON CONFLICT DO NOTHING` como rede de segurança
(corrida entre dois processos); (4) NÃO engole erros inesperados. Semântica de escolha de direção/horizonte/preço idêntica (reutiliza as funções da produção)."""
import json
from datetime import datetime, timezone

from palacio import desempenho_ia as D


def registrar_oportunidades_s(svc, now: datetime | None = None, desde: str = D.ATIVACAO_IA) -> int:
    now = D._agora(now)
    db = svc.store.db
    db.migrate(D.TABELA_OPORTUNIDADES)
    existentes = {(m, int(h)) for m, h in db.execute("SELECT meeting_id, horizonte_h FROM oportunidades")}
    n = 0
    for m in D._reunioes(svc, desde):
        if m.get("source") == "sombra" or m.get("fill"):
            continue
        acao = m["decision"]["action"]
        if acao in ("BUY", "SELL") and m.get("risk_approved") is False:
            direcao, origem, votos = acao, "veto_do_risco", D._direcao(m)[1]
        elif acao == "WAIT" and m.get("tipo_wait") not in ("falha_tecnica",):
            direcao, votos = D._direcao(m)
            origem = "wait_do_conselho" if m.get("tipo_wait") == "decisao_do_conselho" else f"wait_{m.get('tipo_wait')}"
        else:
            continue
        if not direcao:
            continue
        faltam = [h for h in D.HORIZONTES_H if (m["id"], h) not in existentes]
        if not faltam:
            continue                                                    # já registrada: nenhuma ida ao banco
        t_ms = int(D._iso(m["at"]).timestamp() * 1000)
        p = D._preco_fechado(db, m["symbol"], m.get("interval", "1h"), t_ms)
        if not p:
            continue
        for h in faltam:
            retro = now.timestamp() * 1000 >= p[0] + h * D.H_MS
            hip = (f"{'comprar' if direcao == 'BUY' else 'ficar fora / vender'} {m['symbol']} a {p[1]} "
                   f"(fechamento até {datetime.fromtimestamp(p[0] / 1000, timezone.utc):%d/%m %H:%M} UTC); "
                   f"horizonte {h} h; custo ida e volta {D.CUSTO_IDA_E_VOLTA_PCT}%")
            linhas = db.execute("INSERT INTO oportunidades(meeting_id, symbol, horizonte_h, origem, direcao, hipotese, votos, "
                                "entrada_ms, preco_entrada, custo_pct, registrado_em, retroativo) VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
                                "ON CONFLICT(meeting_id, horizonte_h) DO NOTHING RETURNING id",
                                (m["id"], m["symbol"], h, origem, direcao, hip, json.dumps(votos), p[0], p[1],
                                 D.CUSTO_IDA_E_VOLTA_PCT, now.isoformat(), int(retro)))
            existentes.add((m["id"], h))
            n += bool(linhas)
    return n
