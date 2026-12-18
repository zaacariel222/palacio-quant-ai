"""Assistente local da avaliação 24-T. Uso (um comando):  python research/fase24/excelencia_24t/assistente_24t.py   [--ensaio]"""
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(Path(__file__).parent))
from congelar_t import calcular  # noqa: E402
from palacio.cognicao import assistente_t as A  # noqa: E402
import json  # noqa: E402


def congelado_ok():
    c = json.loads((Path(__file__).parent / "congelado_24t.json").read_text(encoding="utf-8"))
    a = calcular()
    return all(a[k] == c[k] for k in ("gerador_e_corretor_sha256", "itens_avaliacao_sha256", "itens_holdout_sha256"))


if __name__ == "__main__":
    sys.exit(A.main(ensaio="--ensaio" in sys.argv, verificar_congelado=congelado_ok))
