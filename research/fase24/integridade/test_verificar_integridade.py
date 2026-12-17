import csv
import hashlib
import json
from datetime import datetime, timezone

import verificar_integridade as V

AGORA = datetime(2026, 12, 16, 3, 5, tzinfo=timezone.utc)


def _registro(arq, n=3):
    prev = "0" * 64
    with arq.open("w", encoding="utf-8") as f:
        for i in range(n):
            c = {"tipo": "execucao", "i": i, "prev": prev}
            c["hash"] = V._hash_registro(c)
            prev = c["hash"]
            f.write(json.dumps(c, ensure_ascii=False) + "\n")


def _montar(tmp, falhar_auditoria=False):
    E = tmp / "e"
    (E / "oficial").mkdir(parents=True)
    linhas, prev = [], ""
    for i, h in enumerate(range(3)):
        for s in V.SIMBOLOS:
            payload = json.dumps({"symbol": s, "at": f"2026-12-16T0{h}:00:05+00:00"})
            created = f"2026-12-16T0{h}:00:06"
            d = V._digest_oficial(prev, "meeting", payload, created)
            linhas.append([str(len(linhas) + 1), "meeting", created, prev, d, payload])
            prev = d
    if falhar_auditoria:
        linhas[2][5] = linhas[2][5].replace("BTC", "XRP")
    with (E / "oficial/audit.csv").open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows(linhas)
    (E / "oficial/ia.csv").write_text("2026-12-16,0.05,3\n", encoding="utf-8")
    for p in ("v3", "b"):
        (E / p).mkdir()
    _registro(E / "v3/registro.jsonl"); _registro(E / "b/registro_b.jsonl")
    for p in ("codigo_v3", "codigo_b"):
        (E / p).mkdir(); (E / p / "x.py").write_text("print(1)\n")
    for p, sub in (("dados_v3", "1d"), ("dados_b", "d1")):
        (E / p / sub).mkdir(parents=True)
        for s in V.SIMBOLOS:
            (E / p / sub / f"{s}_1d.csv").write_text("".join(f"{t * 86_400_000},1,1,1,1,1\n" for t in range(5)))
    return E


def test_tudo_integro(tmp_path):
    E = _montar(tmp_path)
    assert V.main(E, tmp_path / "s", base=True, agora=AGORA) == 0
    r = json.loads((tmp_path / "s/2026-12-16.json").read_text(encoding="utf-8"))
    assert r["ok"] and r["oficial"]["reunioes"] == {"BTCUSDT": 3, "ETHUSDT": 3} and not r["alertas"]


def test_detecta_auditoria_alterada_codigo_mudado_e_cadeia_quebrada(tmp_path):
    E = _montar(tmp_path, falhar_auditoria=True)
    V.main(E, tmp_path / "s", base=True, agora=AGORA)
    (E / "codigo_b/x.py").write_text("print(2)\n")
    linhas = (E / "v3/registro.jsonl").read_text(encoding="utf-8").splitlines()
    (E / "v3/registro.jsonl").write_text("\n".join(linhas[:1] + linhas[2:]) + "\n", encoding="utf-8")
    assert V.main(E, tmp_path / "s", agora=AGORA) == 1
    r = json.loads((tmp_path / "s/2026-12-16.json").read_text(encoding="utf-8"))
    assert set(r["falhas"]) == {"oficial", "v3_registro", "b_codigo"}
    assert r["b_codigo"]["alterados"] == ["x.py"]


def test_detecta_estavel_de_volta_lacuna_e_ia_acima_do_limite(tmp_path):
    E = _montar(tmp_path)
    (E / "dados_b/d1/UUSDT_1d.csv").write_text("0,1,1,1,1,1\n")
    (E / "dados_b/d1/BTCUSDT_1d.csv").write_text("0,1,1,1,1,1\n172800000,1,1,1,1,1\n")
    (E / "dados_v3/1d/AAAUSDT_1d.csv").write_text("86400000,1,1,1,1,1\n0,1,1,1,1,1\n")
    (E / "oficial/ia.csv").write_text("2026-12-16,0.75,40\n", encoding="utf-8")
    assert V.main(E, tmp_path / "s", base=True, agora=AGORA) == 1
    r = json.loads((tmp_path / "s/2026-12-16.json").read_text(encoding="utf-8"))
    assert {"b_dados", "v3_dados", "ia"} <= set(r["falhas"])


def test_hora_sem_reuniao_vira_alerta(tmp_path):
    E = _montar(tmp_path)
    V.main(E, tmp_path / "s", base=True, agora=datetime(2026, 12, 16, 6, 5, tzinfo=timezone.utc))
    r = json.loads((tmp_path / "s/2026-12-16.json").read_text(encoding="utf-8"))
    assert r["ok"] and r["oficial"]["n_horas_sem_reuniao"]["BTCUSDT"] == 3 and r["alertas"]
    resumo = (tmp_path / "s/resumo.jsonl").read_text(encoding="utf-8").splitlines()
    assert json.loads(resumo[-1])["prev"] == "0" * 64
