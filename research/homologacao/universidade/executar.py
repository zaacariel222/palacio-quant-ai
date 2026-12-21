"""Universidade dos 24 agentes: reproduz TUDO (determinístico; sem rede, sem IA paga, sem alterar produção). Uso (PYTHONPATH=src):
  PALACIO_DADOS_1D=<pasta CSV diários> PALACIO_CACHE_SINAIS=<pasta .npz de sinais> UNIVERSIDADE_SEMENTE_N6=<semente do avaliador independente> \
     python research/homologacao/universidade/executar.py [pasta_de_dados_da_universidade]
Sem PALACIO_*: o laboratório/redundância ficam 'NÃO EXECUTADO'. Sem semente N6: o nível 6 fica 'NÃO EXECUTADO' (nunca é gerada aqui).
Saídas: docs/homologacao/dados/{universidade,painel_agentes}.json, config/painel_agentes.json, docs/homologacao/UNIVERSIDADE_DOS_AGENTES.md.
A pasta de dados (histórico/memória/recomendações, JSONL append-only) é informada pelo chamador; por padrão, uma pasta temporária descartável."""
import importlib.util as _iu
import json
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "src"))

from palacio.universidade import aprendizado as AP, catalogo as CT, classificacao as CL, painel as PN, redundancia as RD, referencia as RF  # noqa: E402
from palacio.universidade import relatorio as RL  # noqa: E402
from palacio.universidade.historico import HistoricoDecisoes  # noqa: E402
from palacio.universidade.rebaixamento import MaquinaEstados  # noqa: E402

SAIDA = RAIZ / "docs/homologacao/dados"
ESTADO_ORDEM = ("ativo", "observacao", "rebaixado", "suspenso")


def _limpo(x):
    if isinstance(x, dict):
        return {str(k): _limpo(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_limpo(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not np.isfinite(x) else round(float(x), 6)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def _bf_dados():
    import importlib
    spec = _iu.spec_from_file_location("bf_dados", RAIZ / "research/homologacao/baixa_frequencia/dados.py")
    m = _iu.module_from_spec(spec)
    sys.modules["bf_dados"] = m
    spec.loader.exec_module(m)
    return m


def redundancia_real(cache, AG):
    votos, nuc = {a: [] for a in AG.VOZES_COM_SINAL + AG.VOZES_EXTRAS_COM_SINAL}, []
    for ativo in ("BTCUSDT", "ETHUSDT"):
        z = np.load(Path(cache) / f"sinais_{ativo}.npz")
        s = {k: z[k][AG.I0_HORA:] for k in z.files}
        cod = AG.codigos(s)
        for a in votos:
            votos[a] += [int(x) for x in cod[a]]
        nuc += RF.voto_nucleo(s)
    r = RD.analisar(votos, referencia=nuc)
    r["comparacao_com_nucleo"] = {a: RF.comparar(v, nuc) for a, v in votos.items()}
    r["n_horas_por_ativo"] = len(next(iter(votos.values()))) // 2
    return r


def main():
    pasta_dados = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp(prefix="universidade_"))
    cat = CT.carregar_catalogo()
    cfg = json.loads(CT.CAMINHO_CONFIG.read_text("utf-8"))
    dept = {}
    for nome, a in cfg["agentes"].items():
        dept.setdefault(a["departamento"], []).append(nome)
    cache, d1 = os.environ.get("PALACIO_CACHE_SINAIS"), os.environ.get("PALACIO_DADOS_1D")
    lab = red = None
    nota_lab = "NÃO EXECUTADO: defina PALACIO_DADOS_1D e PALACIO_CACHE_SINAIS (dados locais, fora do git)"
    if cache and d1 and Path(cache).is_dir() and Path(d1).is_dir():
        import un_laboratorio as UL
        DD = _bf_dados()
        dados = DD.carregar()
        votos, ohlc, obj, n = UL.carregar_votos(dados, cache)
        deps = {"tecnica": [v for v in UL.VOZES if v in dept.get("tecnica", [])], "quant": [v for v in UL.VOZES if v in dept.get("quant", [])]}
        lab = UL.laboratorio(votos, ohlc, obj, deps)
        lab["departamentos_usados"] = deps
        red = redundancia_real(cache, UL.AG)
        nota_lab = lab["rotulo"]
    semente = os.environ.get("UNIVERSIDADE_SEMENTE_N6")
    bateria = AP.executar_bateria(AP.ALUNOS_CODIGO, semente_n6=int(semente) if semente else None, n_por_particao=40)
    ia = AP.descrever_bateria_ia()
    marg_lab = (lab or {}).get("marginal_por_agente", {})
    # redundância por agente
    redundantes = set()
    if red:
        redundantes = set(red["redundantes_com_referencia"]) | {a for p in red["pares_redundantes"] for a in p["par"]}
    # máquina de estados: 1 período de avaliação por agente (só recomenda; arquivo na pasta informada)
    maq, hist = MaquinaEstados(pasta_dados), HistoricoDecisoes(pasta_dados)
    tempo = json.loads((SAIDA / "tempo_agentes.json").read_text("utf-8"))["ms_por_agente_trabalho_medio"]
    painel, aprend = [], {}
    for nome, ag in cat.items():
        m = marg_lab.get(nome)
        if red and nome in red["vs_referencia"]:
            redf = nome in redundantes
        else:
            redf = None
        marginal_ci = m["media_diaria_pp"] if (m and m["exclui_zero"]) else None           # só pune/premia com confiança estatística
        maq.avaliar_periodo(nome, "universidade_v1", redundante=redf, marginal_liquida_pp=marginal_ci)
        hist.registrar(nome, "avaliacao-periodo-1", 0, "avaliação agregada (sem decisão de mercado)", quando=0, tipo="avaliacao")
        ap = None
        if nome in bateria["agentes"]:
            b = bateria["agentes"][nome]
            licoes = sum(1 for nv in b["niveis"][:5] if nv["licao"]["validada"]) + int(b["licao_agrupada_n1_5"]["validada"])
            ap = {"licoes_validadas": licoes, "niveis_1_5_acima_de_nao_operar": sum(1 for nv in b["niveis"][:5] if nv["supera_nao_operar"])}
            aprend[nome] = ap
        classe, motivo = CL.classificar(maq.estado(nome), bool(redf), nome in bateria["agentes"], m is not None)
        painel.append(PN.entrada(ag, tempo.get(nome), ap, m, classe, motivo, maq.estado(nome)))
    rel = RL.consolidar(cat, lab=marg_lab or None, aprendizado=aprend, redundancia=(red or {}).get("comparacao_com_nucleo"))
    for e in painel:
        e["veredito"] = rel["agentes"][e["agente"]]["veredito"]
    contagem = {c: sum(1 for e in painel if e["classificacao"] == c) for c in CL.CLASSES}
    saida = {"rotulo": "EXPERIMENTAL/SIMULAÇÃO: a Universidade só recomenda; nada é aplicado em produção", "laboratorio": lab or nota_lab,
             "redundancia": red or nota_lab, "aprendizado": bateria, "agentes_ia": ia, "relatorio_por_agente": rel["agentes"], "classificacao_contagem": contagem,
             "historico_hash_ok": hist.verificar()}
    SAIDA.mkdir(parents=True, exist_ok=True)
    (SAIDA / "universidade.json").write_text(json.dumps(_limpo(saida), ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8")
    pj = json.dumps(_limpo({"aviso": "Painel experimental da Universidade. Campo sem dado = null + motivo. Nada aqui altera produção.", "agentes": painel,
                            "classes": list(CL.CLASSES)}), ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    (SAIDA / "painel_agentes.json").write_text(pj, "utf-8")
    (RAIZ / "config/painel_agentes.json").write_text(pj, "utf-8")
    import un_relatorio_md as MD
    (RAIZ / "docs/homologacao/UNIVERSIDADE_DOS_AGENTES.md").write_text(MD.gerar(_limpo(saida), _limpo(painel), cat), "utf-8")
    print(json.dumps(contagem, ensure_ascii=False))


if __name__ == "__main__":
    main()
