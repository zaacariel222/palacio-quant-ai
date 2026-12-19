"""Coleta PAGA do experimento A–F. Recusa rodar enquanto o protocolo não registrar o valor autorizado pelo fundador.

python coletar_ae.py validacao|teste [--piloto]
A chave é digitada de forma oculta e fica só em memória. Livro próprio, fora do repositório, retomável.
"""
import getpass
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import experimento as E  # noqa: E402

from palacio.cognicao import assistente_t as A, pago_t as P  # noqa: E402

PILOTO = ("PULSE", "MAGNUS", "CHALLENGER")


def main(args, pasta: Path = Path.home() / "PalacioExperimento24U", entrada=input, senha=getpass.getpass, saida=print, transporte_factory=P.transporte_com_chave) -> int:
    protocolo = json.loads(E.PROTOCOLO.read_text(encoding="utf-8"))
    teto, parcela = protocolo.get("autorizado_usd"), protocolo.get("parcela_diaria_usd")
    if not teto or not parcela:
        saida("RECUSADO: nenhum valor autorizado no protocolo. Nada foi enviado."); return 2
    if args[:1] not in (["validacao"], ["teste"]):
        saida(__doc__); return 2
    if not E.confere_congelado():
        saida("RECUSADO: código ou itens diferem do protocolo registrado."); return 2
    pasta.mkdir(parents=True, exist_ok=True)
    livro = pasta / "livro_ae.jsonl"
    with A.Trava(pasta / "trava"):
        P.isolar_linha_incompleta(livro)
        if not P.verificar_livro(livro, teto, parcela)["ok"]:
            saida("RECUSADO: livro com problemas."); return 2
        agora = datetime.now(timezone.utc)
        if A.segundos_ate_virada(agora) < A.MIN_ATE_VIRADA_S:
            saida("Faltam menos de 10 min para a virada do dia UTC. Aguarde."); return 0
        hoje = A._numero(entrada("Consumo da PRODUÇÃO hoje em US$: "))
        mes = A._numero(entrada("Consumo da PRODUÇÃO no mês em US$ (some o que já foi gasto em avaliações este mês): "))
        if hoje + parcela + A.MARGEM_PRODUCAO > A.TETO_DIA_TOTAL or entrada("Digite SIM para continuar: ").strip().upper() != "SIM":
            saida("Nada executado."); return 0
        chave = senha("Cole a chave de AVALIAÇÃO (não aparece na tela): ").strip()
        if not chave.startswith("sk-ant-"):
            saida("Entrada não parece uma chave Anthropic; nada executado."); return 2
        guarda = P.Guarda(livro, hoje, mes, teto_avaliacao=teto, teto_dia_avaliacao=parcela)
        A.manter_acordado(True)
        try:
            dia = agora.strftime("%Y-%m-%d")
            saida(json.dumps(E.coletar(livro, transporte_factory(chave), guarda, dia, PILOTO if "--piloto" in args else P.AGENTES_IA, args[0]), ensure_ascii=False))
        finally:
            A.manter_acordado(False)
    saida(f"Gasto registrado: US$ {guarda.gasto():.4f} de {teto}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
