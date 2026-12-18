"""Processo de trabalho DESCARTÁVEL da homologação (Fase 24-P): roda ciclos no ambiente local e pode ser morto de verdade.

Uso: worker_homologacao.py PASTA INICIO FIM [--queda PONTO:K] [--dormir PONTO:K] [--max-chaves N]
  --queda   encerra o processo SEM limpeza (os._exit) na K-ésima passagem pelo ponto (equivale a kill -9)
  --dormir  imprime PRONTO e espera 60 s na K-ésima passagem, para o teste matar o processo de fora (pelo PID que ele mesmo criou)
Saída: uma linha 'CICLO i resultado' por ciclo. Sem rede, sem chave, sem banco real."""
import os
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ)]

from dataclasses import replace  # noqa: E402

from palacio.homologacao import cenarios as C  # noqa: E402
from palacio.homologacao.ambiente import Ambiente  # noqa: E402


def main(argv):
    pasta, ini, fim = argv[0], int(argv[1]), int(argv[2])
    opc = dict(zip(argv[3::2], argv[4::2]))
    queda, dormir = opc.get("--queda"), opc.get("--dormir")
    visto: dict[str, int] = {}

    def gancho(ponto):
        visto[ponto] = visto.get(ponto, 0) + 1
        for alvo, acao in ((queda, "queda"), (dormir, "dormir")):
            if alvo and alvo.split(":")[0] == ponto and visto[ponto] == int(alvo.split(":")[1]):
                if acao == "queda":
                    os._exit(137)
                print("PRONTO", flush=True)
                time.sleep(60)

    from palacio.homologacao.trava import OutroEscritorAtivo
    try:
        amb = Ambiente(pasta, clock=lambda: C.AGORA.timestamp(), max_chaves=int(opc.get("--max-chaves", 500)), gancho=gancho)
    except OutroEscritorAtivo as exc:
        print("RECUSADO", exc, flush=True)
        sys.exit(3)
    for i in range(ini, fim):
        ctx = replace(C.contexto_na_hora(i), portfolio=amb.broker.portfolio)
        r = amb.ciclo(ctx)
        print("CICLO", i, r["resultado"], flush=True)
    print("PAINEL", amb.painel()["contadores"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
