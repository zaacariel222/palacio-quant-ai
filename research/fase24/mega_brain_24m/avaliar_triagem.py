"""Fase 24-M: triagem de notícias sem IA paga x respostas HISTÓRICAS do ORACLE (Haiku) já registradas na produção.

    python avaliar_triagem.py REUNIOES.json SAIDA.json

Nenhuma chamada nova. Mede, nas reuniões em que o ORACLE respondeu com IA:
- deduplicação: quantos títulos distintos são a mesma notícia (trigramas >= 0,72);
- destaque: das manchetes que o Haiku citou no resumo, quantas a triagem por regras põe entre as 3 mais relevantes;
- assuntos: se os assuntos do resumo do Haiku aparecem entre os assuntos detectados por regras nas manchetes;
- sinal: o que o Haiku devolveu como sinal (para ver se havia algo além de WAIT a reproduzir).
O texto das manchetes não vai para a saída (só contagens).
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "src"))
from palacio.mega_brain import triagem_local as T  # noqa: E402


def nomes(titulo: str) -> set[str]:
    """Nomes próprios e números (sobrevivem à tradução do resumo, que é em português)."""
    palavras = titulo.replace("’", " ").replace("'", " ").split()
    out = set()
    for i, w in enumerate(palavras):
        w = w.strip(".,:;()\"!?")
        if len(w) > 2 and (any(ch.isdigit() for ch in w) or (i > 0 and w[:1].isupper()) or w.isupper()):
            out.add(T.normalizar(w).replace(",", ""))
    return {w for w in out if w and w not in T.PARADAS}


def main(reunioes: Path, saida: Path):
    dados = json.loads(reunioes.read_text(encoding="utf-8"))
    titulos = list(dict.fromkeys(t for m in dados for t in (m.get("noticias") or {}).get("titulos") or []))
    grupos = T.deduplicar([{"title": t, "source": "x", "url": ""} for t in titulos])
    exatos = len({T.identificador({"title": t}) for t in titulos})
    casos, citadas_total, citadas_no_top3, assunto_ok, assunto_n, sinais = 0, 0, 0, 0, 0, Counter()
    for m in dados:
        o = m["oracle"]
        tit = (m.get("noticias") or {}).get("titulos") or []
        if o.get("mode") != "ia" or o.get("status") != "ok" or not tit:
            continue
        casos += 1
        sinais[o.get("signal")] += 1
        resumo = " ".join([o.get("summary") or "", *(o.get("objections") or [])])
        texto = " " + T.normalizar(resumo).replace(",", "") + " "
        citadas = [t for t in tit if (n := nomes(t)) and sum(f" {x}" in texto for x in n) >= min(2, len(n))]
        ranking = sorted(tit, key=lambda t: -T.classificar({"title": t})["relevancia"])[:3]
        citadas_total += len(citadas)
        citadas_no_top3 += sum(t in ranking for t in citadas)
        assuntos_resumo = set(T.classificar({"title": resumo})["assuntos"]) - {"outros"}
        assuntos_regras = {a for t in tit for a in T.classificar({"title": t})["assuntos"]}
        assunto_n += len(assuntos_resumo)
        assunto_ok += len(assuntos_resumo & assuntos_regras)
    acaso_top3 = 3 / 12
    out = {"titulos_distintos": len(titulos), "identificadores_exatos": exatos,
           "grupos_apos_deduplicacao_semantica": len(grupos),
           "duplicatas_semanticas": len(titulos) - len(grupos),
           "reunioes_com_resposta_ia": casos, "sinais_do_haiku": dict(sinais),
           "manchetes_citadas_pelo_haiku": citadas_total,
           "citadas_que_as_regras_poem_no_top3": citadas_no_top3,
           "concordancia_destaque": round(citadas_no_top3 / citadas_total, 3) if citadas_total else None,
           "referencia_ao_acaso_top3": round(acaso_top3, 3),
           "assuntos_do_resumo_detectados_por_regras": round(assunto_ok / assunto_n, 3) if assunto_n else None,
           "limitacoes": ["o Haiku resumia 12 manchetes de uma vez; não há rótulo por manchete para comparar item a item",
                          "'citada' = ao menos 2 nomes próprios ou números do título (1, se o título só tem 1) aparecem no resumo em português",
                          "títulos truncados em 160 caracteres na ata"]}
    saida.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
