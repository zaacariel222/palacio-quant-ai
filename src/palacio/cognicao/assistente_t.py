"""24-T: assistente local de execução da avaliação paga. Um único comando: verifica congelamento e livro, mostra progresso/orçamento, pede os dois valores da
produção, pede a chave por entrada protegida (só em memória), executa respeitando os tetos e confere o livro ao final. Não grava a chave em lugar nenhum."""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from palacio.cognicao import bateria_t as B, pago_t as P

TETO_DIA = 0.03                      # parcela diária da avaliação (fixa: o assistente não aceita valor maior)
EXCECOES_AUTORIZADAS = {"2026-12-19": 0.33}   # autorizado pelo fundador: 0,30 em 18/12 e 0,33 em 19/12; só este dia UTC, depois volta a 0,03
TETO_AVALIACAO = 0.84
TETO_DIA_TOTAL = 0.50
TETO_MES_TOTAL = 5.0
MARGEM_PRODUCAO = 0.10
MIN_ATE_VIRADA_S = 600               # não inicia a menos de 10 min da virada do dia UTC (o consumo informado envelheceria durante a execução)
PASTA_PADRAO = Path.home() / "PalacioAvaliacao24T"       # persistente, fora de %TEMP% e fora do repositório


def teto_do_dia(dia: str) -> float:
    return EXCECOES_AUTORIZADAS.get(dia, TETO_DIA)


def manter_acordado(ligar: bool) -> None:
    """Windows: impede a suspensão automática SÓ enquanto a avaliação roda (a suspensão derrubou a rede em 19/12). Tampa fechada ainda suspende."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (0x00000001 if ligar else 0))


def utcnow():
    return datetime.now(timezone.utc)


def segundos_ate_virada(agora: datetime) -> int:
    prox = (agora + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    return int((prox - agora).total_seconds())


def _pid_vivo(pid: int) -> bool:
    try:
        if sys.platform == "win32":
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True).stdout
            return str(pid) in out
        os.kill(pid, 0)
        return True
    except (OSError, ValueError):
        return False


class Trava:
    def __init__(self, caminho: Path):
        self.c = caminho

    def __enter__(self):
        if self.c.exists():
            try:
                if _pid_vivo(int(self.c.read_text().strip())):
                    raise RuntimeError("outra execução está em andamento")
            except ValueError:
                pass
            self.c.unlink(missing_ok=True)                            # trava órfã (processo morto): remove
        self.c.write_text(str(os.getpid()))
        return self

    def __exit__(self, *a):
        self.c.unlink(missing_ok=True)


def _numero(txt: str) -> float:
    return float(txt.strip().replace(",", "."))


def estado(pasta: Path, agora: datetime, total_previsto: int, itens) -> dict:
    g = P.Guarda(pasta / "livro_pago_t.jsonl", 0, 0)
    linhas = g._linhas()
    feitas = len(P.concluidas(linhas))
    dia = agora.strftime("%Y-%m-%d")
    return {"feitas": feitas, "previstas": total_previsto, "gasto_total": round(g.gasto(), 6), "restante_total": round(TETO_AVALIACAO - g.gasto(), 6), "gasto_hoje": round(g.gasto(dia), 6),
            "restante_hoje": round(max(0.0, teto_do_dia(dia) - g.gasto(dia)), 6), "dia": dia}


def main(pasta: Path = PASTA_PADRAO, entrada=input, senha=None, saida=print, agora=utcnow, transporte_factory=P.transporte_com_chave, ensaio=False, verificar_congelado=None) -> int:
    import getpass
    senha = senha or getpass.getpass
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    saida("=== Avaliação 24-T — 6 agentes, Claude Haiku, 1 repetição ===")
    if verificar_congelado and not verificar_congelado():
        saida("RECUSADO: gerador/critérios/itens diferem do congelado."); return 2
    itens = B.gerar_t("24t-A", 15)
    previstas = sum(2 if i.prompt_b else 1 for i in itens) * len(P.AGENTES_IA)
    livro = pasta / "livro_pago_t.jsonl"
    if P.isolar_linha_incompleta(livro):
        saida("Aviso: a última gravação tinha ficado pela metade; foi guardada em livro_pago_t.incompleta e a chamada será refeita.")
    v = P.verificar_livro(livro, TETO_AVALIACAO, teto_do_dia)
    if not v["ok"]:
        saida(f"RECUSADO: livro de gastos com problemas: {v['problemas'][:3]}"); return 2
    t = agora()
    teto = teto_do_dia(t.strftime("%Y-%m-%d"))
    e = estado(pasta, t, previstas, itens)
    saida(f"Pasta persistente: {pasta}\nAgora: {t:%Y-%m-%d %H:%M} UTC ({(t - timedelta(hours=3)):%H:%M} em Brasília). A cota diária renova às 00:00 UTC (21:00 em Brasília).")
    saida(f"Progresso: {e['feitas']}/{e['previstas']} chamadas | gasto da avaliação ${e['gasto_total']:.4f} de ${TETO_AVALIACAO} (restam ${e['restante_total']:.4f}) | hoje ${e['gasto_hoje']:.4f} de ${teto}")
    if e["feitas"] >= previstas:
        saida("AVALIAÇÃO CONCLUÍDA. Avise o assistente de código para analisar o livro."); return 0
    if e["restante_hoje"] < 0.0005:
        saida(f"A parcela de hoje (UTC {e['dia']}) já foi usada. Volte depois das 21:00 de Brasília (00:00 UTC)."); return 0
    if segundos_ate_virada(t) < MIN_ATE_VIRADA_S:
        saida("Faltam menos de 10 min para a virada do dia UTC. Aguarde a virada e rode de novo (o consumo da produção do novo dia precisa ser consultado)."); return 0
    try:
        hoje = _numero(entrada("Consumo da PRODUÇÃO hoje em US$ (informado pelo assistente de código): "))
        mes = _numero(entrada("Consumo da PRODUÇÃO no mês em US$: "))
    except ValueError:
        saida("Valor inválido."); return 2
    if not (0 <= hoje <= TETO_DIA_TOTAL and 0 <= mes <= TETO_MES_TOTAL):
        saida("Valores fora da faixa possível; nada executado."); return 2
    if hoje + teto + MARGEM_PRODUCAO > TETO_DIA_TOTAL:
        saida(f"A produção já gastou ${hoje:.4f} hoje: não há margem segura. Nada executado hoje."); return 0
    saida(f"Plano: até ${e['restante_hoje']:.4f} hoje (teto diário da avaliação ${teto}); limites globais: ${TETO_DIA_TOTAL}/dia e ${TETO_MES_TOTAL}/mês incluindo a produção; margem p/ produção ${MARGEM_PRODUCAO}.")
    if entrada("Digite SIM para continuar: ").strip().upper() != "SIM":
        saida("Cancelado."); return 0
    if ensaio:
        transporte = lambda s, u: {"texto": "{}", "entrada": 1000, "saida": 100, "stop": "end_turn"}  # noqa: E731
        g = P.Guarda(pasta / "livro_ensaio.jsonl", hoje, mes, teto_avaliacao=TETO_AVALIACAO, teto_dia_avaliacao=teto)
    else:
        chave = senha("Cole a chave Anthropic NOVA (não aparece na tela): ").strip()
        if not chave.startswith("sk-ant-"):
            saida("Entrada não parece uma chave Anthropic; nada executado."); return 2
        transporte = transporte_factory(chave)
        del chave
        g = P.Guarda(livro, hoje, mes, teto_avaliacao=TETO_AVALIACAO, teto_dia_avaliacao=teto)
    dia0 = t.strftime("%Y-%m-%d")
    ini = e["feitas"]

    def prog(n, ag, chamada, reg):
        if n % 10 == 0 or n == 1:
            saida(f"  {ini + n}/{previstas} | {ag:<10} | hoje ${g.gasto(dia0):.4f}/{teto} | total ${g.gasto():.4f}/{TETO_AVALIACAO} | restante hoje ${max(0, teto - g.gasto(dia0)):.4f}")
    manter_acordado(True)
    try:
        with Trava(pasta / "execucao.lock"):
            r = P.executar(itens, g, transporte, lambda: agora().strftime("%Y-%m-%d"), progresso=prog)
    except RuntimeError as ex:
        saida(f"RECUSADO: {ex}"); return 2
    except P.ChaveAusente:
        saida("Chave ausente."); return 2
    except KeyboardInterrupt:
        saida("Interrompido pelo usuário: o progresso já está salvo no livro; rode de novo para retomar."); r = {"parou_por": "interrompido"}
    finally:
        manter_acordado(False)
    saida(f"Fim desta execução: {json.dumps(r, ensure_ascii=False)}")
    v2 = P.verificar_livro(g.livro, TETO_AVALIACAO, teto_do_dia)
    saida(f"Verificação posterior do livro: {'OK' if v2['ok'] else 'PROBLEMAS ' + str(v2['problemas'][:3])} | total ${v2['total_usd']:.4f} | por dia {v2['por_dia_usd']}")
    e2 = estado(pasta, agora(), previstas, itens)
    saida(f"Progresso: {e2['feitas']}/{previstas}. " + ("CONCLUÍDO." if e2["feitas"] >= previstas else "Rode de novo depois das 21:00 de Brasília (00:00 UTC), informando o consumo atualizado da produção."))
    (pasta / "progresso.log").open("a", encoding="utf-8").write(f"{agora().isoformat()} feitas={e2['feitas']} total=${v2['total_usd']} ok={v2['ok']}\n")
    return 0 if v2["ok"] else 3
