"""Congela (hash) o gerador, os corretores, os itens de avaliação e o holdout ANTES de qualquer chamada paga. `congelado_24t.json` deve ser commitado antes da execução."""
import hashlib
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.cognicao import bateria_t as B  # noqa: E402


def calcular():
    A = B.gerar_t("24t-A", 15)
    H = B.gerar_t("24t-HOLDOUT", 15, excluir=frozenset({i.prompt for i in A} | {i.prompt_b for i in A if i.prompt_b}))
    h = lambda x: hashlib.sha256(x if isinstance(x, bytes) else x.encode()).hexdigest()  # noqa: E731
    ser = lambda L: json.dumps([[i.id, i.dim, i.prompt, i.prompt_b, i.esperado] for i in L], ensure_ascii=False, sort_keys=True)  # noqa: E731
    return {"gerador_e_corretor_sha256": h((RAIZ / "src/palacio/cognicao/bateria_t.py").read_bytes().replace(b"\r\n", b"\n")), "itens_avaliacao_sha256": h(ser(A)), "itens_holdout_sha256": h(ser(H)),
            "n_avaliacao": len(A), "n_holdout": len(H), "chamadas_previstas": sum(2 if i.prompt_b else 1 for i in A) * 6,
            "regra": "Critérios de acerto = função corrigir_t; qualquer mudança no arquivo altera o hash e invalida a execução. O holdout NÃO é enviado a nenhum modelo nesta fase."}


if __name__ == "__main__":
    d = calcular()
    Path(__file__).with_name("congelado_24t.json").write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(d, indent=1))
