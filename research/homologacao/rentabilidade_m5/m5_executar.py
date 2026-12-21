"""Executa a Missão 5 conforme PRE_REGISTRO_M5.md (uma vez). Uso:
  PALACIO_DADOS_1D=<pasta com BTCUSDT_1d.csv/ETHUSDT_1d.csv> [PALACIO_FUNDING_DIR=<pasta local fora do git>] python m5_executar.py
Saídas (agregados; sem candles nem funding bruto): docs/homologacao/dados/m5_resultados.json e m5_dados.json."""
import hashlib
import importlib.util as _iu
import json
import os
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI.parent / "baixa_frequencia"))
import m5_analise as AN5  # noqa: E402
import m5_estrategias as S  # noqa: E402
import m5_funding as F  # noqa: E402

_spec = _iu.spec_from_file_location("bf_dados", AQUI.parent / "baixa_frequencia" / "dados.py")
DD = _iu.module_from_spec(_spec)
sys.modules["bf_dados"] = DD
_spec.loader.exec_module(DD)

RAIZ = AQUI.parents[2]
SAIDA = RAIZ / "docs/homologacao/dados"
HASH_PRE_REGISTRADO = {"BTCUSDT": "81152ff80d531f01c5ca301fe039601428cea173b96699a569828d82c21ec6fc",
                       "ETHUSDT": "ec41a1ae06bed8f460675c8919bd10e5459093d8d1e69a8da19fb354625ff726"}


def preparar_funding(pasta: Path):
    """UMA tentativa. Reutiliza arquivos já salvos (não repete a rede). Devolve (dict ativo->(ft, fr), status)."""
    dados, status = {}, {"fonte": f"https://{F.HOST}{F.ROTA}"}
    pasta.mkdir(parents=True, exist_ok=True)
    arq_status = pasta / "status_download.json"                                  # registra a origem na 1ª execução; reexecuções reutilizam (determinismo)
    origem = json.loads(arq_status.read_text("utf-8")) if arq_status.exists() else {"tentativas": 0}
    try:
        for a in F.ATIVOS:
            arq = pasta / f"funding_{a}.json"
            if arq.exists():
                reg = json.loads(arq.read_text("utf-8"))
            else:
                origem["tentativas"] += 1
                reg = F.baixar(a)
                arq.write_text(json.dumps(reg), "utf-8")
                origem["origem_" + a] = "requisição pública única (GET), salva fora do git"
                arq_status.write_text(json.dumps(origem, sort_keys=True), "utf-8")
            status.update({k: v for k, v in origem.items()})
            reg = F.filtrar_corte(reg)
            if not reg:
                raise F.FundingIndisponivel(f"{a}: resposta vazia")
            ft = np.array([int(r["fundingTime"]) for r in reg], np.int64)
            fr = np.array([float(r["fundingRate"]) for r in reg], float)
            cob = F.cobertura(ft, int(ft.min()), F.FIM_MS)
            status[a] = {"n_liquidacoes": int(len(ft)), "primeira": int(ft.min()), "ultima": int(ft.max()), "cobertura_desde_o_inicio": cob,
                         "sha256_arquivo_local": hashlib.sha256(arq.read_bytes()).hexdigest()}
            if cob < 0.8:
                raise F.FundingIndisponivel(f"{a}: cobertura {cob:.2f} < 0,80")
            assert ft.max() <= F.FIM_MS
            dados[a] = (ft, fr)
    except Exception as e:                                                       # noqa: BLE001
        status["estado"] = "NÃO EXECUTADO / NÃO VERIFICADO"
        status["motivo"] = f"{type(e).__name__}: {e}"
        return None, status
    status["estado"] = "disponível"
    return dados, status


def main():
    dados = DD.carregar()
    meta = DD.meta(dados)
    for a in DD.ATIVOS:
        assert meta[a]["sha256_linhas_ate_o_corte"] == HASH_PRE_REGISTRADO[a], f"hash divergente em {a}: dados diferentes dos do pré-registro"
        assert meta[a]["lacunas"] == 0 and meta[a]["ultima_data"] == "2026-12-14"
    pasta_f = Path(os.environ.get("PALACIO_FUNDING_DIR") or (DD.pasta() / "funding"))
    fdados, fstatus = preparar_funding(pasta_f)
    comp = {"A": AN5.computar(dados, ("m52", "m53"), i0=30)}
    fm = None
    if fdados is not None:
        t = dados["BTCUSDT"]["t"]
        fm = {a: S.fm7(t, *fdados[a]) for a in DD.ATIVOS}
        ok = ~np.isnan(fm["BTCUSDT"]) & ~np.isnan(fm["ETHUSDT"])
        i0 = max(30, int(np.argmax(ok)))
        fstatus["i0_janela_m54"] = i0
        comp["B"] = AN5.computar(dados, ("m54",), i0=i0, funding=fm)
    ps = {}
    for c in comp.values():
        ps.update(c["p_brutos"])
    holm = AN5.holm_familia(ps)
    saida = {"pre_registro": "docs/homologacao/PRE_REGISTRO_M5.md", "n_testes_sharpe_deflacionado": list(AN5.N_TESTES), "familia_holm": AN5.FAMILIA_TESTES, "holm": holm, "funding": fstatus}
    for nome, c in comp.items():
        c["veredito"] = AN5.julgar(c, holm)
        saida["execucao_" + nome] = c
    saida["veredito_final"] = {h: v["veredito"] for c in comp.values() for h, v in c["veredito"].items()}
    saida["m54_estado"] = fstatus["estado"]
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "m5_resultados.json").write_text(AN5.serializar(saida) + "\n", "utf-8")
    (SAIDA / "m5_dados.json").write_text(AN5.serializar({"dados_diarios": meta, "funding": fstatus}) + "\n", "utf-8")
    print(AN5.serializar({"veredito_final": saida["veredito_final"], "m54": fstatus.get("motivo", fstatus["estado"])}))


if __name__ == "__main__":
    main()
