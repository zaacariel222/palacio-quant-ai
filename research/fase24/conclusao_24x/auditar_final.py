"""24-X, auditoria final: sondas que tentam reprovar as correções. Sem rede, sem IA; carteiras e memórias temporárias.

Uso (na raiz do repositório): python research/fase24/conclusao_24x/auditar_final.py
Cada linha diz o que foi observado; "FALHA" = o defeito se reproduz.
"""
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RAIZ = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "tests")]

from conftest import order, quote  # noqa: E402
from palacio.coletivo import diario, memoria_erros as ME  # noqa: E402
from palacio.coletivo.memoria import Memoria  # noqa: E402
from palacio.schemas import Action, utcnow  # noqa: E402
from test_access import make  # noqa: E402


def rel(nome, falhou, detalhe=""):
    print(f"{'FALHA' if falhou else 'ok   '} {nome} {detalhe}")


def servico(preco):
    s = make(Path(tempfile.mkdtemp()))
    s._quote = lambda symbol, candles=None: quote(preco[0], at=utcnow(), symbol=symbol)[symbol]
    return s


def conselho(s, action=Action.BUY):
    now = utcnow()
    s._replicar({"decision": order(action, qty="1", now=now).model_dump(mode="json")}, "BTCUSDT", None,
                quote("100", at=now), now)


def p1_conta_corrompida_derruba_stop_do_sistema():
    preco = ["100"]
    s = servico(preco)
    now = utcnow()
    with s.writer():
        _, fill = s.broker.execute(order(qty="1", now=now), quote("100", at=now), now)
    (s.contas.pasta / "0000.db").write_bytes(b"isto nao e sqlite" * 100)
    preco[0] = "50"
    try:
        s.protect()
        erro = ""
    except Exception as exc:
        erro = f"{type(exc).__name__}"
    rel("P1 arquivo de UMA conta corrompido impede o stop-loss do SISTEMA",
        bool(fill) and bool(s.broker.snapshot().positions), f"(exceção={erro or 'nenhuma'}, compra={bool(fill)})")


def p2_retomar_libera_conta_com_livro_divergente():
    preco = ["100"]
    s = servico(preco)
    conta = s.contas.de("conta-a")
    conselho(s)
    conta.store.put("broker", {"portfolio": {**conta.store.get("broker")["portfolio"], "cash": "999999"}})
    conta.broker.reload()
    antes = conta.store.get("halt", False)
    s.resume()
    rel("P2 resume do sistema libera conta parada por reconciliação divergente, sem reconciliar",
        antes and not conta.store.get("halt", False) and conta.broker.reconcile() is not None,
        f"(parada antes={antes}, parada depois={conta.store.get('halt')}, divergência={conta.broker.reconcile()!r})")


def p3_parada_durante_a_recotacao():
    preco = ["100"]
    s = servico(preco)
    conta = s.contas.de("conta-a")
    original = s._requote

    def requote(symbol, candles):
        s.emergency_stop("durante-a-recotacao", liquidate=True)
        s.protect()                       # vigilância: conta vazia, apaga o pedido de liquidação
        return original(symbol, candles)

    s._requote = requote
    conselho(s)
    s.protect()
    rel("P3 parada acionada durante a recotação não impede a compra na conta (e a liquidação já foi apagada)",
        bool(conta.broker.snapshot().positions), f"(sistema parado={s.store.get('halt')})")


def p4_falha_numa_conta_interrompe_as_demais():
    preco = ["100"]
    s = servico(preco)
    a, b = s.contas.de("conta-a"), s.contas.de("conta-b")
    conselho(s)
    primeira, outra = s.contas.todas()[0], s.contas.todas()[1]

    def quebrado(*_):
        raise OSError("disco")
    primeira.store.put = quebrado
    try:
        s.emergency_stop("t", liquidate=True)
        erro = ""
    except Exception as exc:
        erro = type(exc).__name__
    rel("P4 erro ao gravar numa conta deixa as seguintes sem pedido de liquidação",
        not outra.store.get("liquidate", False), f"(exceção={erro})")
    assert a and b


def mem_base(**k):
    base = dict(id="x1", agente="TREND", versao="v1", decidido_em="2026-12-01T00:00:00", contexto="lateral",
                evidencias=(("sinal", "2026-12-01T00:00:00"),), decisao="BUY", observado_em="2026-12-02T00:00:00",
                resultado="preço voltou", categoria="logico", causa_provavel="c", licao_proposta="L1",
                teste_de_validacao="t", risco_de_regressao="r", reversao="v")
    m = Memoria()
    lic = ME.registrar(m, ME.Erro(**{**base, **k}), "auditor", "2027-12-31")
    return m, lic


def vistas(m, ate="2026-12-10T00:00:00"):
    return [r["texto"] for r in diario.licoes_para_decisao(m, "TREND", ate)]


def memoria():
    # M1: publicação direta por Memoria.publicar com erro já validado, datada ANTES da validação
    m, lic = mem_base()
    m.registrar_validacao("e-x1", "2026-12-03T00:00:00", "outro", 30, 10, 20, 0, "casos")
    m.invalidar(lic, "2026-12-04T00:00:00", "errada")
    m.publicar("forjada", "2026-12-02T12:00:00", "licao", "NUNCA TESTADA", "x", "2026-12-02", "2027-12-31", erro="e-x1")
    m.promover("forjada", "2026-12-05T00:00:00")
    rel("M1 lição retrodatada (publicar direto) herda validação de texto invalidado", "NUNCA TESTADA" in vistas(m))

    # M2: invalida a lição validada e publica outra pelo caminho direto, depois; exige validação nova?
    m, lic = mem_base()
    m.registrar_validacao("e-x1", "2026-12-03T00:00:00", "outro", 30, 10, 20, 0, "casos")
    m.invalidar(lic, "2026-12-04T00:00:00", "errada")
    m.publicar("depois", "2026-12-04T12:00:00", "licao", "NOVA SEM TESTE", "x", "2026-12-04", "2027-12-31", erro="e-x1")
    m.promover("depois", "2026-12-05T00:00:00")
    rel("M2 lição nova pelo caminho direto, após invalidação, herda validação", "NOVA SEM TESTE" in vistas(m))

    # M4: revisor independente por comparação de nome: homógrafo / variações
    m, lic = mem_base()
    m.registrar_validacao("e-x1", "2026-12-03T00:00:00", "auditor\u200b", 30, 10, 20, 0, "x")
    m.promover(lic, "2026-12-04T00:00:00")
    rel("M4 autoaprovação com caractere invisível no nome do revisor", "L1" in vistas(m))

    # M5: validação datada no futuro da promoção (promovida hoje com validação de amanhã)
    m, lic = mem_base()
    m.registrar_validacao("e-x1", "2026-12-20T00:00:00", "outro", 30, 10, 20, 0, "x")
    m.promover(lic, "2026-12-04T00:00:00")
    rel("M5 lição chega à decisão antes da data da validação", "L1" in vistas(m), f"(vistas em 10/12={vistas(m)})")

    # M6: reprovação lançada com data anterior à aprovação (ordem de inserção vs. data)
    m, lic = mem_base()
    m.registrar_validacao("e-x1", "2026-12-05T00:00:00", "outro", 30, 10, 20, 0, "x")
    m.promover(lic, "2026-12-05T01:00:00")
    m.registrar_validacao("e-x1", "2026-12-04T00:00:00", "outro", 30, 10, 5, 0, "replicacao falhou")
    rel("M6 reprovação inserida depois mas datada antes não revoga", "L1" in vistas(m))


if __name__ == "__main__" and "modelos" not in sys.argv:
    for f in (p1_conta_corrompida_derruba_stop_do_sistema, p2_retomar_libera_conta_com_livro_divergente,
              p3_parada_durante_a_recotacao, p4_falha_numa_conta_interrompe_as_demais, memoria):
        try:
            f()
        except Exception as exc:  # uma sonda quebrada não esconde as demais
            print(f"ERRO NA SONDA {f.__name__}: {type(exc).__name__}: {exc}")


# ---------- modelos V3: sementes e variações não vistas (python auditar_final.py modelos) ----------

def _nula(familia, semente, n):
    import numpy as np
    g = np.random.default_rng([semente, 977])
    e = g.standard_normal(n)
    r = 0.02 * e
    if familia in ("garch_persistente", "garch_t4"):
        if familia == "garch_t4":
            e = g.standard_t(4, n) / 2 ** 0.5
        v = 0.0004
        for i in range(n):
            r[i] = v ** 0.5 * e[i]
            v = 0.0004 * 0.01 + 0.15 * r[i] ** 2 + 0.84 * v
    elif familia == "salto_de_vol":
        r[n // 2:] *= 4
    elif familia == "vol_em_blocos":
        r *= np.repeat(g.choice([0.3, 3.0], n // 24 + 1), 24)[:n]
    elif familia.startswith("ar_"):
        phi = float(familia[3:])
        for i in range(1, n):
            r[i] += phi * r[i - 1]
    return list(100 * np.exp(np.concatenate([[0.0], np.cumsum(r)])))


def neural():
    from palacio.aprimoramento import neural_v3 as V3
    print("NEURAL V3, 2000 séries por célula, sementes 7000000+")
    for fam in ("garch_persistente", "garch_t4", "salto_de_vol", "vol_em_blocos", "ar_0.2", "ar_-0.2"):
        for n in (300, 1000):
            k = sum(V3.analisar(_nula(fam, 7_000_000 + i, n))["vantagem"] for i in range(2000))
            print(f"  {fam:18s} n={n:5d} vantagem={k / 20:.2f}%")


def volume():
    import importlib.util
    import random
    spec = importlib.util.spec_from_file_location("av", RAIZ / "research/fase24/conclusao_24x/avaliar_volume_v3.py")
    av = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(av)
    p = av.V3.PADRAO
    for ativo in ("BTCUSDT", "ETHUSDT"):
        velas = av.ler(RAIZ.parent / "capcheck/research/data" / f"{ativo}_1h.csv")
        idx = av.indices(velas, "confirmacao")
        r = random.Random(f"auditoria-{ativo}")
        pos = [(s, r.random(), r.choice((1, 2, 3))) for s in sorted(r.sample(idx[:-4], 300))]
        for nome, lo, hi, m in (("como no protocolo", .8, 1.0, 6), ("devolve 60-74%", .6, .74, 6),
                                ("volume 3,9x", .8, 1.0, 3.9)):
            ok = 0
            for s, u, d in pos:
                w = av.injetar(velas[:s + d + 1], s, 6, m, 1, lo + (hi - lo) * u, d)[-800:]
                ok += any(av.V3.padrao_suspeito(w[:len(w) - a], p) for a in range(d, -1, -1))
            print(f"  VOLUME {ativo} {nome}: {ok}/300")


def trend():
    import json
    import numpy as np
    import importlib.util
    spec = importlib.util.spec_from_file_location("at", RAIZ / "research/fase24/conclusao_24x/avaliar_trend_v3.py")
    at = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(at)
    gravado = json.loads((RAIZ / "research/fase24/conclusao_24x/RESULTADO_TREND_V3.json").read_text(encoding="utf-8"))
    rng = np.random.default_rng(99)
    finais = {h: [] for h in at.HIPOTESES}
    for par in at.PARES:
        d = at.ler(RAIZ.parent / "dados24u", par)
        i, j = at.janela(d, at.INICIO_AVALIACAO, at.LIMITE)
        o, c = np.array(d["o"][i:j]), np.array(d["c"][i:j])
        for h in at.HIPOTESES:
            alvo = np.array(at.T.exposicoes(h, d["t"], d["c"])[i - 1:j - 1])
            liq = at.T.simular(list(o), list(c), list(alvo))["curva"][-1] - 1
            ref = gravado["avaliacao"]["por_par"][par]["estrategias"][h]["liquido"]
            # controle alternativo: blocos semanais embaralhados (mesma exposição, giro próximo)
            blocos = np.array_split(alvo, len(alvo) // 28)
            ctl = [at.T.simular(list(o), list(c), list(np.concatenate([blocos[k] for k in rng.permutation(len(blocos))])))
                   ["curva"][-1] - 1 for _ in range(500)]
            finais[h].append(liq)
            print(f"  TREND {par} {h} líquido={liq:+.3f} gravado={ref:+.3f} p95 blocos={np.percentile(ctl, 95):+.3f} "
                  f"percentil={np.mean(np.array(ctl) < liq):.2f} preço max/ini={c.max() / o[0]:.2f}")
    print("  carteira", {h: round(float(np.mean(v)), 3) for h, v in finais.items()})


if __name__ == "__main__" and "modelos" in sys.argv:
    neural()
    volume()
    trend()
