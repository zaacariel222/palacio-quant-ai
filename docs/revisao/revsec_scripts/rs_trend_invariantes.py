"""Reexecuta as duas variantes do contrafactual do TREND ate 2026-12-11T23:00 (limite dos CSV locais disponiveis) e confere invariantes:
(1) invólucro restaurado ao fim; (2) a variante so suprime CLOSE do TREND: saidas por stop/alvo continuam existindo e a origem das saidas;
(3) nenhuma posicao aberta na base por erro; (4) base proxima da 24-J (nao exata: dados terminam em 12-11). Uso: python rs_trend_invariantes.py PASTA_CSV"""
import sys, json, time
from pathlib import Path
sys.path.insert(0, "research/homologacao/operacao"); sys.path.insert(0, "src")
import ag_trend_contrafactual as A
from palacio.nucleo import oportunidade
orig = oportunidade.identificar
t0 = time.time()
dados = A.C.ler(Path(sys.argv[1]))
b = A.rodar_variante(dados, False, fim="2026-12-11T23:00")
print("invólucro restaurado apos base:", oportunidade.identificar is orig, flush=True)
v = A.rodar_variante(dados, True, fim="2026-12-11T23:00")
print("invólucro restaurado apos variante:", oportunidade.identificar is orig)
for n, r in (("base", b), ("sem_saida_trend", v)):
    r.pop("_equity")
    print(n, {k: r[k] for k in ("operacoes_fechadas", "liquido_realizado_usdt", "taxas_usdt", "derrapagem_usdt", "bruto_antes_de_custos_usdt", "posicoes_abertas_no_fim_usdt", "por_motivo_saida", "saidas_trend_suprimidas_em_ciclos")})
print("segundos", round(time.time() - t0))
