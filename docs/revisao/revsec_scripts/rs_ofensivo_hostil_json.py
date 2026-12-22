"""JSON/markdown hostil de outra inteligencia contra grok_verifica, recibo_leitura, kc_gatilho, kc_sync. Uso: python rs_ofensivo_hostil_json.py <raiz_repo>"""
import json, subprocess, sys, tempfile, os
from pathlib import Path
RAIZ = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(RAIZ / "tools" / "conhecimento"))
import kc, grok_verifica as GV, recibo_leitura as RL, kc_gatilho as GT, kc_sync as SY
def g(r, *a): return subprocess.run(["git", "-C", str(r), *a], check=True, capture_output=True, text=True).stdout.strip()
def novo():
    r = Path(tempfile.mkdtemp()) / "r"; r.mkdir(); g(r, "init", "-q", "-b", "main"); g(r, "config", "user.email", "t@t.t"); g(r, "config", "user.name", "t"); return r
def commit(r, arqs, msg="c"):
    for n, c in arqs.items():
        p = r / n; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(c if isinstance(c, bytes) else c.encode("utf-8"))
    g(r, "add", "-A"); g(r, "commit", "-q", "-m", msg); return g(r, "rev-parse", "HEAD")
def tenta(rot, fn):
    try: out = fn(); print(f"{rot} => OK {str(out)[:90]}")
    except Exception as e: print(f"{rot} => EXC {type(e).__name__}: {str(e)[:80]}")
r = novo(); base = commit(r, {"README": "x"}); g(r, "update-ref", "refs/remotes/origin/main", "HEAD"); g(r, "update-ref", "refs/remotes/origin/grok/knowledge", "HEAD")
hostis = {
 "H1_sha_inteiro_na_lista": {"commits_estudados": {"manu/knowledge": [123, None]}},
 "H2_commits_lista": {"commits_estudados": ["a"]},
 "H3_sha_opcao_git": {"commits_estudados": {"main": ["--output=/tmp/x", "-h"]}},
 "H4_arquivos_lidos_nao_lista": {"arquivos_lidos": 5},
 "H5_arquivos_lidos_caminho_dotdot": {"arquivos_lidos": ["../../etc/passwd", "a\nb", "--x"], "commits_estudados": {"main": [base]}},
 "H6_data_utc_lixo": {"data_utc": {"a": 1}},
 "H7_meta_string": {"meta": "x"},
 "H8_nan": '{"commits_estudados": {}, "x": NaN, "y": 1e999}',
}
for k, v in hostis.items():
    conteudo = v if isinstance(v, str) else json.dumps(v)
    tenta("grok_verifica." + k, lambda: GV.verificar(r, base, {"knowledge/grok/leitura.json": json.loads(conteudo)}))
est_hostil = {"E1_info_string": {"commits_efetivamente_estudados": {"manu": "abc"}}, "E2_branches_nao_lista": {"branches_prioritarias_monitoradas": 5},
              "E3_branch_opcao": {"branches_prioritarias_monitoradas": ["--all", "x y", "../../x"]}, "E4_sha_none": {"commits_efetivamente_estudados": {"manu": {"sha": None}}},
              "E5_pol_lista": {"politica_seguranca": ["a"]}, "E6_brt_inteiro": {"ultima_sincronizacao_utc": 5, "ultima_sincronizacao_brt": 5}}
for k, v in est_hostil.items():
    sha = commit(r, {"knowledge/grok/ESTADO_ATUAL.json": json.dumps(v), "knowledge/grok/leitura.json": "{}"}, k)
    g(r, "update-ref", "refs/remotes/origin/grok/knowledge", sha)
    tenta("recibo_leitura." + k, lambda: RL.gerar(Path(tempfile.mkdtemp()), r, "grok", "origin/grok/knowledge", sha, agora="2026-12-22T12:00:00Z"))
# nomes hostis no gatilho
nomes = {"knowledge/claude/a b.json": "{}", "docs/homologacao/relatório ç.md": "x", "docs/$(id).md": "x", "docs/--help.md": "x"}
try:
    sha = commit(r, nomes, "nomes hostis")
    print("GT.decidir nomes hostis =>", {k: v for k, v in GT.decidir(r, base, sha, "claude", "grok/knowledge").items() if k in ("processar", "relevantes", "escrita_alheia")})
except Exception as e: print("GT nomes hostis => EXC", type(e).__name__, str(e)[:80])
# SHA falso/forma invalida no --antes/--depois
for antes in ("zzzz", "--help", "0"*40, "a"*40, "", base+"\n"):
    tenta(f"GT.decidir antes={antes[:12]!r}", lambda: GT.decidir(r, antes, "HEAD", "claude", "claude/x")["tipo"])
tenta("GT.decidir depois='-x'", lambda: GT.decidir(r, base, "--help", "claude", "claude/x"))
tenta("GT.decidir branch='claude/../grok/x'", lambda: GT.decidir(r, base, "HEAD", "claude", "claude/../grok/x")["escrita_alheia"])
# kc_sync.classificar com caminhos hostis
for p in ("docs/homologacao/../../.github/workflows/ci.yml", "tests/../src/x.py", "KNOWLEDGE/x", "docs\\homologacao\\x.md"):
    print("SY.classificar", repr(p), "=>", SY.classificar(p))
