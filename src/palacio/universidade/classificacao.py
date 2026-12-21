"""Classificação obrigatória por agente (regras PRÉ-DECLARADAS, avaliadas nesta ordem; primeira que casa vence):
 1 SUSPENSO              estado da máquina = suspenso
 2 REDUNDANTE            saída igual à de outro agente/à referência em >= X (redundancia.X_REDUNDANCIA) dos casos, com amostra mínima
 3 EM OBSERVAÇÃO         estado da máquina = observacao | rebaixado
 4 EM TREINAMENTO        existe bateria de aluno de código executável (aprendizado) para o agente
 5 ATIVO EXPERIMENTAL    existe contribuição marginal medida (qualquer sinal), sem mérito declarado
 6 EVIDÊNCIA INSUFICIENTE nenhuma das anteriores (inclui agentes de IA: exigem chamada paga)
Sem promoção automática: esta função só RECOMENDA; promover/recuperar exige a reavaliação independente da máquina de estados. Nunca exclui agente."""
CLASSES = ("ATIVO EXPERIMENTAL", "EM TREINAMENTO", "EM OBSERVAÇÃO", "REDUNDANTE", "SUSPENSO", "EVIDÊNCIA INSUFICIENTE")


def classificar(estado_maquina: str, redundante: bool, tem_bateria: bool, marginal_medida: bool) -> tuple:
    if estado_maquina == "suspenso":
        return "SUSPENSO", "estado da máquina: suspenso"
    if redundante:
        return "REDUNDANTE", "saída igual à de outro agente/referência acima do limiar pré-declarado"
    if estado_maquina in ("observacao", "rebaixado"):
        return "EM OBSERVAÇÃO", f"estado da máquina: {estado_maquina}"
    if tem_bateria:
        return "EM TREINAMENTO", "bateria de aluno de código disponível (6 níveis)"
    if marginal_medida:
        return "ATIVO EXPERIMENTAL", "contribuição marginal medida; nenhum mérito declarado"
    return "EVIDÊNCIA INSUFICIENTE", "sem medida disponível (sinal histórico ausente ou exige chamada paga)"
