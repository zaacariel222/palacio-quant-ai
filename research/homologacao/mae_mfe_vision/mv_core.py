"""MAE/MFE independente (modulo mv_). Nao importa nem copia mm_core, verificar_429 ou codigo do gestor.
Dados: zips publicos da Binance Vision (spot klines 1h), lidos com zipfile; nada e executado.
Definicoes (declaradas):
- Janela da posicao: velas 1h com abertura em [entrada, saida) (UTC). Entrada = abertura da vela de entrada; saida = abertura da vela seguinte a ultima.
- MAE_pct = min(low)/preco_ref_entrada - 1 ; MFE_pct = max(high)/preco_ref_entrada - 1 (long). USD = pct * qtd * preco_ref_entrada.
- 'sem_ult': mesma conta sem a ultima vela da janela (a vela de saida de alvo/stop contem movimento posterior a saida).
- Custos: preenchimento de entrada = ref*(1+0,0005), taxa 0,1% do nocional preenchido; saida = ref*(1-0,0005), taxa 0,1% (deduzido do registro, conferido nas 429).
- Preco de equilibrio: ref_e*1,0005*1,001/(0,9995*0,999).
"""
import csv, io, json, os, zipfile, datetime as dt

SLIP, FEE = 0.0005, 0.001
UTC = dt.timezone.utc


def ts(s):
    return int(dt.datetime.strptime(s, "%Y-%m-%dT%H:%M").replace(tzinfo=UTC).timestamp())


def iso(sec):
    return dt.datetime.fromtimestamp(sec, UTC).strftime("%Y-%m-%dT%H:%M")


def carregar_zips(pasta):
    """{ativo: {abertura_seg: (o,h,l,c)}} lendo so CSV de dentro dos zips."""
    out = {}
    for nome in sorted(os.listdir(pasta)):
        if not nome.endswith(".zip"):
            continue
        ativo = nome.split("-")[0]
        d = out.setdefault(ativo, {})
        with zipfile.ZipFile(os.path.join(pasta, nome)) as z:
            for m in z.namelist():
                if not m.endswith(".csv"):
                    continue
                for lin in csv.reader(io.TextIOWrapper(z.open(m), "utf-8")):
                    if not lin or not lin[0].isdigit():
                        continue
                    t = int(lin[0])
                    if t > 10**14:  # microssegundos (formato novo do spot)
                        t //= 10**6
                    else:
                        t //= 1000
                    if t in d:
                        raise ValueError(f"duplicada {ativo} {t}")
                    d[t] = (float(lin[1]), float(lin[2]), float(lin[3]), float(lin[4]))
    return out


def janela(velas, e, s):
    h = list(range(e, s, 3600))
    faltam = [x for x in h if x not in velas]
    return h, faltam


def preco_equilibrio(ref_e):
    return ref_e * (1 + SLIP) * (1 + FEE) / ((1 - SLIP) * (1 - FEE))


def liquido(qtd, ref_e, ref_s, taxa_ent):
    """Liquido recomputado do zero: sem usar resultado_liquido do registro."""
    compra = qtd * ref_e * (1 + SLIP)
    venda = qtd * ref_s * (1 - SLIP)
    return venda - compra - taxa_ent - FEE * venda


def taxa_entrada(qtd, ref_e):
    return FEE * qtd * ref_e * (1 + SLIP)


def analisar(op, velas):
    e, s = ts(op["entrada"]), ts(op["saida"])
    ref_e, ref_s, q = op["preco_ref_entrada"], op["preco_ref_saida"], op["quantidade"]
    h, falt = janela(velas[op["ativo"]], e, s)
    r = {"ativo": op["ativo"], "entrada_ts": op["entrada"], "saida_ts": op["saida"], "n_velas": len(h), "velas_faltando": len(falt)}
    notional = q * ref_e
    r["liq_recomputado"] = liquido(q, ref_e, ref_s, taxa_entrada(q, ref_e))
    r["liq_registrado"] = op["resultado_liquido"]
    r["pe"] = preco_equilibrio(ref_e)
    if falt or not h:
        r["completo"] = False
        return r, None
    v = [velas[op["ativo"]][t] for t in h]
    lo, hi = min(x[2] for x in v), max(x[1] for x in v)
    r.update(completo=True, mae_pct=100 * (lo / ref_e - 1), mfe_pct=100 * (hi / ref_e - 1))
    r["mae_usd"], r["mfe_usd"] = r["mae_pct"] / 100 * notional, r["mfe_pct"] / 100 * notional
    if len(v) > 1:
        w = v[:-1]
        r["mae_pct_sem_ult"] = 100 * (min(x[2] for x in w) / ref_e - 1)
        r["mfe_pct_sem_ult"] = 100 * (max(x[1] for x in w) / ref_e - 1)
    else:
        r["mae_pct_sem_ult"] = r["mfe_pct_sem_ult"] = ""
    r["abertura_1a_vela"] = v[0][0]
    r["close_ult_vela"] = v[-1][3]
    r["max_close_pct"] = 100 * (max(x[3] for x in v) / ref_e - 1)
    pe = r["pe"]
    ac = [i for i, x in enumerate(v) if x[3] >= pe]
    r["fech_acima_pe"] = bool(ac)
    r["primeiro_fech_acima_pe_ts"] = iso(h[ac[0]]) if ac else ""
    r["fech_acima_pe_estrito"] = any(x[3] > pe for x in v)
    r["fech_acima_pe_sem_ult"] = any(x[3] >= pe for x in v[:-1])
    r["high_acima_pe"] = hi >= pe
    r["fech_acima_entrada"] = any(x[3] > ref_e for x in v)
    pe_real = ref_e + (-r["liq_registrado"] + (op["resultado_bruto"])) / q if False else None
    return r, (h, v)
