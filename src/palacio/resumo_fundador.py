"""Resumo de uma linha para o fundador (celular): 'preciso agir?'. EXPERIMENTAL, aditivo, somente leitura.

Função pura sobre o dicionário que `central.central()` já devolve em /api/central. Não consulta nada, não grava nada, não cria rota
e não inventa indicador: cada motivo aponta o campo de origem, e o que a Central não informa vai para `nao_verificado`
(ausência de campo NUNCA vira 'tudo ok'). Simulação apenas; `dinheiro_real` é sempre falso.
"""
from __future__ import annotations

AGIR, OBSERVAR, OK, INDETERMINADO = "agir_agora", "observar", "tudo_ok", "indeterminado"


def _lista(x) -> list:
    return list(x) if isinstance(x, (list, tuple)) else []


def resumo_fundador(central: dict) -> dict:
    c = central if isinstance(central, dict) else {}
    agir, observar, nao_verificado = [], [], []

    def add(lista, chave, texto, campo, gravidade):
        if not any(m["chave"] == chave for m in agir + observar):
            lista.append({"chave": chave, "texto": texto, "gravidade": gravidade, "campo_de_origem": campo})

    pr = c.get("protecoes")
    if isinstance(pr, dict):
        if pr.get("sistema_parado"):
            add(agir, "sistema_parado", "O sistema está PARADO (parada acionada). Só você decide retomar.", "protecoes.sistema_parado", "alta")
        if pr.get("trabalhador_ativo") is False:
            add(agir, "trabalhador_parado", "O trabalhador (stop-loss e vigia) não está ativo.", "protecoes.trabalhador_ativo", "alta")
        tn = pr.get("testnet")
        if isinstance(tn, dict):
            falhando = _lista(tn.get("protecao_falhando"))
            if falhando:
                add(agir, "protecao_falhando", f"Proteção falhando em: {', '.join(map(str, falhando))}.", "protecoes.testnet.protecao_falhando", "alta")
            conc, par = tn.get("ordens_a_conciliar"), tn.get("contas_paradas")
            if not isinstance(conc, (int, float)) or isinstance(conc, bool):
                nao_verificado.append("protecoes.testnet.ordens_a_conciliar: ausente ou ilegível")
            elif conc > 0:
                add(agir, "ordens_a_conciliar", f"{conc} ordem(ns) de teste a conciliar.", "protecoes.testnet.ordens_a_conciliar", "alta")
            if not isinstance(par, (int, float)) or isinstance(par, bool):
                nao_verificado.append("protecoes.testnet.contas_paradas: ausente ou ilegível")
            elif par > 0:
                add(observar, "contas_paradas", f"{par} conta(s) de teste parada(s).", "protecoes.testnet.contas_paradas", "media")
        for campo in ("sistema_parado", "trabalhador_ativo"):
            if not isinstance(pr.get(campo), bool):
                nao_verificado.append(f"protecoes.{campo}: ausente ou ilegível")
    else:
        nao_verificado.append("protecoes: a Central não informou")

    rec = c.get("recuperacao")
    if isinstance(rec, dict) and isinstance(rec.get("pendentes"), int):
        if rec["pendentes"] > 0:
            add(agir, "incidentes_pendentes", f"{rec['pendentes']} incidente(s) sem recuperação confirmada.", "recuperacao.pendentes", "alta")
    else:
        nao_verificado.append("recuperacao: sem registro de incidentes neste servidor")

    alertas = c.get("alertas_detalhados")
    if isinstance(alertas, list):
        for a in alertas:
            if not isinstance(a, dict):
                continue
            grav = str(a.get("gravidade") or "").strip().lower()
            # gravidade desconhecida NUNCA rebaixa: só "baixa" e "media" ficam em observar
            destino = observar if grav in ("baixa", "media", "média") else agir
            grav = grav or "alta"
            add(destino, str(a.get("chave") or a.get("texto")), str(a.get("texto")), "alertas_detalhados", grav)
    else:
        nao_verificado.append("alertas_detalhados: a Central não informou")

    disp = c.get("disponibilidade")
    if isinstance(disp, dict) and disp.get("status") not in (None, "ok"):
        add(agir, "servico", f"Serviço: {disp.get('status')}.", "disponibilidade.status", "alta")
    elif not (isinstance(disp, dict) and disp.get("status") == "ok"):
        nao_verificado.append("disponibilidade.status: ausente ou ilegível")

    # o que a própria Central diz que não confere: fica visível, nunca vira "ok" nem "alerta"
    me = c.get("monitoramento_externo")
    if isinstance(me, dict) and "não verificado" in str(me.get("situacao", "")):
        nao_verificado.append("monitoramento externo (alguém avisa se a VPS cair): não verificado por este servidor")

    rec_auto = c.get("falhas_recuperadas")
    recuperadas = len(rec_auto) if isinstance(rec_auto, list) else None

    if not isinstance(pr, dict) and not isinstance(alertas, list):
        nivel = INDETERMINADO
    elif agir:
        nivel = AGIR
    elif observar:
        nivel = OBSERVAR
    elif any(n.startswith(("protecoes", "disponibilidade")) for n in nao_verificado):
        nivel = INDETERMINADO
    else:
        nivel = OK
    # "tudo_ok" vale só para o que foi verificado; `nao_verificado` diz o resto
    manchete = {AGIR: f"Exige sua intervenção: {len(agir)} item(ns).", OBSERVAR: f"Nada urgente; {len(observar)} ponto(s) para observar.",
                OK: "Nenhuma intervenção necessária nos itens verificados.", INDETERMINADO: "Não foi possível avaliar: a Central não trouxe os campos."}[nivel]
    return {"exige_intervencao": nivel == AGIR, "nivel": nivel, "manchete": manchete, "motivos": agir, "observar": observar,
            "recuperadas_automaticamente": recuperadas, "nao_verificado": nao_verificado, "dinheiro_real": False,
            "gerado_de": "payload de /api/central (somente leitura)"}
