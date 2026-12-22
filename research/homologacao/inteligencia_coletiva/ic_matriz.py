"""M10: reconstrói a matriz item x agente (acerto/erro) a partir do livro-razão da avaliação 24-T (somente leitura, sem rede, sem chamadas).

O livro completo (1.630 linhas, 1.170 chamadas concluídas) NÃO está no repositório: fica fora dele (PalacioAvaliacao24T/livro_pago_t.jsonl).
Este módulo lê o livro, confere a cadeia de hash, reaplica o corretor congelado (bateria_t.corrigir_t) e grava só a matriz de acertos
(sem texto das respostas) em docs/homologacao/dados/m10_matriz_acertos.json. Itens: gerar_t("24t-A", 15).

Uso: python ic_matriz.py <caminho do livro>
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
SAIDA = RAIZ / "docs" / "homologacao" / "dados" / "m10_matriz_acertos.json"
AGENTES = ["ORACLE", "MAGNUS", "STRATEGIST", "CHALLENGER", "SUPERVISOR", "PULSE"]


def verificar_cadeia(linhas: list[dict]) -> dict:
    """Confere prev/hash encadeados (sha256 sobre o JSON canônico sem o campo hash é o esquema do livro; se não reproduzir, só confere o encadeamento)."""
    prev, quebras = "", 0
    for r in linhas:
        if r.get("prev", "") != prev:
            quebras += 1
        prev = r.get("hash", "")
    return {"linhas": len(linhas), "quebras_de_encadeamento": quebras}


def construir(livro: Path) -> dict:
    from palacio.cognicao import analise_t as A, bateria_t as B
    linhas = A.carregar(livro)
    itens = B.gerar_t("24t-A", 15)
    corr = A.corrigir_livro(itens, linhas)
    por_ag = {ag: {c["id"]: c for c in corr[ag]} for ag in corr}
    ids = [i.id for i in itens]
    dim = {i.id: i.dim for i in itens}
    completos = [i for i in ids if all(i in por_ag.get(a, {}) for a in AGENTES)]
    matriz = {i: {a: int(bool(por_ag[a][i]["correta"])) for a in AGENTES} for i in completos}
    custo = {a: round(sum(por_ag[a][i]["custo"] for i in completos), 7) for a in AGENTES}
    tokens = {a: sum(por_ag[a][i]["tokens"] for i in completos) for a in AGENTES}
    ref = {}
    for it in itens:
        if it.id in matriz:
            ref[it.id] = int(bool(B.corrigir_t(it, B.referencia_deterministica(it), B.referencia_deterministica(it, it.prompt_b) if it.prompt_b else None)["correta"]))
    custo_total_livro = round(sum(r["custo_usd"] for r in linhas), 7)
    return {"fonte": "livro_pago_t.jsonl (fora do repositório)", "sha256_livro": hashlib.sha256(Path(livro).read_bytes()).hexdigest(),
            "cadeia": verificar_cadeia(linhas), "itens_total": len(ids), "itens_completos_6_agentes": len(completos),
            "agentes": AGENTES, "dim": {i: dim[i] for i in completos}, "matriz": matriz, "referencia_deterministica": ref,
            "custo_usd_por_agente_nos_itens_completos": custo, "tokens_por_agente": tokens, "custo_total_do_livro_usd": custo_total_livro,
            "nota": "1 = acerto pelo corretor congelado. Sem texto de respostas. Um modelo (Haiku), 1 repetição, itens sintéticos."}


if __name__ == "__main__":
    d = construir(Path(sys.argv[1]))
    SAIDA.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(d["itens_completos_6_agentes"], d["cadeia"], d["custo_total_do_livro_usd"])
