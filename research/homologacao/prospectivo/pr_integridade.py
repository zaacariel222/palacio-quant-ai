"""M6: integridade, âncora independente, anti-duplicação e recuperação do arquivo de candles prospectivos.
Não altera `pr_coletor` (código congelado): só o envolve. Nunca apaga dado: o que sai do arquivo principal (linha parcial, lote não confirmado)
vai para `incompletas.bin` na pasta da âncora.

Âncora: arquivo separado (`ancora.jsonl`, em OUTRA pasta) com cadeia própria {n, head, prev, ts, hash}, gravado após cada lote confirmado.
Detecta truncamento (n da âncora > registros) e regravação total/parcial (hash do registro n diverge). Para fechar o último buraco (apagar arquivo
e âncora juntos) a âncora pode ser EXPORTADA (só n e hashes, nenhum dado de mercado) para registro externo, por exemplo commit/tag no repositório."""
import hashlib
import json
import os
import time
from pathlib import Path

import pr_coletor as CO


class ErroAncora(CO.ErroCadeia):
    pass


def pasta_ancora_padrao(arquivo) -> Path:
    a = Path(arquivo)
    return a.parent / f"{a.stem}.ancora"


def _h(prev: str, corpo: dict) -> str:
    return hashlib.sha256((prev + json.dumps(corpo, sort_keys=True, separators=(",", ":"))).encode()).hexdigest()


def _fsync_escrever(caminho: Path, dados: bytes, modo="ab"):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open(modo) as f:
        f.write(dados)
        f.flush()
        os.fsync(f.fileno())


def _quarentena(pasta: Path, rotulo: str, dados: bytes):
    """Guarda à parte, sem nunca apagar: cabeçalho de uma linha + bytes + quebra de linha."""
    _fsync_escrever(pasta / "incompletas.bin", f"#{rotulo} {int(time.time())}\n".encode() + dados + b"\n")


# ------------------------------------------------------------------ linha parcial e retomada
def isolar_parcial(arquivo, pasta) -> bool:
    """Gravação interrompida deixa a última linha sem quebra de linha. Ela é guardada à parte e retirada do arquivo; linhas completas nunca são tocadas."""
    arquivo = Path(arquivo)
    dados = arquivo.read_bytes() if arquivo.exists() else b""
    if not dados or dados.endswith(b"\n"):
        return False
    corte = dados.rfind(b"\n") + 1
    _quarentena(Path(pasta), "linha-parcial", dados[corte:])
    with arquivo.open("r+b") as f:
        f.truncate(corte)
        f.flush()
        os.fsync(f.fileno())
    return True


def _arq_intencao(pasta) -> Path:
    return Path(pasta) / "intencao.json"


def registrar_intencao(arquivo, pasta) -> None:
    arquivo = Path(arquivo)
    tam = arquivo.stat().st_size if arquivo.exists() else 0
    tmp = _arq_intencao(pasta).with_suffix(".tmp")
    Path(pasta).mkdir(parents=True, exist_ok=True)
    tmp.write_text(json.dumps({"tam_antes": tam, "em": time.time()}), encoding="utf-8")
    tmp.replace(_arq_intencao(pasta))


def concluir_intencao(pasta) -> None:
    try:
        _arq_intencao(pasta).unlink()
    except FileNotFoundError:
        pass


def recuperar(arquivo, pasta) -> dict:
    """Lote tudo-ou-nada: se a execução anterior morreu depois de começar a gravar e antes de confirmar (âncora), os bytes do lote não confirmado
    vão para a quarentena e o arquivo volta ao último ponto íntegro; a próxima coleta refaz o lote (é idempotente)."""
    arquivo, pasta = Path(arquivo), Path(pasta)
    r = {"parcial_isolada": False, "lote_revertido_bytes": 0}
    ia = _arq_intencao(pasta)
    if ia.exists():
        try:
            tam0 = int(json.loads(ia.read_text(encoding="utf-8"))["tam_antes"])
        except (ValueError, KeyError, TypeError):
            raise ErroAncora("registro de intenção ilegível: recuperação manual necessária (nada foi alterado)") from None
        tam = arquivo.stat().st_size if arquivo.exists() else 0
        if tam < tam0:
            raise ErroAncora("arquivo menor que no início da execução interrompida: truncamento (nada foi alterado)")
        if tam > tam0:
            dados = arquivo.read_bytes()
            _quarentena(pasta, "lote-nao-confirmado", dados[tam0:])
            with arquivo.open("r+b") as f:
                f.truncate(tam0)
                f.flush()
                os.fsync(f.fileno())
            r["lote_revertido_bytes"] = tam - tam0
        concluir_intencao(pasta)
    r["parcial_isolada"] = isolar_parcial(arquivo, pasta)
    return r


# ------------------------------------------------------------------ âncora independente
def ler_ancoras(pasta) -> list[dict]:
    caminho = Path(pasta) / "ancora.jsonl"
    if not caminho.exists():
        return []
    out, prev = [], ""
    for i, x in enumerate(caminho.read_text(encoding="utf-8").splitlines(), 1):
        try:
            e = json.loads(x)
            ok = e["prev"] == prev and e["hash"] == _h(prev, {"n": e["n"], "head": e["head"], "ts": e["ts"]})
        except (ValueError, KeyError, TypeError):
            ok = False
        if not ok:
            raise ErroAncora(f"âncora adulterada ou ilegível na linha {i}")
        if out and e["n"] < out[-1]["n"]:
            raise ErroAncora(f"âncora com contagem decrescente na linha {i}")
        out.append(e)
        prev = e["hash"]
    return out


def conferir_ancora(recs: list[dict], ancoras: list[dict]) -> None:
    """Toda âncora já registrada precisa continuar valendo no arquivo de dados."""
    for e in ancoras:
        if e["n"] > len(recs):
            raise ErroAncora(f"truncamento: a âncora registra {e['n']} registros e o arquivo tem {len(recs)}")
        cab = recs[e["n"] - 1]["hash"] if e["n"] else CO.GENESE
        if cab != e["head"]:
            raise ErroAncora(f"regravação: o registro {e['n']} não confere com a âncora")


def gravar_ancora(recs: list[dict], pasta, ts=None) -> dict:
    anc = ler_ancoras(pasta)
    n, head = len(recs), (recs[-1]["hash"] if recs else CO.GENESE)
    if anc and anc[-1]["n"] == n and anc[-1]["head"] == head:
        return anc[-1]
    prev = anc[-1]["hash"] if anc else ""
    corpo = {"n": n, "head": head, "ts": int(time.time()) if ts is None else int(ts)}
    e = {**corpo, "prev": prev, "hash": _h(prev, corpo)}
    _fsync_escrever(Path(pasta) / "ancora.jsonl", (json.dumps(e, sort_keys=True) + "\n").encode())
    return e


def exportar_ancora(arquivo, pasta) -> dict:
    """Registro externo: só contagem e hashes (nenhum candle, nenhum dado privado). Pode ser commitado no repositório/tag."""
    recs = CO._ler(arquivo)
    CO._estado(recs)
    anc = ler_ancoras(pasta)
    conferir_ancora(recs, anc)
    if not anc:
        raise ErroAncora("sem âncora para exportar")
    u = anc[-1]
    return {"versao": 1, "n": u["n"], "head": u["head"], "ancora_hash": u["hash"], "inicio_ms": CO.INICIO_MS}


def conferir_exportada(arquivo, pasta, exportada: dict) -> None:
    """Confere o arquivo E a pasta de âncora contra um registro externo (detecta apagar-tudo-e-regravar)."""
    recs = CO._ler(arquivo)
    CO._estado(recs)
    n = int(exportada["n"])
    if n > len(recs):
        raise ErroAncora("truncamento em relação ao registro externo")
    if (recs[n - 1]["hash"] if n else CO.GENESE) != exportada["head"]:
        raise ErroAncora("regravação em relação ao registro externo")
    if exportada.get("ancora_hash") and exportada["ancora_hash"] not in {e["hash"] for e in ler_ancoras(pasta)}:
        raise ErroAncora("a pasta de âncora não contém o registro externo")


# ------------------------------------------------------------------ verificação completa
def verificar_integridade(arquivo, pasta=None) -> dict:
    """Não levanta: devolve {ok, registros, problemas}. Cadeia de hash completa, continuidade, duplicatas, linha parcial e âncora."""
    arquivo = Path(arquivo)
    pasta = pasta or pasta_ancora_padrao(arquivo)
    problemas, recs = [], []
    dados = arquivo.read_bytes() if arquivo.exists() else b""
    parcial = bool(dados) and not dados.endswith(b"\n")
    if parcial:
        problemas.append("linha parcial no fim do arquivo (gravação interrompida): rode a recuperação")
        dados = dados[: dados.rfind(b"\n") + 1]
    linhas = dados.decode("utf-8", "replace").splitlines()
    vistos = set()
    for i, x in enumerate(linhas, 1):
        try:
            r = json.loads(x)
            k = (r["symbol"], r["open_time"])
        except (ValueError, KeyError, TypeError):
            problemas.append(f"linha {i} ilegível")
            recs = None
            break
        if k in vistos:
            problemas.append(f"duplicata do candle {k[0]} {k[1]} (linha {i})")
        vistos.add(k)
        recs.append(r)
    if recs is not None:
        try:
            CO._estado(recs)
        except CO.ErroColeta as e:
            problemas.append(str(e))
        try:
            conferir_ancora(recs, ler_ancoras(pasta))
        except CO.ErroColeta as e:
            problemas.append(str(e))
    return {"ok": not problemas, "registros": len(recs or []), "problemas": problemas, "parcial": parcial}
