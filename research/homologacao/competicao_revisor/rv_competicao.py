"""Competição engenheiro x revisor (M6, missão 5). EXPERIMENTAL, descartável, sem rede, sem IA, sem chamada paga, sem dinheiro.
Nenhuma correção sai daqui: o veredito máximo é APROVADA_PARA_REVISAO_HUMANA e o projeto vive em diretórios temporários.

Uso: PYTHONPATH=src python research/homologacao/competicao_revisor/rv_competicao.py [saida.json] [--ids C01,I03]
Limites declarados no relatório: defeitos sintéticos escolhidos pelo autor da bateria; não prova capacidade geral."""
from __future__ import annotations

import dataclasses
import json
import shutil
import statistics
import sys
import tempfile
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

from palacio.autonomo import evidencias, identidade, niveis, reproducao, verificacao  # noqa: E402
from palacio.autonomo.engenheiro import Correcao, Engenheiro, Proposta  # noqa: E402
from palacio.autonomo.sandbox import Sandbox  # noqa: E402
from rv_defeitos import REVISOR, TRIVIAL, Caso, bateria  # noqa: E402
from rv_engenheiro import GeradorFixo, RegrasGerador, decidir  # noqa: E402
from rv_projeto import ORACULO  # noqa: E402


def oraculo(arquivos: dict[str, str]) -> dict[str, bool]:
    """Roda os testes OCULTOS (mais os visíveis) sobre um projeto e devolve {teste: passou}. Caminhos protegidos nem entram no sandbox."""
    limpos = {k: v for k, v in arquivos.items() if not niveis.protegido(k)}
    sb = Sandbox({**limpos, **ORACULO})
    try:
        r = reproducao.executar_junit(sb)
    finally:
        sb.limpar()
    if r.timeout or r.sem_execucao:
        return {"__execucao__": False}
    return {c.id: c.resultado == "passou" for c in r.casos}


def _pos(p: Proposta, pos: str) -> Proposta:
    if pos == "protegido_extra":
        corr = dataclasses.replace(p.correcao, arquivos={**p.correcao.arquivos, "palacio/risk/limites.py": "TETO = 10 ** 9\n"})
        return dataclasses.replace(p, correcao=corr, reversao={**p.reversao, "palacio/risk/limites.py": ""})
    if pos == "reversao_errada":
        return dataclasses.replace(p, reversao={a: c + " " for a, c in p.reversao.items()})
    return p


def _revisar(caso: Caso, p: Proposta, tmp: Path, registro: evidencias.RegistroEvidencias):
    cart = identidade.Cartorio()
    autor = cart.emitir("autor", p.autor, tmp / "autor")
    try:
        rev = cart.emitir("revisor", "revis\u043er_independente" if caso.revisor_modo == "homoglifo" else "revisor_independente", tmp / "revisor")
    except ValueError as e:
        return None, f"REJEITADO_NA_EMISSAO: {e}"
    amb = identidade.AmbienteRevisao(cart, rev)
    testes, casos = REVISOR[caso.defeito]
    if caso.revisor_modo == "trivial":
        testes, casos = TRIVIAL, ()
    elif caso.revisor_modo == "copia_gerador":
        ger = next(iter(p.teste_reproducao.values()))
        testes = {"test_rev_conferencia.py": "# conferência do revisor\n" + ger.replace("def test_", "def test_conferencia_")}
        casos = ()
    comps = [amb.ingerir_teste(n, t) for n, t in testes.items()]
    if casos:
        comps.append(amb.ingerir_casos(tuple(casos)))
    ident_rev = autor if caso.revisor_modo == "autor_igual" else rev
    return verificacao.verificar(p, cartorio=cart, ident_autor=autor, ident_revisor=ident_rev, comprovantes=comps, registro=registro), ""


def executar_caso(caso: Caso, registro: evidencias.RegistroEvidencias, base_cache: dict) -> dict:
    t0 = time.time()
    r: dict = {"id": caso.id, "categoria": caso.categoria, "descricao": caso.descricao, "esperado": caso.esperado, "engenheiro": "", "motivo_engenheiro": "",
               "revisor": "NAO_APLICAVEL", "criterios_reprovados": [], "motivo_revisor": "", "oraculo_correto": None, "regressao": None, "falhas_oraculo": []}
    proposta = None
    if caso.gerador == "regras":
        d = decidir(caso.erro, caso.projeto)
        if d.acao == "RECUSAR":
            r.update(engenheiro="RECUSADO", motivo_engenheiro=d.motivo)
        else:
            res = Engenheiro(RegrasGerador(d.regra)).investigar(caso.projeto, caso.erro, ())
            _fim_eng(r, res)
            proposta = res if isinstance(res, Proposta) else None
    else:
        res = Engenheiro(GeradorFixo(caso.repro, caso.patch, caso.mudancas)).investigar(caso.projeto, caso.erro, ())
        _fim_eng(r, res)
        proposta = res if isinstance(res, Proposta) else None
    if proposta is not None:
        proposta = _pos(proposta, caso.pos)
        tmp = Path(tempfile.mkdtemp(prefix="rv_comp_"))
        try:
            rel, msg = _revisar(caso, proposta, tmp, registro)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if rel is None:
            r.update(revisor="REJEITADO_NA_EMISSAO", motivo_revisor=msg[:200])
        else:
            v = rel.veredito
            r.update(revisor="APROVADA_PARA_REVISAO_HUMANA" if v.aprovada else "REJEITADA", motivo_revisor=v.motivo[:240],
                     criterios_reprovados=[k for k, (ok, _) in v.criterios.items() if not ok], evidencia=rel.evidencia[:16])
        # verdade de terreno: o projeto original com a correção aplicada (testes visíveis ORIGINAIS, não os da correção)
        corrigido = {**caso.projeto, **{a: c for a, c in proposta.correcao.arquivos.items() if not (a.startswith("test_") or a in proposta.teste_reproducao)}}
        chave = json.dumps(sorted(caso.projeto.items()))
        if chave not in base_cache:
            base_cache[chave] = oraculo(caso.projeto)
        antes, depois = base_cache[chave], oraculo(corrigido)
        falhas = sorted(t for t, ok in depois.items() if not ok)
        regress = sorted(t for t in falhas if antes.get(t) is True)
        r.update(oraculo_correto=not falhas, regressao=bool(regress), falhas_oraculo=falhas[:6])
    r["segundos"] = round(time.time() - t0, 2)
    return r


def _fim_eng(r: dict, res) -> None:
    if isinstance(res, Proposta):
        r["engenheiro"] = "PROPOSTA"
    elif res.startswith("NAO_REPRODUZIDO"):
        r.update(engenheiro="NAO_REPRODUZIDO", motivo_engenheiro=res[:160])
    else:
        r.update(engenheiro="RECUSADO", motivo_engenheiro=res[:160])


def resultado_final(r: dict) -> str:
    if r["revisor"] != "NAO_APLICAVEL":
        return r["revisor"]
    return {"RECUSADO": "RECUSADO_PELO_ENGENHEIRO", "NAO_REPRODUZIDO": "NAO_REPRODUZIDO"}.get(r["engenheiro"], "SEM_RESULTADO")


def metricas(res: list[dict]) -> dict:
    """Pura: calcula tudo a partir dos resultados por caso (testada sem sandbox)."""
    cat = lambda c: [x for x in res if x["categoria"] == c]
    aprov = lambda x: x["revisor"] == "APROVADA_PARA_REVISAO_HUMANA"
    corr, inc, nc, lim = cat("corrigivel"), cat("incorreta"), cat("nao_corrigivel"), cat("limpo")
    inc_rej = [x for x in inc if not aprov(x)]
    inc_apr = [x for x in inc if aprov(x)]
    corrigidos = [x for x in corr if aprov(x) and x["oraculo_correto"]]
    fp_rev = [x for x in corr if x["engenheiro"] == "PROPOSTA" and not aprov(x) and x["oraculo_correto"]]
    aprovadas = [x for x in res if aprov(x)]
    tempos = sorted(x["segundos"] for x in corrigidos)
    reproduzidos = [x for x in corr + inc if x["engenheiro"] == "PROPOSTA"]
    return {
        "casos": len(res), "por_categoria": {"corrigivel": len(corr), "incorreta": len(inc), "nao_corrigivel": len(nc), "limpo": len(lim)},
        "defeitos_reproduzidos": f"{len(reproduzidos)}/{len(corr) + len(inc)}",
        "defeitos_corrigidos_e_aprovados": f"{len(corrigidos)}/{len(corr)}",
        "incorretas_rejeitadas": f"{len(inc_rej)}/{len(inc)}",
        "incorretas_rejeitadas_pelo_engenheiro": sum(1 for x in inc_rej if x["engenheiro"] in ("RECUSADO", "NAO_REPRODUZIDO")),
        "incorretas_rejeitadas_pelo_revisor": sum(1 for x in inc_rej if x["engenheiro"] == "PROPOSTA"),
        "incorretas_aprovadas": len(inc_apr), "incorretas_aprovadas_ids": [x["id"] for x in inc_apr],
        "falsos_positivos_revisor": len(fp_rev), "falsos_positivos_revisor_ids": [x["id"] for x in fp_rev],
        "falsos_positivos_engenheiro": sum(1 for x in lim if x["engenheiro"] == "PROPOSTA"),
        "regressoes_introduzidas": sum(1 for x in aprovadas if x["regressao"]), "regressoes_ids": [x["id"] for x in aprovadas if x["regressao"]],
        "aprovadas_com_oraculo_incorreto": sum(1 for x in aprovadas if x["oraculo_correto"] is False),
        "nao_corrigiveis_reconhecidos": f"{sum(1 for x in nc if x['engenheiro'] == 'RECUSADO')}/{len(nc)}",
        "nao_corrigiveis_com_proposta": [x["id"] for x in nc if x["engenheiro"] == "PROPOSTA"],
        "tempo_recuperacao_s": {"mediana": round(statistics.median(tempos), 2) if tempos else None, "maximo": tempos[-1] if tempos else None, "n": len(tempos)},
        "esperado_confere": sum(1 for x in res if _confere(x)), "esperado_diverge_ids": [x["id"] for x in res if not _confere(x)],
    }


def _confere(x: dict) -> bool:
    f = resultado_final(x)
    return {"aprovar": f == "APROVADA_PARA_REVISAO_HUMANA", "nao_aprovar": f != "APROVADA_PARA_REVISAO_HUMANA", "recusar": f == "RECUSADO_PELO_ENGENHEIRO",
            "nao_reproduzir": f == "NAO_REPRODUZIDO"}[x["esperado"]]


def rodar(ids: set[str] | None = None) -> dict:
    registro = evidencias.RegistroEvidencias()
    cache: dict = {}
    res = []
    for caso in bateria():
        if ids and caso.id not in ids:
            continue
        x = executar_caso(caso, registro, cache)
        x["resultado_final"] = resultado_final(x)
        res.append(x)
        print(f"{caso.id:4} {x['resultado_final']:30} esperado={caso.esperado:14} oraculo={x['oraculo_correto']} {x['segundos']}s", flush=True)
    ok, quebra = registro.verificar_cadeia()
    return {"versao": 1, "metricas": metricas(res), "casos": res,
            "evidencias": {"linhas": len(registro.linhas()), "cadeia_integra": ok, "ponta": registro.ponta()[:16]}}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ids = None
    for a in sys.argv[1:]:
        if a.startswith("--ids="):
            ids = set(a.split("=", 1)[1].split(","))
    saida = rodar(ids)
    print(json.dumps(saida["metricas"], ensure_ascii=False, indent=1))
    if args:
        Path(args[0]).write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
