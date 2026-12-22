"""Achado A1 da Manu: McNemar do conselho depende de como o voto é contado. Reexecuta, SEM chamadas pagas, o pareamento conselho x voto
em três versões do voto: (M9) com acertos fundidos pelo corretor, (cego) agrupado por chave canônica, e conselho cego x voto cego.
Não altera ic_98.py nem os dados; só importa as funções existentes."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ic_98 as I  # noqa: E402


def calcular() -> dict:
    d = json.loads(I.DADOS.read_text(encoding="utf-8"))
    itens = I.montar(d)
    ids = list(itens)
    voto, _ = I.conselho(itens, False, False)
    full, _ = I.conselho(itens, True, True)
    cego = I.montar(d, cego=True)
    for i, it in cego.items():
        ck = {r["agente"]: r["chave"] for r in d["registros"] if r["item"] == i}
        for a, x in it["resp"].items():
            x["chave_cega"] = ck[a]
    voto_c, _ = I.conselho(cego, False, False, cego=True)
    full_c, _ = I.conselho(cego, True, True, cego=True)
    out = {"n": len(ids), "voto_M9": sum(voto) / len(ids), "voto_cego": sum(voto_c) / len(ids), "conselho": sum(full) / len(ids), "conselho_cego": sum(full_c) / len(ids)}
    out["conselho_vs_voto_M9"] = I.comparacao_pareada(voto, full)
    out["conselho_vs_voto_cego"] = I.comparacao_pareada(voto_c, full)
    out["conselho_cego_vs_voto_cego"] = I.comparacao_pareada(voto_c, full_c)
    out["leitura"] = ("O McNemar exato depende da contagem do voto: com o voto cego ao gabarito, o conselho ganha em mais itens sem perder nenhum; "
                      "o p bilateral exato com 6x0 é 0,03125 (< 0,05, sem correção para os 5 contrastes examinados). Com Holm sobre 5 comparações o limiar do menor p é 0,01 e NÃO é atingido. "
                      "Conclusão: sensível à definição do voto; não é confirmação independente (mesmos 165 itens, in-sample, calculadora escrita sobre os moldes do gerador).")
    return out


if __name__ == "__main__":
    r = calcular()
    print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
