"""Exemplo numerico das convencoes temporais (mm_ / mv_ / gestor) para uma operacao. Uso: python -I an_convencoes.py <zips> <OPERACOES_24K.json> [indice_1based=1]
Reimplementa em poucas linhas a convencao de cada fonte (nao executa verificar_429.py)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import an_core as N

C = N.C


def exemplo(op, velas):
    e, s = C.ts(op["entrada"]), C.ts(op["saida"])
    ref, pe = op["preco_ref_entrada"], C.preco_equilibrio(op["preco_ref_entrada"])
    V = velas[op["ativo"]]
    h = list(range(e, s, 3600))
    v = [V[t] for t in h]
    prev = V[e - 3600]
    k = next((i for i, x in enumerate(v) if x[3] >= pe), None)
    ult = v[-1]
    return {
        "ativo": op["ativo"], "entrada": op["entrada"], "saida": op["saida"], "ref_entrada": ref,
        "vela_anterior_abre": C.iso(e - 3600), "vela_anterior_fecha_em": C.iso(e), "close_vela_anterior": prev[3],
        "entrada_igual_close_anterior": abs(prev[3] - ref) < 0.0051, "abertura_1a_vela": v[0][0],
        "janela_velas": f"aberturas {C.iso(h[0])} .. {C.iso(h[-1])} ({len(h)} velas; vela que abre em {op['saida']} EXCLUIDA)",
        "unix_h_gestor_entrada": e // 3600, "unix_h_gestor_saida": s // 3600,
        "primeiro_fechamento_ge_equilibrio": None if k is None else {
            "mv_timestamp (abertura da vela)": C.iso(h[k]), "mm_timestamp (fechamento da vela)": C.iso(h[k] + 3600),
            "gestor_primeira_hora_positiva (vela n. a partir de 1)": k + 1},
        "mae_mfe_pct": {"mv_janela_toda (inclui ultima vela)": [100 * (min(x[2] for x in v) / ref - 1), 100 * (max(x[1] for x in v) / ref - 1)],
                        "mv_sem_ult (descarta vela inteira)": [100 * (min(x[2] for x in v[:-1]) / ref - 1), 100 * (max(x[1] for x in v[:-1]) / ref - 1)] if len(v) > 1 else None,
                        "mm_sem_ult_vela (mantem close da ultima, exclui high/low dela)": [100 * (min([x[2] for x in v[:-1]] + [ult[3]]) / ref - 1), 100 * (max([x[1] for x in v[:-1]] + [ult[3]]) / ref - 1)] if len(v) > 1 else None,
                        "gestor (inclui a propria entrada como ponto; clamp em 0)": [100 * (min([x[2] for x in v] + [ref]) / ref - 1), 100 * (max([x[1] for x in v] + [ref]) / ref - 1)]},
        "preco_saida_igual_close_ultima_vela": abs(ult[3] - op["preco_ref_saida"]) < 0.0051,
    }


if __name__ == "__main__":
    zips, ops_json = sys.argv[1:3]
    i = int(sys.argv[3]) if len(sys.argv) > 3 else 1
    ops = json.load(open(ops_json, encoding="utf-8"))["operacoes"]
    print(json.dumps(exemplo(ops[i - 1], C.carregar_zips(zips)), indent=1, ensure_ascii=False))
