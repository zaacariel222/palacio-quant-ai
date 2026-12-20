#!/usr/bin/env python3
"""VOLTAR para uma versão anterior: devolve `tn_execucoes` ao formato antigo (trade_id como chave única).

A versão anterior grava com `ON CONFLICT(trade_id)` e, no banco já migrado, FALHA depois de a ordem ter saído. Rodar
com API e trabalhador PARADOS (quem faz isso é `infra/rollback.sh`):

    python reverter_execucoes.py PASTA_TESTNET [--aceitar-conta-parada]
    python reverter_execucoes.py PASTA_TESTNET --verificar     # a versão antiga pode subir?
    python reverter_execucoes.py PASTA_TESTNET --liberar       # tira a barreira para religar a versão ATUAL

BARREIRA: antes de tocar em qualquer banco, a pasta vira `<pasta>.em-reversao` e no lugar dela fica um ARQUIVO. A
versão antiga faz `mkdir` nesse caminho ao iniciar e não sobe (nem a atual, até `--liberar`). A barreira só sai quando
TODOS os bancos foram revertidos; falha, interrupção (kill) ou queda de energia a deixam no lugar. Nada é apagado:
cada banco revertido é copiado antes para `<arquivo>.antes-reverter`. Não reverte o banco com dois negócios de mesmo
número, com ordem sem resultado, com recuperação de backup pendente ou com defeito. Conciliação de caixa é avisada: a versão
antiga não a conhece e deixaria a conta parada (só segue com `--aceitar-conta-parada`)."""
import json
import os
import sqlite3
import sys
from pathlib import Path

ANTIGA = ("CREATE TABLE tn_execucoes(trade_id BIGINT PRIMARY KEY, client_id TEXT, symbol TEXT, side TEXT, "
          "price TEXT, qty TEXT, quote_qty TEXT, commission TEXT, commission_asset TEXT, at TEXT)")
SUFIXO = ".em-reversao"
BARREIRA = ("BARREIRA DE REVERSAO: os bancos estao em testnet.em-reversao e nenhuma versao sobe enquanto este arquivo\n"
            "existir. Religar a versao atual: bash /root/rollback/rollback.sh --voltar-atual\n")


def _colunas_chave(db) -> list[str]:
    return [r[1] for r in db.execute("PRAGMA table_info(tn_execucoes)") if r[5]]


def _tem(db, tabela: str) -> bool:
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (tabela,)).fetchone())


def _recuperacao_pendente(db, pasta: Path) -> bool:
    marcador = pasta / "RESTAURADO"
    if not marcador.is_file() or not _tem(db, "tn_ordens") or not db.execute("SELECT 1 FROM tn_ordens").fetchone():
        return False
    feito = db.execute("SELECT value FROM state WHERE key='recuperado'").fetchone()
    return not feito or json.loads(feito[0]) != (marcador.read_text(encoding="utf-8").strip() or "restaurado")


def reverter(arquivo: Path) -> str:
    db = sqlite3.connect(arquivo, isolation_level=None)
    try:
        if not _tem(db, "tn_execucoes"):
            return "ignorado: não é banco de conta Testnet"
        integridade = db.execute("PRAGMA integrity_check").fetchone()[0]
        if integridade != "ok":
            return f"NÃO REVERTIDO: banco com defeito ({integridade})"
        aviso = ""
        if db.execute("SELECT 1 FROM state WHERE key='ajuste_caixa' AND value NOT IN ('\"0\"', 'null')").fetchone():
            aviso = " AVISO: há conciliação de caixa; na versão antiga esta conta ficará parada"
        if _colunas_chave(db) == ["trade_id"]:
            return "nada a fazer" + aviso
        if db.execute("SELECT 1 FROM tn_execucoes GROUP BY trade_id HAVING COUNT(*)>1").fetchone():
            return "NÃO REVERTIDO: há dois negócios com o mesmo número; a versão antiga não os representa"
        if _tem(db, "tn_ordens") and db.execute(
                "SELECT 1 FROM tn_ordens WHERE status IN ('nao_enviada','enviando','incerta','aberta')").fetchone():
            return ("NÃO REVERTIDO: há ordem sem resultado, que a versão antiga não trata; "
                    "concilie na versão atual")
        if _recuperacao_pendente(db, arquivo.parent):
            return "NÃO REVERTIDO: backup restaurado e recuperação não concluída; a versão antiga não a conhece"
        temporaria = Path(f"{arquivo}.antes-reverter.tmp")
        temporaria.unlink(missing_ok=True)  # sobra de uma cópia interrompida
        copia = sqlite3.connect(temporaria)
        db.backup(copia)
        copia.close()
        os.replace(temporaria, f"{arquivo}.antes-reverter")
        db.execute("BEGIN IMMEDIATE")
        db.execute("ALTER TABLE tn_execucoes RENAME TO tn_execucoes_nova")
        db.execute(ANTIGA)
        db.execute("INSERT INTO tn_execucoes SELECT * FROM tn_execucoes_nova")
        linhas = "SELECT * FROM {} ORDER BY trade_id"
        if (db.execute(linhas.format("tn_execucoes")).fetchall()
                != db.execute(linhas.format("tn_execucoes_nova")).fetchall()):
            db.execute("ROLLBACK")
            return "NÃO REVERTIDO: a tabela copiada não confere com a original"
        db.execute("DROP TABLE tn_execucoes_nova")
        db.execute("COMMIT")
        return "revertido" + aviso
    finally:
        db.close()


def _reverter_sem_estourar(arquivo: Path) -> str:
    try:
        return reverter(arquivo)
    except (sqlite3.Error, OSError) as exc:  # um banco com defeito não interrompe os outros
        return f"NÃO REVERTIDO: {type(exc).__name__}: {exc}"


def _reverter_pasta(pasta: Path) -> dict[str, str]:
    resultados = {}
    for arquivo in sorted(pasta.glob("*.db")) if pasta.is_dir() else []:
        resultados[arquivo.name] = _reverter_sem_estourar(arquivo)
        print(f"{arquivo.name}: {resultados[arquivo.name]}", flush=True)
    return resultados


def principal(pasta: Path) -> int:
    """Reversão SEM barreira (só para os testes; a linha de comando usa `proteger`)."""
    resultados = _reverter_pasta(pasta)
    if all(t.startswith("ignorado") for t in resultados.values()):
        print(f"ERRO: nenhum banco de conta Testnet em {pasta}; nada foi revertido")
        return 1
    return 1 if any("NÃO" in t or "AVISO" in t for t in resultados.values()) else 0


def _e_conta(arquivo: Path) -> bool:
    try:
        db = sqlite3.connect(arquivo)
        try:
            return _tem(db, "tn_execucoes")
        finally:
            db.close()
    except sqlite3.Error:
        return True  # ilegível: tratado como conta que não dá para reverter


def _trancada(pasta: Path) -> Path:
    return pasta.with_name(pasta.name + SUFIXO)


def _trancar(pasta: Path) -> Path:
    trancada = _trancada(pasta)
    if not trancada.is_dir():
        os.rename(pasta, trancada)
    elif pasta.is_dir():
        pasta.rmdir()  # só sai se vazia: com dados nos dois lugares, falha e alguém precisa olhar
    if not pasta.exists():
        pasta.write_text(BARREIRA, encoding="utf-8")
    return trancada


def liberar(pasta: Path) -> int:
    """Devolve a pasta ao lugar. Não reverte nem desfaz reversão: a versão atual migra de novo o que já voltou."""
    trancada = _trancada(pasta)
    if not trancada.is_dir():
        print("não há barreira: nada a liberar")
        return 0
    if pasta.is_dir():
        pasta.rmdir()
    elif pasta.exists():
        pasta.unlink()
    os.rename(trancada, pasta)
    print(f"barreira retirada: {pasta} liberada")
    return 0


def proteger(pasta: Path, aceitar_conta_parada: bool = False) -> int:
    """0 = revertido e liberado; 1 = falha; 2 = só avisos não aceitos. Com conta na pasta, 1 e 2 mantêm a barreira."""
    if not _trancada(pasta).is_dir():
        if not pasta.is_dir():
            print(f"ERRO: a pasta {pasta} não existe (volume errado?); nada foi revertido")
            return 1
        bancos = sorted(pasta.glob("*.db"))
        if not bancos and pasta.name == "testnet":
            print("nenhuma conta Testnet: nada a reverter")
            return 0
        if not any(_e_conta(b) for b in bancos):
            print(f"ERRO: nenhum banco de conta Testnet em {pasta}; nada foi revertido")
            return 1
    resultados = _reverter_pasta(_trancar(pasta)).values()
    if any("NÃO" in t for t in resultados):
        print("ERRO: há banco não revertido; a barreira fica e a versão antiga não sobe")
        return 1
    if any("AVISO" in t for t in resultados) and not aceitar_conta_parada:
        print("ERRO: há conta que ficaria parada na versão antiga; proteja as posições dela na corretora e repita "
              "com --aceitar-conta-parada. A barreira fica")
        return 2
    return liberar(pasta)


def verificar(pasta: Path) -> int:
    problemas = []
    if _trancada(pasta).exists() or not pasta.is_dir():
        problemas.append("há barreira de reversão ou a pasta não existe")
    else:
        for arquivo in sorted(pasta.glob("*.db")):
            try:
                db = sqlite3.connect(arquivo)
                try:
                    if _tem(db, "tn_execucoes") and (_colunas_chave(db) != ["trade_id"]
                                                     or db.execute("PRAGMA quick_check").fetchone()[0] != "ok"):
                        problemas.append(f"{arquivo.name}: não está no formato antigo ou está com defeito")
                finally:
                    db.close()
            except sqlite3.Error as exc:
                problemas.append(f"{arquivo.name}: {exc}")
    for problema in problemas:
        print(f"ERRO: {problema}")
    print("verificação: REPROVADA" if problemas else "verificação: a versão antiga pode subir")
    return 1 if problemas else 0


if __name__ == "__main__":
    alvo, opcoes = Path(sys.argv[1]), sys.argv[2:]
    if set(opcoes) - {"--liberar", "--verificar", "--aceitar-conta-parada"}:
        sys.exit(f"opção desconhecida: {opcoes}")
    if "--liberar" in opcoes:
        sys.exit(liberar(alvo))
    if "--verificar" in opcoes:
        sys.exit(verificar(alvo))
    sys.exit(proteger(alvo, "--aceitar-conta-parada" in opcoes))
