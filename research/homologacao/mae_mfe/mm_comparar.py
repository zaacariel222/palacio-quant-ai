"""Compara, coluna a coluna, o CSV MAE/MFE do gestor com o recomputado aqui (mm_operacoes.csv).
Uso: python mm_comparar.py --csv <gestor.csv> [--ref mm_operacoes.csv] [--map '{"coluna_gestor":"coluna_aqui"}'] [--saida rel.json]
Junção: por 'id' se ambos tiverem; senão por (ativo, entrada_ts). Colunas reconhecidas por apelidos (ALIASES) ou --map.
Tolerâncias (declaradas): pct 0,0051 p.p. (CSV arredondado a 2 casas) | usd 0,011 | preço 0,011 | datas/flags/texto: exatos.
Se o gestor usar MAE positivo (magnitude), compara |x| e marca SINAL_DIFERENTE. Coluna ausente -> AUSENTE (nunca assume OK)."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
TOL = {"pct": 0.0051, "usd": 0.011, "preco": 0.011}
TIPOS = {"mae_pct": "pct", "mfe_pct": "pct", "mae_usd": "usd", "mfe_usd": "usd", "preco_entrada": "preco", "preco_saida": "preco", "resultado_bruto": "usd",
         "custos": "usd", "resultado_liquido": "usd", "horas": "pct", "preco_equilibrio": "preco", "entrada_ts": "txt", "saida_ts": "txt", "ativo": "txt",
         "tem_fechamento_acima_custos": "bool", "primeiro_fechamento_acima_custos_ts": "txt", "resultado": "txt"}
ALIASES = {"mae_pct": ["mae", "mae_%", "mae_percent", "mae_pct"], "mfe_pct": ["mfe", "mfe_%", "mfe_percent", "mfe_pct"], "mae_usd": ["mae_usd", "mae_$", "mae_usdt"],
           "mfe_usd": ["mfe_usd", "mfe_$", "mfe_usdt"], "preco_entrada": ["preco_entrada", "entry_price", "preco_ref_entrada", "entrada_preco"],
           "preco_saida": ["preco_saida", "exit_price", "preco_ref_saida", "saida_preco"], "resultado_bruto": ["resultado_bruto", "bruto", "gross_pnl"],
           "custos": ["custos", "custo_total", "costs"], "resultado_liquido": ["resultado_liquido", "liquido", "net_pnl", "pnl_liquido"],
           "entrada_ts": ["entrada_ts", "entrada", "entry_time", "entry_ts"], "saida_ts": ["saida_ts", "saida", "exit_time", "exit_ts"], "ativo": ["ativo", "symbol", "asset"],
           "horas": ["horas", "duracao_h", "duration_h"], "preco_equilibrio": ["preco_equilibrio", "breakeven", "breakeven_price"],
           "tem_fechamento_acima_custos": ["tem_fechamento_acima_custos", "fechamento_acima_custos", "close_above_costs", "acima_custos"],
           "primeiro_fechamento_acima_custos_ts": ["primeiro_fechamento_acima_custos_ts", "primeiro_fechamento_acima_custos"], "resultado": ["resultado", "result", "classe"], "id": ["id", "n", "op_id"]}


def ler(p):
    with open(p, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def booleano(v):
    return str(v).strip().lower() in ("1", "true", "sim", "yes", "t", "verdadeiro")


def numero(v):
    return float(str(v).strip().replace(",", ".").replace("%", ""))


def chave(r, usa_id):
    return r["id"] if usa_id else (r["ativo"], r["entrada_ts"][:16].replace(" ", "T"))


def mapear(cabecalho, mapa_usuario):
    m = {}
    low = {c.strip().lower(): c for c in cabecalho}
    for dest, als in ALIASES.items():
        for a in als:
            if a.lower() in low:
                m[dest] = low[a.lower()]
                break
    for orig, dest in (mapa_usuario or {}).items():
        m[dest] = orig
    return m


def comparar(gestor, ref, mapa_usuario=None):
    if not gestor:
        return {"erro": "CSV do gestor vazio"}
    m = mapear(list(gestor[0].keys()), mapa_usuario)
    usa_id = "id" in m
    g2 = [{**{d: r[o] for d, o in m.items()}} for r in gestor]
    if not usa_id and not {"ativo", "entrada_ts"} <= m.keys():
        return {"erro": "sem coluna id nem (ativo, entrada): use --map", "colunas_gestor": list(gestor[0].keys())}
    idx = {chave(r, usa_id): r for r in ref}
    rel = {"linhas_gestor": len(gestor), "linhas_ref": len(ref), "colunas_reconhecidas": m, "colunas": {}}
    pares = [(r, idx[chave(r, usa_id)]) for r in g2 if chave(r, usa_id) in idx]
    rel["linhas_pareadas"] = len(pares)
    rel["linhas_do_gestor_sem_par"] = len(g2) - len(pares)
    for col, tipo in TIPOS.items():
        if col not in m:
            rel["colunas"][col] = {"status": "AUSENTE_NO_CSV_DO_GESTOR"}
            continue
        dif, maxd, sinal, vazias = 0, 0.0, 0, 0
        for g, r in pares:
            a, b = g.get(col, ""), r.get(col, "")
            if str(b) == "":
                vazias += 1          # a referência local não tem o valor (op sem candles): não comparável
                continue
            if tipo == "bool":
                dif += booleano(a) != booleano(b)
            elif tipo == "txt":
                dif += str(a).strip().replace(" ", "T")[:16] != str(b).strip()[:16]
            else:
                x, y = numero(a), numero(b)
                d = abs(x - y)
                if d > TOL.get(tipo, 0.011) and col in ("mae_pct", "mae_usd") and abs(abs(x) - abs(y)) <= TOL[tipo]:
                    sinal += 1
                    d = abs(abs(x) - abs(y))
                maxd = max(maxd, d)
                dif += d > TOL.get(tipo, 0.011)
        comp = len(pares) - vazias
        rel["colunas"][col] = {"comparadas": comp, "divergentes": int(dif), "max_abs_dif": round(maxd, 6), "sinal_diferente": sinal,
                               "status": "OK" if dif == 0 and comp > 0 else ("FALHA" if dif else "SEM_DADOS")}
    rel["veredito"] = "TODAS_AS_COLUNAS_COMPARADAS_OK" if all(v["status"] in ("OK", "AUSENTE_NO_CSV_DO_GESTOR") for v in rel["colunas"].values()) and any(v["status"] == "OK" for v in rel["colunas"].values()) else "HA_DIVERGENCIAS_OU_SEM_DADOS"
    return rel


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--ref", default=str(AQUI / "mm_operacoes.csv"))
    ap.add_argument("--map")
    ap.add_argument("--saida")
    a = ap.parse_args(argv)
    if not Path(a.csv).is_file():
        print("CSV DO GESTOR NÃO ENCONTRADO:", a.csv)
        return 2
    rel = comparar(ler(a.csv), ler(a.ref), json.loads(a.map) if a.map else None)
    txt = json.dumps(rel, ensure_ascii=False, indent=1)
    if a.saida:
        Path(a.saida).write_text(txt + "\n", "utf-8")
    print(txt)
    return 0 if rel.get("veredito") == "TODAS_AS_COLUNAS_COMPARADAS_OK" else 1


if __name__ == "__main__":
    sys.exit(main())
