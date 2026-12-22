"""Executa os cenários E2E e grava e2e_evidencias.json (ao lado deste arquivo). Uso: python e2e_executar.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from e2e_cenarios import executar_todos  # noqa: E402

if __name__ == "__main__":
    r = executar_todos()
    (Path(__file__).parent / "e2e_evidencias.json").write_text(json.dumps(r, indent=2, ensure_ascii=False, default=str), "utf-8")
    print(json.dumps(r["resumo"], indent=2, ensure_ascii=False))
    sys.exit(0 if all(v == "APROVADO" for v in r["resumo"].values()) else 1)
