"""Manifesto reproduzivel dos 76 ZIPs (Binance Vision, spot, klines 1h, BTCUSDT/ETHUSDT). Simulacao/pesquisa; sem chave, sem chamada paga.
Baixa SOMENTE de https://data.binance.vision (host exato, so GET), nunca arquivo cujo dia coberto seja >= 2026-12-16, confere sha256 contra o
.CHECKSUM oficial e contra o manifesto, confere cobertura de velas (esperada x encontrada, buracos, duplicadas) e FALHA (exit 1) se algo divergir.
Nada dos ZIPs e executado (so zipfile + csv).  Python -I recomendado.
Uso:
  python -I mv_baixar_e_verificar.py --gerar <manifesto.json> <pasta_zips>      # monta manifesto a partir da lista oficial e da pasta (baixa se faltar)
  python -I mv_baixar_e_verificar.py <manifesto.json> <pasta_zips> [--sem-rede]  # baixa o que faltar, verifica tudo; --sem-rede nao baixa nem busca .CHECKSUM
"""
import csv, datetime as dt, hashlib, io, json, os, re, sys, urllib.request, zipfile
from urllib.parse import urlparse

HOST = "data.binance.vision"
CORTE = dt.date(2026, 12, 16)
ATIVOS = ("BTCUSDT", "ETHUSDT")
ER = re.compile(r"^/data/spot/(monthly|daily)/klines/([A-Z]+)/1h/\2-1h-(\d{4}-\d{2}(?:-\d{2})?)\.zip$")


class Divergencia(Exception):
    pass


def lista():
    itens = []
    for a in ATIVOS:
        y, m = 2025, 1
        while (y, m) < (2026, 12):
            itens.append((a, "monthly", f"{y:04d}-{m:02d}"))
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        d = dt.date(2026, 12, 1)
        while d <= dt.date(2026, 12, 15):
            itens.append((a, "daily", d.isoformat()))
            d += dt.timedelta(days=1)
    return itens


def url_de(a, per, tag):
    return f"https://{HOST}/data/spot/{per}/klines/{a}/1h/{a}-1h-{tag}.zip"


def periodo(per, tag):
    """(inicio, fim_exclusivo) como datetimes UTC; fim_exclusivo e o primeiro instante NAO coberto."""
    if per == "daily":
        d = dt.date.fromisoformat(tag)
        i, f = d, d + dt.timedelta(days=1)
    else:
        y, m = int(tag[:4]), int(tag[5:7])
        i = dt.date(y, m, 1)
        f = dt.date(y + (m == 12), 1 if m == 12 else m + 1, 1)
    u = dt.timezone.utc
    return dt.datetime(i.year, i.month, i.day, tzinfo=u), dt.datetime(f.year, f.month, f.day, tzinfo=u)


def validar_url(u):
    """Rejeita qualquer coisa fora do formato esperado, outro host, ou dia coberto >= 2026-12-16. Aceita tambem o sufixo .CHECKSUM."""
    p = urlparse(u)
    if p.scheme != "https" or p.hostname != HOST or p.port is not None or p.query or p.fragment or p.username:
        raise Divergencia(f"url fora de https://{HOST}: {u}")
    m = ER.match(p.path[:-9] if p.path.endswith(".CHECKSUM") else p.path)
    if not m:
        raise Divergencia(f"caminho fora do padrao: {u}")
    per, ativo, tag = m.groups()
    if ativo not in ATIVOS:
        raise Divergencia(f"par nao previsto: {ativo}")
    if (per == "daily") != (len(tag) == 10):
        raise Divergencia(f"periodo/data incoerentes: {u}")
    ini, fim = periodo(per, tag)
    if fim.date() > CORTE:  # ultimo dia coberto = fim-1 dia; >= CORTE proibido
        raise Divergencia(f"dado reservado (dia >= {CORTE}): {u}")
    return per, ativo, tag


def fetch_real(u):
    validar_url(u.replace(".CHECKSUM", "") if u.endswith(".CHECKSUM") else u)
    req = urllib.request.Request(u, headers={"User-Agent": "mv-verify/1"}, method="GET")
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def cobertura(dados, per, tag):
    ini, fim = periodo(per, tag)
    esp = set(range(int(ini.timestamp()), int(fim.timestamp()), 3600))
    achadas, dup = [], 0
    with zipfile.ZipFile(io.BytesIO(dados)) as z:
        if z.testzip() is not None:
            raise Divergencia("zip corrompido")
        for nome in z.namelist():
            if not nome.endswith(".csv"):
                continue
            for lin in csv.reader(io.TextIOWrapper(z.open(nome), "utf-8")):
                if lin and lin[0].isdigit():
                    t = int(lin[0])
                    achadas.append(t // 10**6 if t > 10**14 else t // 1000)
    s = set(achadas)
    dup = len(achadas) - len(s)
    buracos = sorted(esp - s)
    fora = sorted(s - esp)
    return {"velas_esperadas": len(esp), "velas_encontradas": len(s & esp), "duplicadas": dup, "fora_do_periodo": len(fora),
            "buracos": [dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M") for t in buracos[:50]], "n_buracos": len(buracos)}


def registro(a, per, tag, destino, fetch, rede=True, anterior=None):
    u = url_de(a, per, tag)
    validar_url(u)
    caminho = os.path.join(destino, u.rsplit("/", 1)[1])
    baixado = False
    if not os.path.exists(caminho):
        if not rede:
            raise Divergencia(f"arquivo ausente (modo sem rede): {caminho}")
        dados = fetch(u)
        open(caminho, "wb").write(dados)
        baixado = True
    dados = open(caminho, "rb").read()
    h = hashlib.sha256(dados).hexdigest()
    ini, fim = periodo(per, tag)
    reg = {"url": u, "par": a, "intervalo": "1h", "tipo": per, "data_coberta": tag,
           "periodo_coberto": [ini.strftime("%Y-%m-%dT%H:%M"), fim.strftime("%Y-%m-%dT%H:%M") + " (exclusivo)"],
           "tamanho_bytes": len(dados), "sha256": h}
    if rede:
        oficial = fetch(u + ".CHECKSUM").decode().split()[0].lower()
        reg["sha256_oficial"] = oficial
        reg["oficial_reconferido_agora"] = True
    else:
        reg["sha256_oficial"] = (anterior or {}).get("sha256_oficial")
        reg["oficial_reconferido_agora"] = False
    reg.update(cobertura(dados, per, tag))
    reg["baixado_nesta_execucao"] = baixado
    return reg


def problemas(reg, anterior=None):
    p = []
    if reg["sha256"] != reg["sha256_oficial"]:
        p.append("sha256 diverge do .CHECKSUM oficial")
    if anterior and anterior.get("sha256") and anterior["sha256"] != reg["sha256"]:
        p.append("sha256 diverge do manifesto")
    if anterior and anterior.get("tamanho_bytes") not in (None, reg["tamanho_bytes"]):
        p.append("tamanho diverge do manifesto")
    if reg["velas_encontradas"] != reg["velas_esperadas"] or reg["n_buracos"] or reg["duplicadas"] or reg["fora_do_periodo"]:
        p.append("cobertura incompleta/duplicada")
    return p


def rodar(manifesto, destino, fetch=fetch_real, gerar=False, rede=True):
    os.makedirs(destino, exist_ok=True)
    if gerar:
        itens = [(a, per, tag, None) for a, per, tag in lista()]
    else:
        m = json.load(open(manifesto, encoding="utf-8"))
        itens = [(i["par"], i["tipo"], i["data_coberta"], i) for i in m["itens"]]
        esperado = {(a, per, tag) for a, per, tag in lista()}
        if {(a, per, tag) for a, per, tag, _ in itens} != esperado:
            raise Divergencia("manifesto nao corresponde a lista oficial de 76 arquivos")
    out, falhas = [], []
    for a, per, tag, ant in itens:
        reg = registro(a, per, tag, destino, fetch, rede, ant)
        pr = problemas(reg, ant)
        reg["problemas"] = pr
        out.append(reg)
        falhas += [f"{a} {per} {tag}: {x}" for x in pr]
    res = {"fonte": f"https://{HOST}", "corte_exclusivo": CORTE.isoformat(), "total": len(out),
           "velas_esperadas_total": sum(r["velas_esperadas"] for r in out), "velas_encontradas_total": sum(r["velas_encontradas"] for r in out),
           "verificados": sum(1 for r in out if not r["problemas"]), "itens": out}
    if gerar:  # o manifesto guarda so campos deterministicos
        est = {k: v for k, v in res.items() if k != "itens"}
        est["itens"] = [{k: v for k, v in r.items() if k not in ("baixado_nesta_execucao", "oficial_reconferido_agora", "problemas")} for r in out]
        json.dump(est, open(manifesto, "w", encoding="utf-8"), indent=1)
    return res, falhas


def main(argv):
    rede = "--sem-rede" not in argv
    gerar = "--gerar" in argv
    a = [x for x in argv if not x.startswith("--")]
    res, falhas = rodar(a[0], a[1], gerar=gerar, rede=rede)
    print(f"{res['verificados']}/{res['total']} verificados; velas {res['velas_encontradas_total']}/{res['velas_esperadas_total']}")
    for f in falhas:
        print("FALHA:", f)
    return 1 if falhas or res["verificados"] != res["total"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
