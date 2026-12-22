"""E1 fatorial: DRY-RUN completo (PEND-CLD-011). Sem rede, sem SDK, sem chave, sem chamada paga.

Monta cada chamada (braco, item, agente, prompt), confere o hash do protocolo e o preco verificado em documentacao oficial, prova isolamento
stateless entre bracos, estima tokens localmente (caracteres/3 com margem) e calcula custo MAXIMO conservador por chamada/braco/desenho. BLOQUEIA
(excecao + codigo de saida 2) se: hash do protocolo diverge; preco ausente/NAO_VERIFICADO/divergente do yaml e do protocolo; itens divergem do
hash congelado; custo maximo estimado excede os tetos duros (US$ 0,50/dia e US$ 5/mes). A Guarda de custos (pago_t.py) e lida SO por AST
(nenhuma importacao, nada e executado ou alterado).

Uso:  python e1f_dryrun.py [--desenho PILOTO_A_B_C_F|...|todos] [--producao-hoje X] [--producao-mes X] [--json SAIDA.json] [--md SAIDA.md]
"""
from __future__ import annotations

import argparse
import ast
import copy
import functools
import hashlib
import json
import math
import random
import sys
from pathlib import Path

import yaml

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[2]
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(RAIZ / "src"))
import e1f_desenho as DS  # noqa: E402

PROTOCOLO = AQUI / "e1f_protocolo.json"
HASH = AQUI / "e1f_protocolo.sha256"
PRECO = AQUI / "e1f_preco_verificado.json"
PAGO_T = RAIZ / "src/palacio/cognicao/pago_t.py"

MARGEM_CHARS = 1.25          # margem sobre caracteres/3 (tokenizador novo ~30% mais tokens; PT-BR ~3 a 4 caracteres por token)
CHARS_POR_TOKEN = 3.0
ENVELOPE_TOKENS = 64         # papeis/estrutura da mensagem (mesmo valor da Guarda)
TETO_DIA_USD = 0.50          # hard caps do proprietario
TETO_MES_USD = 5.0
MARGEM_DIA_USD = 0.10        # reserva para a producao (valor da Guarda)
TOKENS_RESULTADO_FERRAMENTA = 25
EXPRESSOES_POR_ITEM = 3


class Bloqueio(Exception):
    """Dry-run recusa: nada deve ser executado em modo pago."""


class HashDivergente(Bloqueio):
    pass


class PrecoNaoVerificado(Bloqueio):
    pass


class TetoExcedido(Bloqueio):
    pass


class IsolamentoViolado(Bloqueio):
    pass


class ItensDivergentes(Bloqueio):
    pass


# ------------------------------------------------------------------ protocolo e preco
def carregar_protocolo(protocolo: Path = PROTOCOLO, arq_hash: Path = HASH) -> dict:
    b = Path(protocolo).read_bytes()
    esperado = Path(arq_hash).read_text(encoding="ascii").split()[0]
    obtido = hashlib.sha256(b).hexdigest()
    if obtido != esperado:
        raise HashDivergente(f"hash do protocolo nao confere: {obtido} != {esperado}")
    return json.loads(b.decode("utf-8"))


def carregar_preco(protocolo: dict, arq_preco: Path = PRECO, models_yaml: Path | None = None) -> dict:
    """Devolve as tarifas VERIFICADAS ou levanta PrecoNaoVerificado. Exige: arquivo, campos obrigatorios VERIFICADOS, modelo igual ao do protocolo,
    tarifa igual a do protocolo e do config/models.yaml (divergencia = bloqueio, sem editar nada)."""
    arq_preco = Path(arq_preco)
    if not arq_preco.exists():
        raise PrecoNaoVerificado(f"{arq_preco.name} ausente")
    d = json.loads(arq_preco.read_text(encoding="utf-8"))
    campos = d.get("campos", {})
    for nome in d.get("campos_obrigatorios_para_dryrun", []):
        c = campos.get(nome)
        if not c or c.get("status") != "VERIFICADO" or c.get("valor") is None or not c.get("fonte_url") or not c.get("consultado_em"):
            raise PrecoNaoVerificado(f"campo obrigatorio nao verificado: {nome}")
    if not d.get("campos_obrigatorios_para_dryrun"):
        raise PrecoNaoVerificado("lista de campos obrigatorios vazia")
    modelo = protocolo["constantes_em_todos_os_bracos"]["modelo"]
    if campos["modelo_id"]["valor"] != modelo or campos["modelo_existe_ativo"]["valor"] is not True:
        raise PrecoNaoVerificado(f"modelo do protocolo ({modelo}) nao e o verificado ({campos['modelo_id']['valor']}) ou nao esta ativo")
    p = [float(campos["preco_entrada_usd_mtok_ate_100k"]["valor"]), float(campos["preco_saida_usd_mtok_ate_100k"]["valor"])]
    pp = [float(x) for x in protocolo["constantes_em_todos_os_bracos"]["preco_usd_por_mtok_entrada_saida"]]
    if p != pp:
        raise PrecoNaoVerificado(f"tarifa verificada {p} diverge da do protocolo {pp}")
    y = yaml.safe_load(Path(models_yaml or RAIZ / "config/models.yaml").read_text(encoding="utf-8"))["prices"].get(modelo)
    if y is None or [float(x) for x in y[:2]] != p:
        raise PrecoNaoVerificado(f"tarifa verificada {p} diverge de config/models.yaml {y}")
    return {
        "entrada": p[0], "saida": p[1], "limite_faixa": int(campos["faixa_prompt_tokens_limite"]["valor"]),
        "entrada_alta": float(campos["preco_entrada_usd_mtok_acima_100k"]["valor"]), "saida_alta": float(campos["preco_saida_usd_mtok_acima_100k"]["valor"]),
        "tokens_sistema_ferramenta": int(campos["tokens_sistema_uso_de_ferramenta_any"]["valor"]), "consultado_em": d["consultado_em"], "fonte": d["fonte_primaria"],
    }


def caps_da_guarda(pago_t: Path = PAGO_T) -> dict:
    """Le (AST, sem importar nem executar) os tetos padrao da Guarda existente. So leitura."""
    arvore = ast.parse(Path(pago_t).read_text(encoding="utf-8"))
    for n in ast.walk(arvore):
        if isinstance(n, ast.ClassDef) and n.name == "Guarda":
            return {s.target.id: ast.literal_eval(s.value) for s in n.body if isinstance(s, ast.AnnAssign) and isinstance(s.value, ast.Constant)
                    and s.target.id.startswith(("teto", "margem"))}
    raise Bloqueio("classe Guarda nao encontrada em pago_t.py")


# ------------------------------------------------------------------ chamadas
def prompt_do_papel(agente: str) -> str:
    for f in sorted((RAIZ / "config/agents").glob("*.yaml")):
        d = yaml.safe_load(f.read_text(encoding="utf-8"))
        if d.get("codename") == agente:
            return d["system_prompt"]
    raise KeyError(agente)


@functools.lru_cache(maxsize=1)
def _particao():
    return DS.particionar(DS.gerar_itens(DS.N_PILOTO_POR_DIM + DS.N_PRINCIPAL_POR_DIM))


def itens_do_desenho(nome: str, spec: dict, protocolo: dict) -> list:
    """Reconstroi os itens e confere o hash congelado. Piloto = os 24 do piloto; demais = os primeiros n do principal (o protocolo so fixa a contagem)."""
    part = _particao()
    if DS.hash_itens(part["piloto"]) != protocolo["itens"]["sha256_piloto"] or DS.hash_itens(part["principal"]) != protocolo["itens"]["sha256_principal"]:
        raise ItensDivergentes("itens regenerados nao batem com os hashes do protocolo")
    base = part["piloto"] if nome.startswith("PILOTO") else part["principal"]
    if spec["itens"] > len(base):
        raise ItensDivergentes(f"{nome}: {spec['itens']} itens pedidos, {len(base)} disponiveis")
    return base[:spec["itens"]]


def agentes_do_desenho(nome: str, spec: dict, protocolo: dict) -> list[str]:
    ags = protocolo["agentes"]["piloto" if nome.startswith("PILOTO") else "principal"]
    return list(ags[:spec["agentes"]])


def ordem_dos_bracos(bracos: list[str], item_id: str, agente: str, semente: str) -> list[str]:
    s = int(hashlib.sha256(f"{semente}|{item_id}|{agente}".encode()).hexdigest()[:16], 16)
    r = random.Random(s)
    lst = list(bracos)
    r.shuffle(lst)
    return lst


def montar_chamadas(nome: str, spec: dict, protocolo: dict) -> list[dict]:
    itens = itens_do_desenho(nome, spec, protocolo)
    agentes = agentes_do_desenho(nome, spec, protocolo)
    chamadas = []
    for it in itens:
        for ag in agentes:
            sistema = prompt_do_papel(ag)
            for br in ordem_dos_bracos(spec["bracos"], it.id, ag, protocolo["itens"]["semente"]):
                chamadas.append({"id": f"{nome}|{it.id}|{ag}|{br}", "desenho": nome, "item": it.id, "agente": ag, "braco": br, "system": sistema,
                                 "user": DS.prompt_usuario(it, br), "tools": copy.deepcopy(DS.tools_do_braco(br))})
    return chamadas


def payload(c: dict) -> dict:
    """Corpo da requisicao que o executor enviaria (construido do zero, copias profundas): 1 unica mensagem, sem historico."""
    p = {"model": DS.MODELO, "system": c["system"], "messages": [{"role": "user", "content": c["user"]}]}
    if c["tools"]:
        p["tools"] = copy.deepcopy(c["tools"])
    return p


def verificar_isolamento(chamadas: list[dict]) -> dict:
    """Stateless: cada chamada tem exatamente 1 mensagem de usuario; sem texto de outro braco; ferramenta e instrucao so onde o braco manda; ids unicos;
    nenhum objeto mutavel compartilhado entre chamadas; payload so depende da propria chamada."""
    ids = set()
    ids_obj = set()
    for c in chamadas:
        if c["id"] in ids:
            raise IsolamentoViolado(f"id duplicado {c['id']}")
        ids.add(c["id"])
        p = payload(c)
        if len(p["messages"]) != 1 or p["messages"][0]["role"] != "user":
            raise IsolamentoViolado(f"{c['id']}: mais de uma mensagem")
        b = DS.BRACOS[c["braco"]]
        if (DS.INSTRUCAO in c["user"]) != bool(b["instrucao"]):
            raise IsolamentoViolado(f"{c['id']}: instrucao inconsistente com o braco")
        if (DS.FORMATO_O1 in c["user"]) != bool(b["ordem"]):
            raise IsolamentoViolado(f"{c['id']}: formato inconsistente com o braco")
        if bool(c["tools"]) != bool(b["ferramenta"]):
            raise IsolamentoViolado(f"{c['id']}: ferramenta inconsistente com o braco")
        if id(c["tools"]) in ids_obj and c["tools"]:
            raise IsolamentoViolado(f"{c['id']}: lista de ferramentas compartilhada")
        ids_obj.add(id(c["tools"]))
        if any(k in p for k in ("history", "previous_response", "conversation", "container")):
            raise IsolamentoViolado(f"{c['id']}: chave de estado no payload")
    return {"chamadas": len(chamadas), "ids_unicos": len(ids), "ok": True}


# ------------------------------------------------------------------ custo conservador
def tokens_local(texto: str) -> int:
    return math.ceil(len(texto) / CHARS_POR_TOKEN * MARGEM_CHARS)


def _custo(ent: int, sai: int, pr: dict) -> float:
    if ent > pr["limite_faixa"]:
        return (ent * pr["entrada_alta"] + sai * pr["saida_alta"]) / 1e6
    return (ent * pr["entrada"] + sai * pr["saida"]) / 1e6


def custo_chamada(c: dict, pr: dict, saida_por_chamada: int = DS.ORCAMENTO_SAIDA_ITEM_BRACO) -> dict:
    """Custo MAXIMO da chamada (item x agente x braco). Sem ferramenta: 1 chamada com saida = teto. Com ferramenta: ate 1+MAX_RODADAS chamadas,
    cada uma com o contexto acumulado (saidas anteriores no teto + resultados) e sobrecarga de sistema da ferramenta.
    `por_chamada`: cada chamada pode gastar o teto inteiro (se o executor NAO dividir o orcamento do item); `orcamento_item`: teto dividido entre as chamadas."""
    ent0 = tokens_local(c["system"] + c["user"]) + ENVELOPE_TOKENS
    if not c["tools"]:
        e = {"entrada": ent0, "saida": saida_por_chamada, "n": 1}
        return {"chamadas_max": 1, "entrada_tokens": ent0, "saida_tokens": saida_por_chamada,
                "custo_max_por_chamada_usd": _custo(ent0, saida_por_chamada, pr), "custo_max_orcamento_item_usd": _custo(ent0, saida_por_chamada, pr), "detalhe": e}
    n = 1 + DS.MAX_RODADAS_FERRAMENTA
    ent0 += pr["tokens_sistema_ferramenta"] + tokens_local(json.dumps(c["tools"], ensure_ascii=False))
    out = {}
    for modo, saida_ch in (("por_chamada", saida_por_chamada), ("orcamento_item", math.ceil(saida_por_chamada / n))):
        ctx, tot, ent_tot, sai_tot = ent0, 0.0, 0, 0
        for _ in range(n):
            tot += _custo(ctx, saida_ch, pr)
            ent_tot += ctx
            sai_tot += saida_ch
            ctx += saida_ch + EXPRESSOES_POR_ITEM * TOKENS_RESULTADO_FERRAMENTA
        out[modo] = (tot, ent_tot, sai_tot)
    return {"chamadas_max": n, "entrada_tokens": out["por_chamada"][1], "saida_tokens": out["por_chamada"][2],
            "custo_max_por_chamada_usd": out["por_chamada"][0], "custo_max_orcamento_item_usd": out["orcamento_item"][0]}


def avaliar_desenho(nome: str, spec: dict, protocolo: dict, pr: dict, caps: dict, producao_hoje: float = 0.0, producao_mes: float = 0.0) -> dict:
    chamadas = montar_chamadas(nome, spec, protocolo)
    iso = verificar_isolamento(chamadas)
    por_braco: dict[str, dict] = {}
    for c in chamadas:
        k = custo_chamada(c, pr)
        a = por_braco.setdefault(c["braco"], {"pares": 0, "chamadas_max": 0, "entrada_tokens_max": 0, "saida_tokens_max": 0, "custo_max_usd": 0.0, "custo_max_orcamento_item_usd": 0.0})
        a["pares"] += 1
        a["chamadas_max"] += k["chamadas_max"]
        a["entrada_tokens_max"] += k["entrada_tokens"]
        a["saida_tokens_max"] += k["saida_tokens"]
        a["custo_max_usd"] += k["custo_max_por_chamada_usd"]
        a["custo_max_orcamento_item_usd"] += k["custo_max_orcamento_item_usd"]
    total = sum(a["custo_max_usd"] for a in por_braco.values())
    total_orc = sum(a["custo_max_orcamento_item_usd"] for a in por_braco.values())
    prot = protocolo["custos_por_desenho"][nome]
    motivos = []
    if producao_hoje + total + MARGEM_DIA_USD > TETO_DIA_USD:
        motivos.append(f"custo maximo {total:.4f} + producao hoje {producao_hoje:.4f} + margem {MARGEM_DIA_USD} > teto diario {TETO_DIA_USD}")
    if producao_mes + total > TETO_MES_USD:
        motivos.append(f"custo maximo {total:.4f} + producao no mes {producao_mes:.4f} > teto mensal {TETO_MES_USD}")
    dias = math.ceil(total / max(TETO_DIA_USD - MARGEM_DIA_USD - producao_hoje, 1e-9))
    avisos = []
    pa = caps.get("teto_dia_avaliacao")
    if pa is not None and total > pa:
        avisos.append(f"acima da parcela diaria da avaliacao na Guarda ({pa}): exigiria >= {math.ceil(total / pa)} dias com a Guarda atual")
    ta = caps.get("teto_avaliacao")
    if ta is not None and total > ta:
        avisos.append(f"acima do teto total da avaliacao na Guarda ({ta})")
    return {
        "desenho": nome, "bracos": spec["bracos"], "itens": spec["itens"], "agentes": spec["agentes"], "pares_item_agente": len(chamadas) // len(spec["bracos"]),
        "chamadas_de_requisicao_planejadas": len(chamadas), "chamadas_api_max": sum(a["chamadas_max"] for a in por_braco.values()),
        "custo_max_conservador_usd": round(total, 6), "custo_max_se_orcamento_dividido_usd": round(total_orc, 6),
        "protocolo_custo_esperado_usd": prot["custo_esperado_usd"], "protocolo_custo_max_usd": prot["custo_max_usd"],
        "razao_conservador_sobre_protocolo_max": round(total / prot["custo_max_usd"], 2),
        "dias_minimos_pelo_teto_diario": dias, "isolamento": iso,
        "por_braco": {b: {k: (round(v, 6) if isinstance(v, float) else v) for k, v in a.items()} for b, a in sorted(por_braco.items())},
        "veredito": "BLOQUEADO" if motivos else "LIBERADO_PARA_AUTORIZACAO", "motivos_bloqueio": motivos, "avisos": avisos,
        "primeira_chamada": chamadas[0]["id"], "ultima_chamada": chamadas[-1]["id"],
        "sha256_sequencia_de_chamadas": hashlib.sha256("\n".join(f"{c['id']}|{hashlib.sha256((c['system'] + c['user']).encode()).hexdigest()}" for c in chamadas).encode()).hexdigest(),
    }


def relatorio(nomes: list[str] | None = None, producao_hoje: float = 0.0, producao_mes: float = 0.0, protocolo_path: Path = PROTOCOLO, hash_path: Path = HASH,
              preco_path: Path = PRECO, models_yaml: Path | None = None) -> dict:
    """Ponto de entrada. Levanta Bloqueio (hash/preco) antes de montar qualquer chamada. NAO levanta por teto: o veredito fica no relatorio por desenho."""
    protocolo = carregar_protocolo(protocolo_path, hash_path)
    pr = carregar_preco(protocolo, preco_path, models_yaml)
    caps = caps_da_guarda()
    todos = protocolo["custos_por_desenho"]
    nomes = list(todos) if not nomes or nomes == ["todos"] else nomes
    for n in nomes:
        if n not in todos:
            raise KeyError(n)
    desenhos = [avaliar_desenho(n, {**todos[n]}, protocolo, pr, caps, producao_hoje, producao_mes) for n in sorted(nomes)]
    return {
        "modo": "DRY-RUN (sem rede, sem chave, 0 chamadas pagas)", "protocolo_sha256": hashlib.sha256(Path(protocolo_path).read_bytes()).hexdigest(),
        "modelo": protocolo["constantes_em_todos_os_bracos"]["modelo"], "preco_verificado": pr,
        "premissas_conservadoras": {"chars_por_token": CHARS_POR_TOKEN, "margem": MARGEM_CHARS, "envelope_tokens": ENVELOPE_TOKENS, "saida": "teto max_tokens inteiro em toda chamada",
                                    "ferramenta": f"{pr['tokens_sistema_ferramenta']} tokens de sistema (tool_choice any, o maior) + esquema; ate {1 + DS.MAX_RODADAS_FERRAMENTA} chamadas",
                                    "tetos_duros_usd": {"dia": TETO_DIA_USD, "mes": TETO_MES_USD, "margem_dia": MARGEM_DIA_USD},
                                    "producao_hoje_usd": producao_hoje, "producao_mes_usd": producao_mes},
        "guarda_pago_t_tetos_padrao_lidos_por_AST": caps, "desenhos": desenhos,
        "algum_bloqueado": any(d["veredito"] == "BLOQUEADO" for d in desenhos),
    }


def exigir_liberado(r: dict) -> None:
    """Porta de entrada para qualquer executor futuro: levanta TetoExcedido se algum desenho pedido esta bloqueado."""
    for d in r["desenhos"]:
        if d["veredito"] != "LIBERADO_PARA_AUTORIZACAO":
            raise TetoExcedido(f"{d['desenho']}: " + "; ".join(d["motivos_bloqueio"]))


def para_markdown(r: dict) -> str:
    L = [f"# Relatorio do dry-run E1 fatorial", "", f"Modo: {r['modo']}. Protocolo sha256 `{r['protocolo_sha256']}`. Modelo `{r['modelo']}`; tarifa verificada "
         f"{r['preco_verificado']['entrada']}/{r['preco_verificado']['saida']} USD/MTok (consulta {r['preco_verificado']['consultado_em']}).", "",
         "| Desenho | Bracos | Pares | Req. | Custo max conserv. (US$) | Se orcamento dividido | Protocolo max | Razao | Dias min. | Veredito |", "|---|---|---|---|---|---|---|---|---|---|"]
    for d in r["desenhos"]:
        L.append(f"| {d['desenho']} | {','.join(d['bracos'])} | {d['pares_item_agente']} | {d['chamadas_de_requisicao_planejadas']} | {d['custo_max_conservador_usd']:.4f} | "
                 f"{d['custo_max_se_orcamento_dividido_usd']:.4f} | {d['protocolo_custo_max_usd']:.4f} | {d['razao_conservador_sobre_protocolo_max']} | {d['dias_minimos_pelo_teto_diario']} | {d['veredito']} |")
    for d in r["desenhos"]:
        if d["motivos_bloqueio"] or d["avisos"]:
            L += ["", f"## {d['desenho']}"] + [f"- BLOQUEIO: {m}" for m in d["motivos_bloqueio"]] + [f"- Aviso: {a}" for a in d["avisos"]]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--desenho", default="todos")
    ap.add_argument("--producao-hoje", type=float, default=0.0)
    ap.add_argument("--producao-mes", type=float, default=0.0)
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    try:
        r = relatorio([a.desenho], a.producao_hoje, a.producao_mes, protocolo_path=PROTOCOLO, hash_path=HASH, preco_path=PRECO)
    except Bloqueio as e:
        print(f"BLOQUEADO: {e}", file=sys.stderr)
        return 2
    txt = json.dumps(r, ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    if a.json:
        Path(a.json).write_text(txt, encoding="utf-8", newline="\n")
    if a.md:
        Path(a.md).write_text(para_markdown(r), encoding="utf-8", newline="\n")
    print(para_markdown(r))
    return 2 if r["algum_bloqueado"] else 0


if __name__ == "__main__":
    sys.exit(main())
