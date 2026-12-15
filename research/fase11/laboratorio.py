"""Fase 11 — laboratório de pesquisa contínuo (somente pesquisa; sem credenciais; sem acesso a ordens).

Uso:
  python laboratorio.py congelar --retrato DIR          # uma vez: baixa e congela o histórico
  python laboratorio.py executar --retrato DIR --dados DIR [--n 10000] [--uma-vez]
  python laboratorio.py relatorio --retrato DIR --dados DIR

Fila: para cada ativo e estratégia (exceto caixa e comprar-e-manter, que são referências), Monte Carlo nulo
(10 000) e bootstrap pareado (10 000); para cada ativo, walk-forward com escolha só no treino. Lotes de 250
amostras gravados no SQLite. Entre lotes confere carga, memória e cota de disco e pausa se faltar folga.
SIGTERM: termina o lote atual e sai. Nenhuma estratégia é promovida: o veredito é só um rótulo de pesquisa.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from dados import SIMBOLOS, carregar, congelar  # noqa: E402
from estatistica import bootstrap_pareado, holm, montecarlo_nulo, valor_p  # noqa: E402
from janelas_oos import VERSAO, walk_forward  # noqa: E402
from estrategias import CANDIDATAS  # noqa: E402
from familias import FAMILIA_A, FAMILIA_B, FAMILIAS  # noqa: E402
from familias import VERSAO as VERSAO_FAMILIAS  # noqa: E402
from motor import CUSTO_ADVERSO, CUSTO_OFICIAL, metricas, retornos_liquidos  # noqa: E402
from registro import Registro, agora, versao_codigo  # noqa: E402

LOTE = 250
TESTADAS = [n for n in CANDIDATAS if n not in ("caixa", "comprar_manter")]
_parar = False


def _sinal(*_):
    global _parar
    _parar = True


def folga(dados: Path, cota_mb: float, carga_max: float, mem_min_mb: float) -> str | None:
    try:
        carga = os.getloadavg()[0] / (os.cpu_count() or 1)
        if carga > carga_max:
            return f"carga {carga:.2f} por núcleo"
    except (AttributeError, OSError):
        pass
    try:
        info = dict(l.split(":", 1) for l in Path("/proc/meminfo").read_text().splitlines())
        livre = int(info["MemAvailable"].split()[0]) / 1024
        if livre < mem_min_mb:
            return f"memória livre {livre:.0f} MB"
    except (OSError, KeyError):
        pass
    usado = sum(f.stat().st_size for f in dados.rglob("*") if f.is_file()) / 2**20
    if usado > cota_mb:
        raise SystemExit(f"cota de disco excedida: {usado:.0f} MB > {cota_mb:.0f} MB")
    return None


def especificacoes(n: int):
    for s in SIMBOLOS:
        for e in TESTADAS:
            yield {"tipo": "montecarlo", "simbolo": s, "estrategia": e, "n": n, "semente": 11, "custo": CUSTO_OFICIAL}
            yield {"tipo": "bootstrap", "simbolo": s, "estrategia": e, "n": n, "semente": 7, "bloco": 20,
                   "custo": CUSTO_OFICIAL}
        yield {"tipo": "walkforward", "versao_janelas": VERSAO, "simbolo": s, "treino_min": 730, "teste": 90, "custo": CUSTO_OFICIAL}
    # Fase 12: depois de TODAS as especificações da Fase 11 (que continuam idênticas, sem refazer nada).
    for s in SIMBOLOS:
        for e in FAMILIAS:
            yield {"tipo": "montecarlo", "simbolo": s, "estrategia": e, "n": n, "semente": 11, "custo": CUSTO_OFICIAL,
                   "versao_familias": VERSAO_FAMILIAS}
            yield {"tipo": "bootstrap", "simbolo": s, "estrategia": e, "n": n, "semente": 7, "bloco": 20,
                   "custo": CUSTO_OFICIAL, "versao_familias": VERSAO_FAMILIAS}


def observado(fech, custo):
    out = {}
    for nome, f in {**CANDIDATAS, **FAMILIAS}.items():
        pos = f(fech)
        out[nome] = metricas(retornos_liquidos(fech, pos, custo), pos).dict()
    return out


def rodar(spec, chave, reg: Registro, fech, args) -> bool:
    if spec["tipo"] == "walkforward":
        res = walk_forward(fech, CANDIDATAS, spec["treino_min"], spec["teste"], spec["custo"])
        reg.concluir(chave, res)
        return True
    estrat = FAMILIAS[spec["estrategia"]] if "versao_familias" in spec else CANDIDATAS[spec["estrategia"]]
    g_est = retornos_liquidos(fech, estrat(fech), spec["custo"])
    g_ref = retornos_liquidos(fech, CANDIDATAS["comprar_manter"](fech), spec["custo"])
    feitos = reg.feitos(chave)
    while feitos < spec["n"]:
        if _parar:
            return False
        motivo = folga(args.dados, args.cota_mb, args.carga_max, args.mem_min_mb)
        if motivo:
            print(f"{agora()} pausa: {motivo}", flush=True)
            time.sleep(60)
            continue
        q = min(LOTE, spec["n"] - feitos)
        t0 = time.time()
        if spec["tipo"] == "montecarlo":
            vals = montecarlo_nulo(fech, estrat, feitos, q, spec["semente"], spec["custo"])
        else:
            vals = bootstrap_pareado(g_est, g_ref, feitos, q, spec["semente"], spec["bloco"])
        reg.gravar_lote(chave, feitos, vals)
        feitos += q
        print(f"{agora()} {spec['tipo']} {spec['simbolo']} {spec['estrategia']}: {feitos}/{spec['n']} "
              f"({time.time() - t0:.1f}s/lote)", flush=True)
    vals = np.array(reg.valores(chave))
    if spec["tipo"] == "montecarlo":
        obs = float(np.prod(1 + g_est) - 1)
        res = {"observado": obs, "p": valor_p(obs, vals), "nulo_p5": float(np.percentile(vals, 5)),
               "nulo_p50": float(np.percentile(vals, 50)), "nulo_p95": float(np.percentile(vals, 95)), "n": len(vals)}
    else:
        d_ret, d_sh = vals[:, 0], vals[:, 1]
        res = {"dif_retorno_p5": float(np.percentile(d_ret, 5)), "dif_retorno_p50": float(np.percentile(d_ret, 50)),
               "dif_retorno_p95": float(np.percentile(d_ret, 95)), "dif_sharpe_p5": float(np.percentile(d_sh, 5)),
               "dif_sharpe_p95": float(np.percentile(d_sh, 95)), "prob_sharpe_maior": float(np.mean(d_sh > 0)),
               "n": len(vals)}
    reg.concluir(chave, res)
    return True


def vereditos(reg: Registro, retrato_sha: str, n: int, familia: dict | None = None) -> dict:
    """Sem `familia`: Fase 11 (como antes). Com `familia`: Holm só dentro dela (famílias pré-declaradas)."""
    mc, bs = {}, {}
    for spec in especificacoes(n):
        if spec["tipo"] == "walkforward" or ("versao_familias" in spec) != (familia is not None):
            continue
        if familia is not None and spec["estrategia"] not in familia:
            continue
        r = reg.resultado(reg.chave(spec, retrato_sha))
        if r is None:
            return {}
        (mc if spec["tipo"] == "montecarlo" else bs)[f"{spec['simbolo']}:{spec['estrategia']}"] = r
    ajust = holm({k: v["p"] for k, v in mc.items()})
    out = {}
    for k in mc:
        p, prob = ajust[k], bs[k]["prob_sharpe_maior"]
        if p < 0.05 and prob >= 0.95:
            v = "candidata_a_teste_prospectivo"
        elif p >= 0.05 and prob < 0.5:
            v = "rejeitada"
        else:
            v = "inconclusiva"
        out[k] = {"p_bruto": mc[k]["p"], "p_holm": p, "prob_sharpe_maior_que_comprar_manter": prob, "veredito": v}
    return out


def relatorio(args) -> Path:
    man = json.loads((args.retrato / "manifesto.json").read_text())
    reg = Registro(args.dados / "laboratorio.db")
    hoje = datetime.now(timezone.utc).date().isoformat()
    specs = list(especificacoes(args.n))
    concl = sum(1 for s in specs if reg.resultado(reg.chave(s, man["sha256_retrato"])) is not None)
    sims = sum(reg.feitos(reg.chave(s, man["sha256_retrato"])) for s in specs if s["tipo"] != "walkforward")
    total = sum(s["n"] for s in specs if s["tipo"] != "walkforward")
    ver = vereditos(reg, man["sha256_retrato"], args.n)
    linhas = [f"# Laboratório — {hoje}", "", f"Retrato: `{man['sha256_retrato'][:16]}` ({man['criado_em'][:10]}) · "
              f"código `{versao_codigo()}` · custo oficial {CUSTO_OFICIAL:.2%}/lado, adverso {CUSTO_ADVERSO:.2%}/lado",
              "", f"- Experimentos concluídos: {concl} de {len(specs)}",
              f"- Simulações gravadas: {sims} de {total} ({sims / total:.1%})",
              f"- Registro: {reg.resumo()}", f"- Custo de API: US$ 0 (nenhuma chamada paga)", ""]
    try:
        linhas.append(f"- Carga da VPS: {os.getloadavg()[0]:.2f} · núcleos {os.cpu_count()}")
    except (AttributeError, OSError):
        pass
    linhas += ["", "## Resultado observado no histórico (100% do capital, custos inclusos)", "",
               "| Ativo | Estratégia | Retorno total | CAGR | Drawdown máx. | Sharpe | Exposição | Retorno c/ custo adverso |",
               "|---|---|---|---|---|---|---|---|"]
    for s in SIMBOLOS:
        fech, datas, _ = carregar(args.retrato, s)
        of, adv = observado(fech, CUSTO_OFICIAL), observado(fech, CUSTO_ADVERSO)
        for e, m in of.items():
            linhas.append(f"| {s} {datas[0]}→{datas[-1]} | {e} | {m['retorno_total']:+.1%} | {m['cagr']:+.1%} | "
                          f"{m['drawdown_max']:.1%} | {m['sharpe']:.2f} | {m['exposicao']:.0%} | {adv[e]['retorno_total']:+.1%} |")
    linhas += ["", "## Walk-forward (escolha só no treino, inclui caixa; testes de 90 dias concatenados)", ""]
    for s in SIMBOLOS:
        r = reg.resultado(reg.chave({"tipo": "walkforward", "versao_janelas": VERSAO, "simbolo": s, "treino_min": 730, "teste": 90,
                                     "custo": CUSTO_OFICIAL}, man["sha256_retrato"]))
        if r and r["oos"]:
            esc = {}
            for d in r["dobras"]:
                esc[d["escolhida"]] = esc.get(d["escolhida"], 0) + 1
            linhas.append(f"- {s}: fora da amostra {r['oos']['retorno_total']:+.1%} (Sharpe {r['oos']['sharpe']:.2f}, "
                          f"DD {r['oos']['drawdown_max']:.1%}) vs comprar-e-manter {r['comprar_manter_oos']['retorno_total']:+.1%} "
                          f"(DD {r['comprar_manter_oos']['drawdown_max']:.1%}); escolhas: {esc}")
        else:
            linhas.append(f"- {s}: pendente")
    linhas += ["", "## Vereditos (Holm sobre todas as estratégias × ativos; nenhum é promovido automaticamente)", ""]
    if ver:
        linhas += ["| Ativo:estratégia | p bruto | p Holm | P(Sharpe > comprar-e-manter) | Veredito |", "|---|---|---|---|---|"]
        linhas += [f"| {k} | {v['p_bruto']:.4f} | {v['p_holm']:.4f} | {v['prob_sharpe_maior_que_comprar_manter']:.2f} | "
                   f"{v['veredito']} |" for k, v in sorted(ver.items())]
    else:
        linhas.append("Ainda há experimentos em andamento.")
    fam = {}
    for nome, familia in (("A — novas famílias", FAMILIA_A), ("B — robustez da SMA 10/30", FAMILIA_B)):
        fam[nome] = vereditos(reg, man["sha256_retrato"], args.n, familia)
        linhas += ["", f"## Fase 12 — família {nome} (Holm dentro da família; nada é promovido)", ""]
        if fam[nome]:
            linhas += ["| Ativo:estratégia | p bruto | p Holm | P(Sharpe > comprar-e-manter) | Veredito |", "|---|---|---|---|---|"]
            linhas += [f"| {k} | {v['p_bruto']:.4f} | {v['p_holm']:.4f} | {v['prob_sharpe_maior_que_comprar_manter']:.2f} | "
                       f"{v['veredito']} |" for k, v in sorted(fam[nome].items())]
        else:
            linhas.append("Ainda há experimentos em andamento.")
    destino = args.dados / "relatorios"
    destino.mkdir(exist_ok=True)
    (destino / f"{hoje}.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    (destino / f"{hoje}.json").write_text(json.dumps({"vereditos": ver, "familias_fase12": fam, "concluidos": concl, "simulacoes": sims}, indent=2))
    return destino / f"{hoje}.md"


def executar(args) -> None:
    signal.signal(signal.SIGTERM, _sinal)
    man = json.loads((args.retrato / "manifesto.json").read_text())
    reg = Registro(args.dados / "laboratorio.db")
    precos = {s: carregar(args.retrato, s)[0] for s in SIMBOLOS}         # confere sha de cada arquivo
    ultimo_relatorio = None
    while not _parar:
        for spec in especificacoes(args.n):
            chave, estado = reg.abrir(spec, man["sha256_retrato"])
            if estado == "concluido":
                continue
            if not rodar(spec, chave, reg, precos[spec["simbolo"]], args):
                break
        hoje = datetime.now(timezone.utc).date()
        if ultimo_relatorio != hoje and not _parar:
            print(f"{agora()} relatório: {relatorio(args)}", flush=True)
            ultimo_relatorio = hoje
        if args.uma_vez:
            break
        for _ in range(600):                                              # ocioso: 1 h, interrompível
            if _parar:
                break
            time.sleep(6)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("acao", choices=["congelar", "executar", "relatorio"])
    ap.add_argument("--retrato", type=Path, required=True)
    ap.add_argument("--dados", type=Path, default=Path("laboratorio"))
    ap.add_argument("--n", type=int, default=10_000)
    ap.add_argument("--uma-vez", action="store_true")
    ap.add_argument("--cota-mb", type=float, default=float(os.environ.get("LAB_COTA_MB", 1024)))
    ap.add_argument("--carga-max", type=float, default=float(os.environ.get("LAB_CARGA_MAX", 0.85)))
    ap.add_argument("--mem-min-mb", type=float, default=float(os.environ.get("LAB_MEM_MIN_MB", 500)))
    args = ap.parse_args(argv)
    if args.acao == "congelar":
        print(json.dumps(congelar(args.retrato), indent=2))
        return
    args.dados.mkdir(parents=True, exist_ok=True)
    if args.acao == "relatorio":
        print(relatorio(args))
    else:
        executar(args)


if __name__ == "__main__":
    main()
