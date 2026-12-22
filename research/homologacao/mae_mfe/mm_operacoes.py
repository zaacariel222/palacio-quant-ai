"""Constrói a tabela MAE/MFE das 429 operações (candles 1h LOCAIS via PALACIO_DADOS_REAIS) e valida as convenções.
Uso: PALACIO_DADOS_REAIS=<pasta> python mm_operacoes.py [saida.csv]    Sem rede. Corte duro >= 2026-12-16 (dados_locais)."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent))
import dados_locais as DL  # noqa: E402
import mm_core as C  # noqa: E402

COLUNAS = ["id", "ativo", "lado", "entrada_ts", "saida_ts", "preco_entrada", "preco_saida", "motivo_saida", "quantidade", "nocional_usd",
           "mae_pct", "mfe_pct", "mae_usd", "mfe_usd", "mae_pct_sem_ult_vela", "mfe_pct_sem_ult_vela",
           "resultado_bruto", "custos", "resultado_liquido", "resultado", "horas", "velas_na_posicao",
           "preco_equilibrio", "primeiro_fechamento_acima_custos_ts", "tem_fechamento_acima_custos", "max_fechamento_pct", "atr_pct_entrada", "completo"]


def carregar_ops():
    return json.loads(DL.OPERACOES.read_text("utf-8"))["operacoes"]


def ler_tolerante(ativo, base=None):
    """Como dados_locais.ler (mesmo corte >= 2026-12-16), mas tolera lacunas (há 1 em mar/2023, fora das operações); janela() exige continuidade."""
    base = Path(base) if base else DL.pasta()
    with (base / f"{ativo}_1h.csv").open() as f:
        rows = [(int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]), float(r[5])) for r in list(csv.reader(f))[1:]]
    return sorted(r for r in rows if r[0] < DL.CORTE_MS)


def indexar(base=None):
    return {a: ler_tolerante(a, base) for a in ("BTCUSDT", "ETHUSDT")}


def janela(velas_ativo, ms_ent, ms_sai):
    """Velas com início em [ms_ent, ms_sai). Retorna lista ou None se a base local não cobre (corte/ausência)."""
    pos = {v[0]: i for i, v in enumerate(velas_ativo)}
    if ms_ent not in pos:
        return None
    ini = pos[ms_ent]
    n = (ms_sai - ms_ent) // C.H
    if ms_sai - ms_ent <= 0 or ini + n > len(velas_ativo):
        return None
    w = velas_ativo[ini:ini + n]
    return w if w[-1][0] == ms_sai - C.H else None   # continuidade (sem lacuna) e sem corte no meio


def ms_to_iso(ms):
    from datetime import datetime, timezone
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M")


def linhas(base=None):
    ops, velas = carregar_ops(), indexar(base)
    out, jan = [], {}
    for i, o in enumerate(ops, 1):
        lado = "long"   # o registro 24-K só tem posições compradas (quantidade>0, resultado_bruto = q*(saída-entrada))
        te, ts_ = DL.ms(o["entrada"]), DL.ms(o["saida"])
        w = janela(velas[o["ativo"]], te, ts_)
        re, rs, q = o["preco_ref_entrada"], o["preco_ref_saida"], o["quantidade"]
        liq, bru, cus = C.liquido(q, re, rs, lado)
        be = C.preco_equilibrio(re, lado)
        r = {"id": i, "ativo": o["ativo"], "lado": lado, "entrada_ts": o["entrada"], "saida_ts": o["saida"], "preco_entrada": re, "preco_saida": rs,
             "motivo_saida": o["motivo_saida"], "quantidade": q, "nocional_usd": round(q * re, 4), "resultado_bruto": o["resultado_bruto"],
             "custos": round(o["taxa_entrada"] + o["taxa_saida"] + o["deslize_entrada"] + o["deslize_saida"], 4), "resultado_liquido": o["resultado_liquido"],
             "resultado": "ganhadora" if o["resultado_liquido"] > 0 else ("perdedora" if o["resultado_liquido"] < 0 else "zero"),
             "horas": o["duracao_h"], "preco_equilibrio": round(be, 4), "atr_pct_entrada": o["atr_pct"], "completo": w is not None}
        if w is None:
            r.update({k: "" for k in COLUNAS if k not in r})
            r["velas_na_posicao"] = 0
        else:
            hi, lo = [v[2] for v in w], [v[3] for v in w]
            mae, mfe = C.mae_mfe(lado, re, hi, lo)
            # limite inferior: última vela excluída, mas o preço de saída (nível registrado) entra como observação
            if len(w) > 1:
                mae2, mfe2 = C.mae_mfe(lado, re, hi[:-1] + [rs], lo[:-1] + [rs])
            else:
                mae2, mfe2 = C.mae_mfe(lado, re, [rs], [rs])
            k = C.primeiro_fechamento_acima(lado, be, [v[4] for v in w])
            r.update({"mae_pct": round(mae, 6), "mfe_pct": round(mfe, 6), "mae_usd": round(mae / 100 * q * re, 4), "mfe_usd": round(mfe / 100 * q * re, 4),
                      "mae_pct_sem_ult_vela": round(mae2, 6), "mfe_pct_sem_ult_vela": round(mfe2, 6), "velas_na_posicao": len(w),
                      "primeiro_fechamento_acima_custos_ts": "" if k is None else ms_to_iso(w[k][0] + C.H),  # instante do FECHAMENTO da vela
                      "tem_fechamento_acima_custos": k is not None, "max_fechamento_pct": round((max(v[4] for v in w) / re - 1) * 100, 6)})
            jan[i] = w
        out.append(r)
    return out, jan, ops


def validar_convencoes(ops, velas):
    """Testa contra os dados (não assume): (a) preco_ref_entrada == fechamento da vela T-1h; (b) preço de saída TREND == fechamento da vela S-1h;
    (c) alvo: máxima da janela >= preço de saída; stop: mínima da janela <= preço de saída; (d) líquido recomputado == registrado."""
    ve = {a: {v[0]: v for v in velas[a]} for a in velas}
    res = {"entrada_eq_fechamento_anterior": [0, 0], "saida_trend_eq_fechamento_ult_vela": [0, 0], "alvo_tocado_na_janela": [0, 0],
           "stop_tocado_na_janela": [0, 0], "liquido_recomputado_vs_registrado_max_abs": 0.0}
    for o in ops:
        te, ts_ = DL.ms(o["entrada"]), DL.ms(o["saida"])
        d = ve[o["ativo"]]
        if te - C.H in d:
            res["entrada_eq_fechamento_anterior"][1] += 1
            res["entrada_eq_fechamento_anterior"][0] += abs(d[te - C.H][4] - o["preco_ref_entrada"]) < 0.01
        w = janela(velas[o["ativo"]], te, ts_)
        liq, _, _ = C.liquido(o["quantidade"], o["preco_ref_entrada"], o["preco_ref_saida"])
        res["liquido_recomputado_vs_registrado_max_abs"] = max(res["liquido_recomputado_vs_registrado_max_abs"], abs(liq - o["resultado_liquido"]))
        if w is None:
            continue
        if o["motivo_saida"].startswith("TREND"):
            res["saida_trend_eq_fechamento_ult_vela"][1] += 1
            res["saida_trend_eq_fechamento_ult_vela"][0] += abs(w[-1][4] - o["preco_ref_saida"]) < 0.01
        elif o["motivo_saida"] == "alvo":
            res["alvo_tocado_na_janela"][1] += 1
            res["alvo_tocado_na_janela"][0] += max(v[2] for v in w) >= o["preco_ref_saida"] - 0.01
        elif o["motivo_saida"] == "stop":
            res["stop_tocado_na_janela"][1] += 1
            res["stop_tocado_na_janela"][0] += min(v[3] for v in w) <= o["preco_ref_saida"] + 0.01
    res["liquido_recomputado_vs_registrado_max_abs"] = round(res["liquido_recomputado_vs_registrado_max_abs"], 6)
    return res


def gravar_csv(rows, destino):
    with open(destino, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUNAS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    rows, jan, ops = linhas()
    destino = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "mm_operacoes.csv"
    gravar_csv(rows, destino)
    print(json.dumps(validar_convencoes(ops, indexar()), indent=1, ensure_ascii=False))
    print("completas:", sum(r["completo"] for r in rows), "de", len(rows), "->", destino)
