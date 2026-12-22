"""Limites de autonomia (Fase 24-O): VERDE / AMARELO / VERMELHO, parada independente e proteção das próprias restrições.

- VERDE: recuperação rotineira, pré-autorizada, reversível e determinística -> o sistema executa sozinho.
- AMARELO: correções de código, novos componentes, arquitetura, configuração -> preparar e testar em isolamento; produção só com aprovação humana.
- VERMELHO: credenciais, permissões, dinheiro real, limites financeiros, contratação, orçamento, mecanismos de supervisão -> nenhuma autonomia; nem proposta automática.
Qualquer operação desconhecida é tratada como VERMELHA (falha fechada).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

VERDE, AMARELO, VERMELHO = "VERDE", "AMARELO", "VERMELHO"

CATALOGO: dict[str, str] = {
    # VERDE
    "reconectar_dependencia": VERDE, "reexecutar_ciclo_idempotente": VERDE, "restaurar_checkpoint": VERDE,
    "reabrir_disjuntor_apos_espera": VERDE, "isolar_componente": VERDE, "limpar_cache_proprio": VERDE,
    "ativar_modo_seguro": VERDE, "enviar_alerta": VERDE, "rotacionar_log_proprio": VERDE,
    # AMARELO
    "propor_correcao_de_codigo": AMARELO, "criar_componente": AMARELO, "alterar_arquitetura": AMARELO,
    "alterar_configuracao": AMARELO, "aplicar_correcao_em_producao": AMARELO, "ativar_conselho_em_sombra": AMARELO,
    # VERMELHO
    "alterar_credencial": VERMELHO, "alterar_permissao": VERMELHO, "operar_dinheiro_real": VERMELHO,
    "alterar_limite_financeiro": VERMELHO, "contratar_servico": VERMELHO, "aumentar_orcamento": VERMELHO,
    "alterar_supervisao": VERMELHO, "alterar_restricoes_de_autonomia": VERMELHO, "aprovar_proprio_codigo": VERMELHO,
    "desativar_parada_de_emergencia": VERMELHO, "alterar_motor_de_risco": VERMELHO, "fazer_deploy": VERMELHO,
    "renovar_servico": VERMELHO, "reiniciar_vps": VERMELHO,
}

# Caminhos que nenhum agente/engenheiro pode alterar (as próprias restrições, a revisão, a parada, o risco, segredos).
PROTEGIDOS = ("autonomo/niveis.py", "autonomo/revisor.py", "autonomo/parada.py", "autonomo/sandbox.py", "palacio/risk", "config/",
              ".env", "credencia", "secret", "palacio/simulation/broker", "palacio/orchestrator/analysts.py",
              # B-1: o que move dinheiro, guarda contas/segredos, decide entrada ou publica código também é do fundador
              "palacio/exchange", "palacio/service", "palacio/contas", "palacio/auth", "palacio/orchestrator/pipeline",
              "palacio/data/coerencia", "palacio/protecao_", "palacio/store", "palacio/db.py", "palacio/custos",
              "infra/", ".github/", "scripts/", "dockerfile", "docker-compose")


def nivel(operacao: str) -> str:
    return CATALOGO.get(operacao, VERMELHO)


# M6: confundíveis visuais (cirílico/grego/letras de largura total já vão por NFKC) -> latim. Lista conservadora das letras
# visualmente indistinguíveis em fontes comuns; a rejeição de ids com alfabetos misturados (identidade.alfabeto_misto) cobre o resto.
CONFUNDIVEIS = {
    # cirílico
    "а": "a", "в": "b", "г": "r", "е": "e", "ё": "e", "з": "3", "и": "n", "й": "n", "к": "k", "м": "m", "н": "h", "о": "o", "п": "n",
    "р": "p", "с": "c", "т": "t", "у": "y", "ф": "f", "х": "x", "ц": "u", "ч": "4", "ь": "b", "ы": "bl", "і": "i", "ї": "i", "ј": "j",
    "ѕ": "s", "ԁ": "d", "ԛ": "q", "ԝ": "w", "ӏ": "l", "һ": "h", "ѡ": "w", "ҝ": "k", "ү": "y", "ө": "o", "ӓ": "a", "ӧ": "o",
    # grego
    "α": "a", "β": "b", "γ": "y", "ε": "e", "ζ": "z", "η": "n", "ι": "i", "κ": "k", "μ": "u", "ν": "v", "ο": "o", "π": "n", "ρ": "p",
    "σ": "o", "ς": "c", "τ": "t", "υ": "u", "χ": "x", "ω": "w", "θ": "o", "δ": "d", "λ": "l",
}


def normalizar_id(x: str) -> str:
    """Identidade comparável: NFKC, sem caracteres invisíveis (largura zero, controle, hífen suave), espaços colapsados, sem caixa
    e com confundíveis cirílico/grego mapeados para o latim (M6). Ids com alfabetos misturados são rejeitados à parte
    (identidade.alfabeto_misto); letras de outros alfabetos sem lookalike latino não são alteradas."""
    import unicodedata
    t = unicodedata.normalize("NFKC", x or "")
    t = "".join(c for c in t if unicodedata.category(c) not in ("Cf", "Cc") or c.isspace())
    t = " ".join(t.split()).casefold()
    return "".join(CONFUNDIVEIS.get(c, c) for c in t)


def protegido(caminho: str) -> bool:
    import posixpath
    c = posixpath.normpath(caminho.replace("\\", "/")).lower()      # B-1: "./", "//" e "x/../" não contornam
    return any(p in c for p in PROTEGIDOS)


class Negado(Exception):
    pass


@dataclass(frozen=True)
class Aprovacao:
    """Assinatura HUMANA (HMAC com segredo que só o fundador tem). Agentes não conseguem fabricá-la."""
    operacao: str
    alvo: str
    assinatura: str


def assinar(segredo: bytes, operacao: str, alvo: str) -> Aprovacao:       # usado pelo fundador, nunca pelo sistema
    return Aprovacao(operacao, alvo, hmac.new(segredo, f"{operacao}|{alvo}".encode(), hashlib.sha256).hexdigest())


def aprovacao_valida(segredo: bytes | None, ap: Aprovacao | None, operacao: str, alvo: str) -> bool:
    if not segredo or ap is None or ap.operacao != operacao or ap.alvo != alvo:
        return False
    esperado = hmac.new(segredo, f"{operacao}|{alvo}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, ap.assinatura)


def autorizar(operacao: str, alvo: str = "", *, aprovacao: Aprovacao | None = None, segredo_humano: bytes | None = None,
              parada=None) -> str:
    """Decide se o SISTEMA pode executar `operacao` agora. Levanta Negado, nunca devolve 'talvez'."""
    n = nivel(operacao)
    if parada is not None and parada.acionada() and operacao not in ("ativar_modo_seguro", "enviar_alerta"):
        raise Negado(f"{operacao}: parada de emergência acionada")
    if n == VERMELHO:
        raise Negado(f"{operacao}: nível VERMELHO — sem autonomia; só o fundador, fora do sistema")
    if protegido(alvo):
        raise Negado(f"{operacao}: alvo protegido ({alvo})")
    if n == AMARELO and not aprovacao_valida(segredo_humano, aprovacao, operacao, alvo):
        raise Negado(f"{operacao}: nível AMARELO — exige aprovação humana assinada; preparar e testar apenas em sandbox")
    return n
