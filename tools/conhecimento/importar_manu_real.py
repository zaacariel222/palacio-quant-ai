"""Laboratório: importa, a partir de uma ref do Git (sem checkout), o relatório diário e as hipóteses publicados pela Manu.
Saídas só em knowledge/banco (estado 'externo_nao_validado'). Nada do conteúdo é executado."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kc  # noqa: E402
import kc_importador as im  # noqa: E402


def main(ref="origin/manu/knowledge", raiz="knowledge", repo="."):
    repo, raiz = Path(repo), Path(raiz)
    out = {"ref": ref, "sha": kc._git(repo, "rev-parse", ref).strip(), "relatorios": [], "hipoteses": None, "problemas": []}
    arquivos = [l for l in kc._git(repo, "ls-tree", "-r", "--name-only", ref, "knowledge/manu/relatorios/").splitlines() if l.endswith(".json")]
    for a in arquivos:
        b = kc._conteudo_em(repo, ref, a)
        try:
            bruto = json.loads(b.decode("utf-8"))
        except UnicodeDecodeError as e:
            out["problemas"].append({"arquivo": a, "problema": f"não é UTF-8 válido ({e.reason} na posição {e.start}): precisa ser corrigido pela Manu"})
            bruto = json.loads(b.decode("utf-8", errors="replace"))
            out["problemas"][-1]["importado_com_substituicao"] = True
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / Path(a).name
            p.write_text(json.dumps(im.adaptar_relatorio_manu(bruto), ensure_ascii=False), encoding="utf-8")
            try:
                out["relatorios"].append({"arquivo": a, **im.importar(raiz, p)})
            except kc.ErroRecusado as e:
                out["problemas"].append({"arquivo": a, "recusado": str(e)})
    try:
        hb = json.loads(kc._conteudo_em(repo, ref, "knowledge/manu/hipoteses/hipoteses.json").decode("utf-8", errors="replace"))
        out["hipoteses"] = im.importar_hipoteses_manu(raiz, hb)
    except kc.ErroRecusado as e:
        out["problemas"].append({"hipoteses": str(e)})
    return out


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), ensure_ascii=False, indent=2))
