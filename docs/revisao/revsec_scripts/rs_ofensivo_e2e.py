"""Ataques ao E2E/operacao. Uso: python rs_ofensivo_e2e.py <raiz_repo>. Sem rede, isolado, SQLite descartavel."""
import sys, io, json, tarfile, tempfile, shutil, sqlite3, hashlib
from pathlib import Path
RAIZ = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(RAIZ / "research/homologacao/operacao"))
import e2e_cenarios as E
from decimal import Decimal as D
from palacio.schemas import Action, utcnow
from palacio import backup_contas as BC
R = {}
def reg(k, v): R[k] = v; print(k, "=>", v, flush=True)

# B1: HALT do SISTEMA vs testnet montada como no E2E (sem parada_global)
tmp = Path(tempfile.mkdtemp())
svc, fake, c = E.testnet(tmp / "t")
svc.emergency_stop(by="rs")
out = svc.testnet.replicar(E.tn_dec(key="b1"), E.tn_cot(), utcnow(), D("10000"))
reg("B1_e2e_testnet_sem_fio_parada_global_BUY_apos_emergency_stop", out[0]["resultado"] + f" ordens_na_corretora={len(fake.enviadas)}")
# B1b: com a fiacao real do Service (parada_global=store.halt)
svc.testnet.parada_global = lambda: bool(svc.store.get("halt", False))
out = svc.testnet.replicar(E.tn_dec(key="b1b"), E.tn_cot(), utcnow(), D("10000"))
reg("B1b_com_fio_real_BUY_apos_emergency_stop", out[0]["resultado"] + f" ordens={len(fake.enviadas)}")
# B2: HALT: SELL/CLOSE sem posicao, BUY disfarcado, CLOSE>pos
b = E.broker(); ag = utcnow()
b.execute(E.decisao(key="p", qty="5", now=ag), E.cot(at=ag), ag)
b._store.put("halt", True)
t = ag + __import__("datetime").timedelta(seconds=400)
for nome, d in (("BUY", E.decisao(key="h1", qty="1", now=t)), ("CLOSE_simbolo_sem_posicao", E.decisao(Action.CLOSE, key="h2", symbol="ETHUSDT", now=t)),
                ("SELL_maior_que_posicao", E.decisao(Action.SELL, qty="50", key="h3", now=t))):
    q = E.cot(at=t); q.update(E.cot(symbol="ETHUSDT", at=t))
    r, f = b.execute(d, q, t); reg("B2_HALT_" + nome, f"fill={f is not None} motivos={r.reasons}")
reg("B2_posicoes_finais", {k: str(v) for k, v in b.portfolio.positions.items()})
# B3: replay: mesma decisao com id novo mas mesma dedupe_key apos "reinicio"; e sem dedupe_key
import tempfile as T
db = Path(tempfile.mkdtemp()) / "s.db"
b1 = E.broker(E.Store(db)); d = E.decisao(key=None, qty="1"); b1.execute(d, E.cot(), utcnow()); del b1
b2 = E.broker(E.Store(db)); r, f = b2.execute(d, E.cot(), utcnow()); reg("B3_replay_mesma_decisao_sem_dedupe_key_apos_reinicio", f"fill={f is not None} {r.reasons}")
d2 = E.decisao(key=None, qty="1"); r, f = b2.execute(d2, E.cot(), utcnow()); reg("B3b_decisao_nova_identica_sem_key", f"fill={f is not None} {r.reasons}")
# B4: pacote de backup adulterado de forma CONSISTENTE (muda o banco E o manifesto)
svc, fake, c = E.testnet(tmp / "t2"); svc.testnet.replicar(E.tn_dec(key="b4"), E.tn_cot(), utcnow(), D("10000"))
orig = tmp / "t2" / "contas"; pac = BC.uma_vez(orig, tmp / "bk")
x = tmp / "x"; x.mkdir()
with tarfile.open(pac) as t_: t_.extractall(x, filter="data")
man = json.loads((x / "contas/manifesto.json").read_text()); nome = next(iter(man["carteiras"]))
dbp = x / "contas" / nome
con = sqlite3.connect(dbp); tabs = [r[0] for r in con.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
con.execute("create table fraude(a)"); con.commit(); con.close()
info = BC._info(dbp); man["carteiras"][nome] = {**info, "sha256": BC._sha(dbp)}
(x / "contas/manifesto.json").write_text(json.dumps(man, indent=2, sort_keys=True))
ad = tmp / "bk" / "adulterado_consistente.tar.gz"
with tarfile.open(ad, "w:gz") as t_: t_.add(x / "contas", arcname="contas")
try: BC.verificar(ad); reg("B4_pacote_adulterado_consistente", "ACEITO pela verificacao (manifesto no proprio pacote, sem assinatura/HMAC)")
except Exception as e: reg("B4_pacote_adulterado_consistente", "RECUSADO " + str(e)[:60])
# B5: pacote com symlink / traversal
sl = tmp / "sl.tar.gz"
with tarfile.open(sl, "w:gz") as t_:
    ti = tarfile.TarInfo("contas/../../evil"); ti.size = 0; t_.addfile(ti, io.BytesIO(b""))
try: BC.verificar(sl); reg("B5_traversal", "ACEITO")
except Exception as e: reg("B5_traversal", "RECUSADO " + type(e).__name__)
shutil.rmtree(tmp, ignore_errors=True)
