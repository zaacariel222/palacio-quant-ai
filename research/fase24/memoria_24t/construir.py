"""Constrói/atualiza a memória persistente de erros (fora do repositório) a partir do livro 24-T. Só leitura do livro; sem rede.

Uso: python construir.py <livro.jsonl> <memoria.sqlite> [resumo.json]
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))

from palacio.cognicao import bateria_t as B  # noqa: E402
from palacio.coletivo import memoria_tarefas as MT  # noqa: E402
from palacio.coletivo.memoria import Memoria  # noqa: E402

if __name__ == "__main__":
    livro, banco = Path(sys.argv[1]), Path(sys.argv[2])
    mem = Memoria(banco)
    r = MT.construir(mem, [json.loads(x) for x in livro.read_text(encoding="utf-8").splitlines() if x.strip()], B.gerar_t("24t-A", 15))
    r["agentes"] = MT.monitoramento(mem, "9999")
    r["testes_de_regressao"] = {t: mem.db.execute("SELECT count(*) FROM experiencias WHERE instr(evidencias, ?) > 0", (f"teste_de_regressao={t}\"",)).fetchone()[0]
                                for t in ("calculadora reproduz o gabarito", "calculadora NÃO reproduz o gabarito", "sem teste automático")}
    r["licoes"] = [{"id": x["id"], "status": x["status"]} for x in mem.conhecimento("2026-12-31")]
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(r, ensure_ascii=False))
