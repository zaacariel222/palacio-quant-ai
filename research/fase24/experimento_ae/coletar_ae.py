"""Coleta PAGA do experimento A–F. Recusa rodar enquanto o protocolo não registrar o valor autorizado pelo fundador.

python coletar_ae.py validacao|teste   (os agentes são os registrados no protocolo)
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

OUTRAS_AVALIACOES = (Path.home() / "PalacioAvaliacao24T" / "livro_pago_t.jsonl",)


def gasto_em_outras(livros, dia: str) -> tuple[float, float]:
    """(no dia, no mês) já gasto por outras avaliações com a mesma conta: entra nos limites diário e mensal."""
    hoje = mes = 0.0
    for livro in livros:
        if Path(livro).exists():
            for x in Path(livro).read_text(encoding="utf-8").splitlines():
                r = json.loads(x) if x.strip() else {}
                if r.get("dia", "")[:7] == dia[:7]:
                    mes += r.get("custo_usd") or 0
                    hoje += (r.get("custo_usd") or 0) if r["dia"] == dia else 0
    return hoje, mes


def main(args, pasta: Path = Path.home() / "PalacioExperimento24U", entrada=input, senha=getpass.getpass, saida=print, transporte_factory=P.transporte_com_chave, outras=OUTRAS_AVALIACOES, relogio=lambda: datetime.now(timezone.utc)) -> int:
    protocolo = json.loads(E.PROTOCOLO.read_text(encoding="utf-8"))
    teto, parcela = protocolo.get("autorizado_usd"), protocolo.get("parcela_diaria_usd")
    agentes = tuple(protocolo.get("agentes") or ())
    if not teto or not parcela or not agentes:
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
        if args[0] == "teste":
            feitas = P.concluidas([json.loads(x) for x in livro.read_text(encoding="utf-8").splitlines() if x.strip()] if livro.exists() else [])
            faltam = sum((ag, f"{b}:{it.id}") not in feitas for b, ag, it in E.plano(agentes, "validacao"))
            if faltam:
                saida(f"RECUSADO: faltam {faltam} chamadas da validação; as lições só podem ser decididas com ela completa."); return 2
        agora = relogio()
        if A.segundos_ate_virada(agora) < A.MIN_ATE_VIRADA_S:
            saida("Faltam menos de 10 min para a virada do dia UTC. Aguarde."); return 0
        dia = agora.strftime("%Y-%m-%d")
        outro_dia, outro_mes = gasto_em_outras(outras, dia)
        prod_dia = A._numero(entrada("Consumo da PRODUÇÃO hoje em US$: "))
        prod_mes = A._numero(entrada("Consumo da PRODUÇÃO no mês em US$: "))
        hoje, mes = prod_dia + outro_dia, prod_mes + outro_mes
        saida(f"Outras avaliações, somadas automaticamente: US$ {outro_dia:.4f} hoje e US$ {outro_mes:.4f} no mês.")
        saida(f"Agentes: {', '.join(agentes)}. Teto do experimento US$ {teto}; parcela diária US$ {parcela}.")
        ja = sum(r["custo_usd"] for r in P.Guarda(livro, 0, 0)._linhas() if r.get("dia") == dia)
        folga = min(parcela - ja, A.TETO_DIA_TOTAL - A.MARGEM_PRODUCAO - hoje - ja)
        if folga < 0.005:
            saida(f"Sem folga no limite diário hoje (dia UTC {dia}). Volte depois das 00:00 UTC (21h de Brasília). Nada executado."); return 0
        saida(f"Disponível nesta execução: até US$ {folga:.4f}.")
        if entrada("Digite SIM para continuar: ").strip().upper() != "SIM":
            saida("Nada executado."); return 0
        chave = senha("Cole a chave de AVALIAÇÃO (não aparece na tela): ").strip()
        if not chave.startswith("sk-ant-"):
            saida("Entrada não parece uma chave Anthropic; nada executado."); return 2
        guarda = P.Guarda(livro, hoje, mes, teto_avaliacao=teto, teto_dia_avaliacao=parcela)
        A.manter_acordado(True)
        try:
            saida(json.dumps(E.coletar(livro, transporte_factory(chave), guarda, dia, agentes, args[0]), ensure_ascii=False))
        finally:
            A.manter_acordado(False)
    saida(f"Gasto registrado: US$ {guarda.gasto():.4f} de {teto}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
