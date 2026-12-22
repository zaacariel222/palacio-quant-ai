"""Carrega o protocolo prospectivo CONGELADO e recusa qualquer alteração (hash SHA-256 em arquivo separado)."""
import hashlib
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ARQ_JSON = AQUI / "protocolo_prospectivo.json"
ARQ_HASH = AQUI / "protocolo_prospectivo.sha256"


class ErroProtocoloAlterado(RuntimeError):
    pass


def hash_canonico(b: bytes) -> str:
    """SHA-256 dos bytes com fim de linha normalizado para LF (estável entre checkouts Windows/Linux)."""
    return hashlib.sha256(b.replace(b"\r\n", b"\n")).hexdigest()


def carregar_protocolo(caminho_json=ARQ_JSON, caminho_hash=ARQ_HASH) -> dict:
    b = Path(caminho_json).read_bytes()
    esperado = Path(caminho_hash).read_text(encoding="utf-8").split()[0]
    if hash_canonico(b) != esperado:
        raise ErroProtocoloAlterado("o protocolo prospectivo foi alterado depois do congelamento (hash diverge)")
    return json.loads(b.decode("utf-8"))


# ---- Verificação em EXECUÇÃO (achado P1 da auditoria) -------------------------------------------------------------------------
# Âncora no próprio código (além do .sha256 ao lado do JSON): alterar o protocolo OU o código que o executa exige mudar este bloco,
# o que aparece no diff e na tag git `prospectivo-congelado-2026-12-21` (âncora externa ao arquivo).
HASH_PROTOCOLO_ANCORA = "e708f12a59ac1da1b87f18e24cde34159e5addb0cccaa44da32a66493f4f195f"
# M6: pr_coletor.py e pr_avaliador.py NÃO foram alterados (hashes idênticos aos de 2026-12-21). Foram ACRESCENTADOS os hashes dos módulos novos de robustez
# (trava, integridade/âncora, entrada segura), que não tocam parâmetros, estatística nem protocolo.
HASHES_CODIGO_CONGELADO = {
    "baixa_frequencia/bf_analise.py": "599a82d4d903ff4c29c67da0ac0f766531a6ee52d28721a266d80a5302f42f9b",
    "baixa_frequencia/bf_estatistica.py": "c3b9814fca98cadc62c395916ecacb72af7337158dfc3858b63d33b8664d782b",
    "baixa_frequencia/bf_estrategias.py": "3152156e8433f95755cbb115aa9ddecfb3cd45edc949a8c1cd3731df7452c8ed",
    "baixa_frequencia/bf_motor.py": "eb23ee3c4e362f70d20e0a3934dd05faae81659f463f5247989da42b249f7c80",
    "rentabilidade_m5/m5_estrategias.py": "3eb122df8dc18fcccf00c889dbdd5a1ac8794aea507e384a23dcdf6e875c86c4",
    "prospectivo/pr_avaliador.py": "74cc27af5a62442bcb78d839844de8b080971774fa7ef3b4f49d8180e4d12ded",
    "prospectivo/pr_coletor.py": "202956464deb28e8be4888a9d830b12018b7f53d1d799f2e065bfde34745a350",
    "prospectivo/pr_trava.py": "9594ef150eca03fc31273d09f2257109e13a473b0cdc573329dbcafa57a3049e",
    "prospectivo/pr_integridade.py": "8582d60c3f5b8f099566c246379aea406ab5bfb6dc51ad8343f028a36ef58760",
    "prospectivo/pr_coletor_seguro.py": "e1541a28096ba89cb7353a4dc86237a0e658106671de9ad6e63433275798e7dd"
}


def verificar_congelamento(raiz_pesquisa: Path | None = None) -> dict:
    """Recusa executar se o protocolo ou o código congelado mudou. Chamada por `avaliar()` e por `coletar()`."""
    raiz = Path(raiz_pesquisa) if raiz_pesquisa else AQUI.parent
    protocolo = carregar_protocolo()
    if hash_canonico(ARQ_JSON.read_bytes()) != HASH_PROTOCOLO_ANCORA:
        raise ErroProtocoloAlterado("o hash do protocolo difere da âncora gravada no código")
    for rel, esperado in HASHES_CODIGO_CONGELADO.items():
        if hash_canonico((raiz / rel).read_bytes()) != esperado:
            raise ErroProtocoloAlterado(f"código congelado alterado: {rel}")
    return protocolo
