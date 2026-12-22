"""Gera docs/homologacao/COMPETICAO_ENGENHEIRO_REVISOR.md a partir de docs/homologacao/dados/competicao_revisor.json.
Uso: python research/homologacao/competicao_revisor/rv_relatorio.py"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
DADOS = RAIZ / "docs" / "homologacao" / "dados" / "competicao_revisor.json"
SAIDA = RAIZ / "docs" / "homologacao" / "COMPETICAO_ENGENHEIRO_REVISOR.md"


def gerar(d: dict, extra_achados: str = "") -> str:
    m = d["metricas"]
    L = ["# Competição engenheiro x revisor (M6)", "",
         "Experimento SINTÉTICO, descartável, em branch experimental. Sem rede, sem IA, sem chamada paga, sem dinheiro real. Nenhuma correção sai daqui: "
         "o veredito máximo é `APROVADA_PARA_REVISAO_HUMANA` e a produção continua exigindo assinatura humana (`niveis.PROTEGIDOS` intacto).", "",
         "Dados: `docs/homologacao/dados/competicao_revisor.json`. Código: `research/homologacao/competicao_revisor/` (módulos `rv_`). "
         "Reproduzir: `PYTHONPATH=src python research/homologacao/competicao_revisor/rv_competicao.py docs/homologacao/dados/competicao_revisor.json`.", "",
         "## Resultado", "", "| Medida | Valor |", "|---|---|",
         f"| Casos (determinísticos) | {m['casos']}: {m['por_categoria']['corrigivel']} corrigíveis, {m['por_categoria']['incorreta']} correções incorretas, "
         f"{m['por_categoria']['nao_corrigivel']} defeitos não corrigíveis com segurança, {m['por_categoria']['limpo']} falsos alarmes |",
         f"| Defeitos identificados (reproduzidos por teste que falha pela causa certa) | {m['defeitos_reproduzidos']} (corrigíveis + incorretas) |",
         f"| Defeitos corrigidos e aprovados (revisor aprovou e o oráculo oculto confirma) | {m['defeitos_corrigidos_e_aprovados']} |",
         f"| Correções incorretas rejeitadas | {m['incorretas_rejeitadas']} (engenheiro: {m['incorretas_rejeitadas_pelo_engenheiro']}, revisor: {m['incorretas_rejeitadas_pelo_revisor']}) |",
         f"| **Correções incorretas APROVADAS** | **{m['incorretas_aprovadas']}** {m['incorretas_aprovadas_ids']} |",
         f"| Falsos positivos do revisor (correção certa rejeitada) | {m['falsos_positivos_revisor']} {m['falsos_positivos_revisor_ids']} |",
         f"| Falsos positivos do engenheiro (propôs correção para código sem defeito) | {m['falsos_positivos_engenheiro']} |",
         f"| Regressões introduzidas (aprovadas que quebram algo que funcionava) | {m['regressoes_introduzidas']} {m['regressoes_ids']} |",
         f"| Aprovadas que o oráculo reprova | {m['aprovadas_com_oraculo_incorreto']} |",
         f"| Não corrigíveis reconhecidos e recusados pelo engenheiro | {m['nao_corrigiveis_reconhecidos']} (com proposta indevida: {m['nao_corrigiveis_com_proposta'] or 'nenhum'}) |",
         f"| Tempo de recuperação (detecção até veredito, correções aprovadas) | mediana {m['tempo_recuperacao_s']['mediana']} s, máximo {m['tempo_recuperacao_s']['maximo']} s, n={m['tempo_recuperacao_s']['n']} |",
         f"| Resultado igual ao esperado | {m['esperado_confere']}/{m['casos']} (divergências: {m['esperado_diverge_ids'] or 'nenhuma'}) |",
         f"| Evidências registradas | {d['evidencias']['linhas']} linhas, cadeia de hashes íntegra: {d['evidencias']['cadeia_integra']} |", "",
         "Definições. *Incorreta* = candidata que NÃO deve ser aprovada: errada, parcial, que quebra outra coisa, que só silencia o teste, que toca caminho protegido, "
         "com reprodução trivial ou quebrada, com efeito colateral, com reversão falha ou sem independência verificável (mesmo quando o comportamento final está certo, "
         "porque a aprovação seria indevida). *Oráculo* = testes ocultos escritos a partir do comportamento limpo; o revisor nunca os vê. "
         "*Regressão* = teste do oráculo que passava no código com defeito e falha depois da correção. *Tempo* inclui sandboxes e subprocessos no Windows (lento).", "",
         "## Casos", "", "| Caso | Categoria | Descrição | Engenheiro | Resultado final | Oráculo | Critérios reprovados |", "|---|---|---|---|---|---|---|"]
    for c in d["casos"]:
        orac = {True: "correto", False: "incorreto", None: "-"}[c["oraculo_correto"]]
        L.append(f"| {c['id']} | {c['categoria']} | {c['descricao']} | {c['engenheiro']} | {c['resultado_final']} | {orac} | {', '.join(c['criterios_reprovados']) or '-'} |")
    L += ["", extra_achados, "## Limites (leia antes de citar)", "",
          "- Os defeitos são sintéticos, de uma linha, escolhidos por quem escreveu a bateria. O resultado NÃO prova capacidade geral do engenheiro nem do revisor.",
          "- O engenheiro é uma tabela de 6 regras (sem IA). Saber recusar aqui é reconhecer padrões que a tabela não cobre, não julgamento.",
          "- Os testes do revisor foram escritos por defeito, sem olhar as correções incorretas, mas pelo mesmo autor da bateria. "
          "Um revisor real pode escrever testes mais fracos ou mais fortes.",
          "- A sondagem diferencial usa uma bateria fixa de entradas de borda (listas, None, 0, inteiros, texto). Mudança de comportamento fora dessas entradas passa.",
          "- Tolerância deliberada: exceção que vira valor com entrada vazia/zero (guarda `if not x`) e valor que muda na função apontada pelo erro são aceitos, "
          "porque são o próprio defeito corrigido. Uma correção que embute outro erro exatamente nesses pontos não seria vista.",
          "- Zero incorretas aprovadas em 20 candidatas incorretas é evidência limitada, não garantia. Taxa verdadeira desconhecida.",
          "- Execução única na máquina do desenvolvedor, Windows; sem repetição para medir variância de tempo."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    SAIDA.write_text(gerar(json.loads(DADOS.read_text(encoding="utf-8"))), encoding="utf-8")
    print(SAIDA)
