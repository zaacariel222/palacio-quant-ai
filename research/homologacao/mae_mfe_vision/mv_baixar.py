"""Baixa SOMENTE zips publicos de https://data.binance.vision (spot klines 1h) e confere o .CHECKSUM oficial (sha256).
Nao executa nada dos zips. Corte duro: nenhum arquivo com dia >= 2026-12-16. Uso: python -I mv_baixar.py <dir_destino_novo> <manifesto.json>"""
import hashlib, json, os, sys, urllib.request, datetime as dt

BASE = "https://data.binance.vision/data/spot"
ATIVOS = ("BTCUSDT", "ETHUSDT")
CORTE = dt.date(2026, 12, 16)  # reservado: dia >= CORTE nunca baixado


def lista():
    itens = []
    for a in ATIVOS:
        y, m = 2025, 1  # 2025-01/02 nao cobrem operacoes (aquecimento); lista final de 76 conferida contra a cobertura 34.272 velas
        while (y, m) < (2026, 12):
            itens.append((a, "monthly", f"{y:04d}-{m:02d}"))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        d = dt.date(2026, 12, 1)
        while d <= dt.date(2026, 12, 15):  # ultima saida das 429 ops: 2026-12-14T02; 12-15 ainda < corte 12-16
            itens.append((a, "daily", d.isoformat()))
            d += dt.timedelta(days=1)
    for a, per, tag in itens:  # trava de seguranca
        ultimo = dt.date.fromisoformat(tag if per == "daily" else tag + "-28")
        assert ultimo < CORTE
    return itens


def url(a, per, tag):
    return f"{BASE}/{per}/klines/{a}/1h/{a}-1h-{tag}.zip"


def get(u):
    assert u.startswith("https://data.binance.vision/")
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "mv-audit/1"}), timeout=60) as r:
        return r.read()


def main(dest, manifesto):
    os.makedirs(dest, exist_ok=False) if not os.path.isdir(dest) else None
    if os.listdir(dest) and not os.path.exists(os.path.join(dest, ".mv_ok")):
        pass
    out = []
    for a, per, tag in lista():
        u = url(a, per, tag)
        nome = os.path.join(dest, u.rsplit("/", 1)[1])
        reg = {"ativo": a, "periodo": per, "tag": tag, "url": u}
        try:
            if not os.path.exists(nome):
                dados = get(u)
                open(nome, "wb").write(dados)
            dados = open(nome, "rb").read()
            chk = get(u + ".CHECKSUM").decode().split()[0].lower()
            h = hashlib.sha256(dados).hexdigest()
            reg.update(tamanho=len(dados), sha256=h, sha256_oficial=chk, verificado=(h == chk))
        except Exception as e:  # noqa
            reg.update(erro=repr(e)[:200], verificado=False)
        out.append(reg)
        print(a, per, tag, reg.get("verificado"), reg.get("erro", ""), flush=True)
    json.dump({"fonte": "https://data.binance.vision", "total": len(out), "verificados": sum(1 for r in out if r["verificado"]), "itens": out},
              open(manifesto, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
