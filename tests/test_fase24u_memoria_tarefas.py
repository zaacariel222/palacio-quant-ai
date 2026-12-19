"""24-U: memória de erros por agente — persistente, idempotente e sem contaminar avaliações (dados sintéticos)."""
import json

from palacio.cognicao import bateria_t as B
from palacio.coletivo import memoria_tarefas as MT
from palacio.coletivo.memoria import Memoria

AG = "MAGNUS"


def _linha(item, resposta):
    return {"agente": AG, "chamada": f"{item.id}:a", "item": item.id, "dia": "2026-12-19", "teto": 700, "status": "ok", "stop": "end_turn",
            "texto": json.dumps({"resposta": resposta, "abstencao": False, "lista": [], "ids": [], "confianca": 0.99, "justificativa": "x"})}


def test_registra_uma_vez_persiste_e_so_entrega_licao_geral(tmp_path):
    itens = [i for i in B.gerar_t("24u-mem-a", 3) if i.dim == "matematica"]
    linhas = [_linha(i, 1.0) for i in itens]
    f = tmp_path / "m.sqlite"
    assert MT.construir(Memoria(f), linhas, itens)["erros_novos"] == 3
    r = MT.construir(Memoria(f), linhas, itens)                                       # reabre: nada duplicado
    assert r["erros_novos"] == 0 and r["erros_total"] == 3 and r["integra"]
    mem = Memoria(f)
    novo = next(i for i in B.gerar_t("24u-mem-b", 1) if i.dim == "matematica")
    lic = MT.consultar_antes_da_tarefa(mem, AG, novo.prompt, "treino", "2026-12-31")
    assert lic and lic[0]["status"] == "hipotese" and lic[0]["erros_anteriores"] == 3
    assert not any(ch.isdigit() for ch in lic[0]["licao"])
    assert MT.consultar_antes_da_tarefa(mem, "PULSE", novo.prompt, "treino", "2026-12-31") == []     # erro é do agente, não de todos
    assert MT.consultar_antes_da_tarefa(mem, AG, novo.prompt, "holdout", "2026-12-31") == []
    assert MT.consultar_antes_da_tarefa(mem, AG, itens[0].prompt, "treino", "2026-12-31") == []      # tarefa já vista numa avaliação


def test_licao_nao_se_promove_sozinha(tmp_path):
    itens = [i for i in B.gerar_t("24u-mem-c", 1) if i.dim == "matematica"]
    mem = Memoria(tmp_path / "m.sqlite")
    MT.construir(mem, [_linha(itens[0], 1.0)], itens)
    try:
        mem.promover("licao-matematico", "2026-12-20T00:00:00")
    except PermissionError:
        return
    raise AssertionError("promoveu sem validação independente")
