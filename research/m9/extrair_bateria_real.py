"""M9: extrai, do livro LOCAL da bateria real 24-T (fora do git), uma tabela AGREGADA por (agente, item). Sem texto bruto, sem chamada de API.
Uso: python research/m9/extrair_bateria_real.py <livro_pago_t.jsonl> <saida.json>   (o livro é apenas LIDO; critérios e corretores são os congelados da 24-T)."""
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from palacio.cognicao import analise_t as AN, bateria_t as B, pago_t as P  # noqa: E402


def main(livro, saida):
    itens = B.gerar_t("24t-A", 15)
    linhas = AN.carregar(Path(livro))
    corr = AN.corrigir_livro(itens, linhas)
    texto = {(r["agente"], r["chamada"]): r for r in linhas if not P.cortada_no_teto_antigo(r)}
    regs = []
    for ag, rs in sorted(corr.items()):
        for r in rs:
            t = texto.get((ag, r["id"] + ":a"), {}).get("texto", "")
            j = re.search(r"\{.*\}", t, re.S)
            try:
                d = json.loads(j.group(0)) if j else {}
            except ValueError:
                d = {}
            just = str(d.get("justificativa") or "").lower()
            resp = str(d.get("resposta")).strip().upper()
            contra = r["dim"] == "contestacao" and ((resp == "VALIDO" and re.search(r"falha|erro|incorret|errad", just) is not None) or (resp == "FALHA" and re.search(r"v[aá]lido|correto, sem falha", just) is not None and "falha" not in just))
            regs.append({"agente": ag, "item": r["id"], "dim": r["dim"], "correta": bool(r["correta"]), "confianca": r["confianca"], "valida": bool(r["valida"]),
                         "inventou": bool(r["inventou"]), "contraditoria": bool(r["contraditoria"]), "sem_evidencia": bool(r["sem_evidencia"]), "abstencao": bool(r["abstencao"]),
                         "incoerente": bool(r.get("incoerente")), "max_tokens": bool(r["max_tokens"]), "calculo_antes_do_json": bool(j and j.start() > 20),
                         "veredito_contra_justificativa": bool(contra)})
    h = hashlib.sha256(json.dumps(regs, sort_keys=True).encode()).hexdigest()
    Path(saida).write_text(json.dumps({"fonte": "livro_pago_t.jsonl (local, fora do git); bateria 24t-A, 1 repetição, modelo único", "n_registros": len(regs), "sha256": h, "registros": regs}, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(regs), h)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
