"""Fase 24-J: verificação diária, SÓ DE LEITURA, da integridade do teste oficial, do V3 e da observação B.

    python verificar_integridade.py ENTRADAS SAIDA [--base]

ENTRADAS (montado só para leitura) contém:
  oficial/audit.csv     trilha de auditoria da produção desde 16/12 (id, event, created_at, prev, hash, payload)
  oficial/ia.csv        custo de IA por dia (day, usd, chamadas)
  v3/registro.jsonl     registro encadeado da sombra do V3
  b/registro_b.jsonl    registro encadeado da observação B
  codigo_v3/, codigo_b/ códigos congelados
  dados_v3/1d, dados_b/d1  dados públicos usados pelas sombras
SAIDA recebe AAAA-MM-DD.json e uma linha encadeada em resumo.jsonl. Com --base grava a impressão digital dos
códigos congelados (feita uma vez, na instalação). Sai com código 1 se algo falhar.

Não muda nada fora de SAIDA: não altera parâmetros, dados, registros nem a produção.
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

INICIO_OFICIAL = datetime(2026, 12, 16, tzinfo=timezone.utc)
SIMBOLOS = ("BTCUSDT", "ETHUSDT")
LIMITE_IA_DIA, LIMITE_IA_MES = 0.50, 5.00
EXCLUIDOS = ("UUSDT", "USDEUSDT", "RWUSDUSDT", "KGSTUSDT", "USDSOLDUSDT")
csv.field_size_limit(1 << 30)


def _digest_oficial(*partes: str) -> str:           # = palacio.store._digest
    return hashlib.sha256(json.dumps(partes).encode()).hexdigest()


def _hash_registro(x) -> str:                         # = sombra_v3._hash = sombra_b._hash
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def cadeia_registro(arq: Path) -> dict:
    if not arq.exists():
        return {"ok": False, "erro": "registro ausente"}
    prev, n = "0" * 64, 0
    for n, linha in enumerate(arq.read_text(encoding="utf-8").splitlines(), 1):
        c = json.loads(linha)
        if c.get("prev") != prev or c.get("hash") != _hash_registro({k: v for k, v in c.items() if k != "hash"}):
            return {"ok": False, "erro": f"cadeia quebrada na linha {n}", "linhas": n}
        prev = c["hash"]
    ultima = json.loads(linha) if n else {}
    return {"ok": True, "linhas": n, "ultima": {k: ultima.get(k) for k in ("tipo", "situacao", "executado_em", "dia")
                                                if k in ultima}}


def auditoria_oficial(arq: Path, agora: datetime) -> dict:
    linhas = list(csv.reader(arq.open(encoding="utf-8", newline="")))
    problemas, prev, horas = [], None, {s: set() for s in SIMBOLOS}
    for id_, event, created, stored_prev, digest, payload in linhas:
        if prev is not None and stored_prev != prev:
            problemas.append(f"elo quebrado no registro {id_}")
        if _digest_oficial(stored_prev, event, payload, created) != digest:
            problemas.append(f"conteúdo alterado no registro {id_}")
        prev = digest
        if event == "meeting":
            m = json.loads(payload)
            if m.get("symbol") in horas:
                horas[m["symbol"]].add(m["at"][:13])
    esperadas, h = set(), INICIO_OFICIAL
    while h <= agora - timedelta(hours=1):
        esperadas.add(h.strftime("%Y-%m-%dT%H"))
        h += timedelta(hours=1)
    faltas = {s: sorted(esperadas - horas[s]) for s in SIMBOLOS}
    return {"ok": not problemas, "registros": len(linhas), "problemas": problemas[:20],
            "reunioes": {s: len(horas[s]) for s in SIMBOLOS}, "horas_esperadas": len(esperadas),
            "horas_sem_reuniao": {s: v[-24:] for s, v in faltas.items()},
            "n_horas_sem_reuniao": {s: len(v) for s, v in faltas.items()}}


def custos_ia(arq: Path, agora: datetime) -> dict:
    dias = {d: (float(u or 0), int(n or 0)) for d, u, n in csv.reader(arq.open(encoding="utf-8"))}
    mes = sum(u for d, (u, _) in dias.items() if d.startswith(agora.strftime("%Y-%m")))
    estouro = [d for d, (u, _) in dias.items() if u > LIMITE_IA_DIA + 1e-9]
    return {"ok": not estouro and mes <= LIMITE_IA_MES + 1e-9, "mes_usd": round(mes, 4),
            "dias_acima_do_limite": estouro, "por_dia": {d: round(u, 4) for d, (u, _) in sorted(dias.items())[-7:]}}


def impressao(pasta: Path) -> dict:
    return {str(p.relative_to(pasta)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(pasta.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def comparar_codigo(atual: dict, base: dict) -> dict:
    mudou = sorted(k for k in base if k in atual and atual[k] != base[k])
    sumiu, novo = sorted(set(base) - set(atual)), sorted(set(atual) - set(base))
    return {"ok": not (mudou or sumiu or novo), "alterados": mudou, "removidos": sumiu, "novos": novo}


def dados(pasta: Path, sufixo: str, exigidos=SIMBOLOS) -> dict:
    """Todos os arquivos: datas em ordem e sem repetição. Lacunas de dias só são falha nos `exigidos` (pares
    deslistados ou suspensos podem ter lacunas legítimas). O V3 não usa BTC/ETH (universo sem as grandes)."""
    arquivos = sorted(pasta.glob(f"*{sufixo}"))
    problemas = [a.name for a in arquivos if a.name[:-len(sufixo)] in EXCLUIDOS]
    problemas += [f"{s}{sufixo} ausente" for s in exigidos if not (pasta / f"{s}{sufixo}").exists()]
    ultimo = 0
    for a in arquivos:
        t = [int(r[0]) for r in csv.reader(a.open(encoding="utf-8")) if r]
        if any(b <= x for x, b in zip(t, t[1:])):
            problemas.append(f"{a.name}: datas repetidas ou fora de ordem")
        if a.name[:-len(sufixo)] in exigidos and any(b - x != 86_400_000 for x, b in zip(t, t[1:])):
            problemas.append(f"{a.name}: lacuna de dias")
        ultimo = max(ultimo, t[-1] if t else 0)
    return {"ok": not problemas, "arquivos": len(arquivos), "problemas": problemas[:20],
            "ultimo_dia": datetime.fromtimestamp(ultimo / 1000, timezone.utc).date().isoformat() if ultimo else None}


def main(entradas, saida, base=False, agora=None):
    E, S = Path(entradas), Path(saida)
    S.mkdir(parents=True, exist_ok=True)
    agora = agora or datetime.now(timezone.utc)
    codigos = {"v3": impressao(E / "codigo_v3"), "b": impressao(E / "codigo_b")}
    arq_base = S / "base_codigo.json"
    if base:
        arq_base.write_text(json.dumps({"gravada_em": agora.isoformat(), **codigos}, indent=1), encoding="utf-8")
    ref = json.loads(arq_base.read_text(encoding="utf-8")) if arq_base.exists() else None
    r = {"verificado_em": agora.isoformat(), "somente_leitura": True,
         "oficial": auditoria_oficial(E / "oficial/audit.csv", agora),
         "ia": custos_ia(E / "oficial/ia.csv", agora),
         "v3_registro": cadeia_registro(E / "v3/registro.jsonl"),
         "b_registro": cadeia_registro(E / "b/registro_b.jsonl"),
         "v3_codigo": comparar_codigo(codigos["v3"], ref["v3"]) if ref else {"ok": False, "erro": "sem base"},
         "b_codigo": comparar_codigo(codigos["b"], ref["b"]) if ref else {"ok": False, "erro": "sem base"},
         "v3_dados": dados(E / "dados_v3/1d", "_1d.csv", exigidos=()),
         "b_dados": dados(E / "dados_b/d1", "_1d.csv")}
    falhas = [k for k, v in r.items() if isinstance(v, dict) and v.get("ok") is False]
    # horas sem reunião não quebram a cadeia, mas são registradas como alerta (worker parado, VPS fora do ar)
    alertas = [f"{s}: {n} hora(s) sem reunião" for s, n in r["oficial"]["n_horas_sem_reuniao"].items() if n]
    r.update({"falhas": falhas, "alertas": alertas, "ok": not falhas})
    (S / f"{agora:%Y-%m-%d}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    resumo = S / "resumo.jsonl"
    prev = json.loads(resumo.read_text(encoding="utf-8").splitlines()[-1])["hash"] if resumo.exists() and \
        resumo.read_text(encoding="utf-8").strip() else "0" * 64
    linha = {"em": agora.isoformat(), "ok": r["ok"], "falhas": falhas, "alertas": alertas, "prev": prev}
    linha["hash"] = _hash_registro(linha)
    with resumo.open("a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    print(json.dumps({"ok": r["ok"], "falhas": falhas, "alertas": alertas}, ensure_ascii=False))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2], base="--base" in sys.argv))
