"""Mede (em relógio SIMULADO) detecção, recuperação, taxa de recuperação automática e necessidade de intervenção humana,
para falha individual de cada um dos 24 agentes e para falhas coletivas. Procedimentos reais da 24-O; ações simuladas (nada toca a VPS)."""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.autonomo.autorrecuperacao import Autorrecuperacao, Procedimento, Sintoma  # noqa: E402
from palacio.autonomo.incidentes import MemoriaIncidentes  # noqa: E402
from palacio.resiliencia import monitor as M  # noqa: E402


class Rel:
    t = 0.0

    def __call__(self):
        return self.t


def montar(falhas_ate: dict):
    rel = Rel()
    mem = MemoriaIncidentes(clock=rel)
    estado = {"tentativas": {}}

    def fabrica(proc_id):
        def acao(s):
            rel.t += 2.0
            estado["tentativas"][s.agente] = estado["tentativas"].get(s.agente, 0) + 1
        def validar(s):
            return estado["tentativas"].get(s.agente, 0) > falhas_ate.get(s.agente, 0)
        def reverter(s):
            rel.t += 1.0
        return Procedimento(proc_id, proc_id, 3, acao, validar, reverter, 30.0)
    procs = [fabrica(p) for p in ("reconectar_dependencia", "reexecutar_ciclo_idempotente", "restaurar_checkpoint")]
    return Autorrecuperacao(mem, procs, "24o-v1", clock=rel, dormir=lambda s: setattr(rel, "t", rel.t + s)), mem, rel


linhas = []
# 1) falha individual transitória de cada agente (passa na 2ª tentativa)
for a in M.INVENTARIO:
    ar, mem, rel = montar({a: 1})
    r = ar.tratar(Sintoma(a, "DEGRADED", erro="Timeout na API"))
    linhas.append({"cenario": "falha_individual_transitoria", "agente": a, "resolvido": r.resolvido, "tentativas": r.tentativas,
                   "recuperacao_s": r.duracao_s, "escalonado": r.escalonado, "tokens_gastos": 0})
# 2) dependência indisponível (cada dependência) — passa na 1ª
deps = sorted({d for p in M.INVENTARIO.values() for d in p.dependencias})
for d in deps:
    alvo = next(a for a, p in M.INVENTARIO.items() if d in p.dependencias)
    ar, mem, rel = montar({})
    r = ar.tratar(Sintoma(alvo, "BLOCKED", dependencia=d))
    linhas.append({"cenario": f"dependencia_indisponivel:{d}", "agente": alvo, "resolvido": r.resolvido, "tentativas": r.tentativas,
                   "recuperacao_s": r.duracao_s, "escalonado": r.escalonado, "tokens_gastos": 0})
# 3) resposta malformada e arquivo corrompido
for cen, s in (("resposta_malformada", Sintoma("PULSE", "DEGRADED", qualidade="formato_invalido")),
               ("estado_corrompido", Sintoma("SENTINEL", "DEGRADED", erro="checkpoint corrompido"))):
    ar, mem, rel = montar({})
    r = ar.tratar(s)
    linhas.append({"cenario": cen, "agente": s.agente, "resolvido": r.resolvido, "tentativas": r.tentativas, "recuperacao_s": r.duracao_s,
                   "escalonado": r.escalonado, "tokens_gastos": 0})
# 4) casos que NÃO devem ser resolvidos sozinhos (medimos o escalonamento correto)
ar, mem, rel = montar({"ORACLE": 99})                       # nunca valida
r1 = ar.tratar(Sintoma("ORACLE", "BLOCKED", dependencia="api_ia"))
r2 = ar.tratar(Sintoma("ORACLE", "BLOCKED", dependencia="api_ia"))     # recorrência: não repete o que falhou
nao_resolviveis = [
    {"cenario": "tentativas_repetidas_sem_sucesso", "agente": "ORACLE", "resolvido": r1.resolvido, "tentativas": r1.tentativas, "escalonado": r1.escalonado,
     "recuperacao_s": r1.duracao_s, "tokens_gastos": 0},
    {"cenario": "recorrencia_nao_repete_procedimento_que_falhou", "agente": "ORACLE", "resolvido": r2.resolvido, "tentativas": r2.tentativas,
     "escalonado": r2.escalonado, "recuperacao_s": r2.duracao_s, "tokens_gastos": 0}]
ar, mem3, rel = montar({})
r3 = ar.tratar(Sintoma("ATLAS", "DEGRADED", erro="erro nunca visto"))
nao_resolviveis.append({"cenario": "causa_desconhecida", "agente": "ATLAS", "resolvido": r3.resolvido, "tentativas": 0, "escalonado": r3.escalonado,
                        "recuperacao_s": 0, "tokens_gastos": 0})
ar, mem4, rel = montar({})
r4 = ar.tratar(Sintoma("ORACLE", "DEGRADED", qualidade="tokens"))        # cota esgotada: sem procedimento VERDE possível (aumentar orçamento é VERMELHO)
nao_resolviveis.append({"cenario": "cota_esgotada", "agente": "ORACLE", "resolvido": r4.resolvido, "tentativas": 0, "escalonado": r4.escalonado,
                        "recuperacao_s": 0, "tokens_gastos": 0})

resolviveis = linhas
ok = sum(1 for l in resolviveis if l["resolvido"])
saida = {
    "relogio": "SIMULADO",
    "casos_resolviveis": len(resolviveis), "resolvidos_sozinhos": ok, "percentual_recuperacao_automatica": round(100 * ok / len(resolviveis), 1),
    "tempo_medio_recuperacao_s": round(sum(l["recuperacao_s"] for l in resolviveis) / len(resolviveis), 1),
    "tempo_maximo_recuperacao_s": max(l["recuperacao_s"] for l in resolviveis),
    "tempo_de_deteccao": "≤ 1 ciclo (1800 s): o agente é observado a cada execução; atrasos além disso viram DEGRADED/OFFLINE pelo monitor",
    "custo_por_recuperacao": "0 tokens, US$ 0 (procedimentos determinísticos; IA só no engenheiro, que não roda sem autorização)",
    "casos_que_exigem_humano_ou_engenheiro": [l | {"escalonado_para": l["escalonado"]} for l in nao_resolviveis],
    "incidentes_recorrentes_registrados": mem.resumo() | {"nota": "memória do último cenário individual"},
    "detalhe": resolviveis + nao_resolviveis,
}
Path(__file__).with_name("RESULTADO_RESILIENCIA.json").write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
print({k: v for k, v in saida.items() if k != "detalhe"})
