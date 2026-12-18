"""EXECUÇÃO PAGA da avaliação 24-T (somente Claude Haiku, 1 repetição, teto US$ 0,84). Rode no SEU terminal, com a chave só no ambiente dele:

    $env:ANTHROPIC_API_KEY = "<sua chave>"        # PowerShell; a chave nunca passa pelo assistente nem é gravada em arquivo
    python research/fase24/excelencia_24t/rodar_pago_t.py --autorizado-24t --producao-hoje-usd X --producao-mes-usd Y

X e Y = consumo da produção JÁ registrado hoje (UTC) e no mês (consulta somente leitura à tabela ai_calls). Repita em outros dias: o livro é retomável.
Para sem gastar (ensaio): acrescente --ensaio (transporte falso, zero rede)."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(Path(__file__).parent))
from congelar_t import calcular  # noqa: E402
from palacio.cognicao import bateria_t as B, pago_t as P  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--autorizado-24t", action="store_true", help="confirma a autorização do fundador (Haiku, 1 repetição, US$ 0,84)")
    ap.add_argument("--producao-hoje-usd", type=float, required=True)
    ap.add_argument("--producao-mes-usd", type=float, required=True)
    ap.add_argument("--teto-dia-avaliacao", type=float, default=0.10)
    ap.add_argument("--livro", default=str(Path(__file__).parent / "livro_pago_t.jsonl"))
    ap.add_argument("--ensaio", action="store_true")
    a = ap.parse_args()
    if not a.autorizado_24t:
        sys.exit("recusado: falta --autorizado-24t")
    congelado = json.loads((Path(__file__).parent / "congelado_24t.json").read_text(encoding="utf-8"))
    atual = calcular()
    if any(atual[k] != congelado[k] for k in ("gerador_e_corretor_sha256", "itens_avaliacao_sha256", "itens_holdout_sha256")):
        sys.exit("recusado: gerador/critérios/itens diferem do congelado — a avaliação não pode ser alterada depois do congelamento")
    itens = B.gerar_t("24t-A", 15)
    g = P.Guarda(Path(a.livro), a.producao_hoje_usd, a.producao_mes_usd, teto_dia_avaliacao=a.teto_dia_avaliacao)
    if a.ensaio:
        transporte = lambda s, u: {"texto": "{}", "entrada": 1000, "saida": 100, "stop": "end_turn"}  # noqa: E731
        g = P.Guarda(Path(a.livro).with_suffix(".ensaio.jsonl"), a.producao_hoje_usd, a.producao_mes_usd, teto_dia_avaliacao=a.teto_dia_avaliacao)
    else:
        transporte = P.transporte_anthropic
    dia = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    print(json.dumps(P.executar(itens, g, transporte, dia), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
