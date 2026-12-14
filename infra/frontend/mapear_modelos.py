"""Copia os modelos 3D do Muse (branch muse/3d-assets) para os caminhos /__l5e/assets-v1/<asset_id>/<arquivo>
que o frontend do Lovable usa, conferindo o tamanho de cada arquivo com o declarado no .asset.json.
Uso: python3 mapear_modelos.py FONTE_FRONTEND ASSETS_MUSE DESTINO [EXTRAS]   (falha se algum modelo faltar ou divergir)
EXTRAS (opcional): pasta no servidor, fora do repositório, com os demais arquivos do Lovable que não estão em
nenhuma branch (ex.: o logo). Cada um é conferido pelo tamanho do seu .asset.json; os ausentes só geram aviso."""
import json
import shutil
import sys
from pathlib import Path

fonte, muse, destino = map(Path, sys.argv[1:4])
extras = Path(sys.argv[4]) if len(sys.argv) > 4 else None
por_nome = {}
for f in muse.rglob("*"):
    if f.is_file():
        por_nome.setdefault(f.name, []).append(f)
faltas, total = [], 0
for j in sorted((fonte / "src/assets/muse").glob("*.asset.json")):
    a = json.loads(j.read_text("utf-8"))
    nome, tam = a["original_filename"], a["size"]
    cand = [f for f in por_nome.get(nome, []) if f.stat().st_size == tam]
    if not cand:
        faltas.append(f"{nome} ({tam} bytes)")
        continue
    alvo = destino / a["asset_id"] / nome
    alvo.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(cand[0], alvo)
    total += 1
print(f"modelos mapeados: {total}; faltando: {len(faltas)}")
outros, avisos = 0, []
for j in sorted((fonte / "src/assets").rglob("*.asset.json")):
    if "muse" in j.relative_to(fonte / "src/assets").parts:
        continue
    a = json.loads(j.read_text("utf-8"))
    nome, tam = a["original_filename"], a["size"]
    arq = extras / nome if extras else None
    if not arq or not arq.is_file() or arq.stat().st_size != tam:
        avisos.append(f"{nome} ({tam} bytes)")
        continue
    alvo = destino / a["asset_id"] / nome
    alvo.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(arq, alvo)
    outros += 1
print(f"outros arquivos mapeados: {outros}; sem cópia local: {len(avisos)}")
for f in avisos:
    print("  AVISO sem cópia local (ficará 404):", f)
for f in faltas:
    print("  FALTA", f)
sys.exit(1 if faltas else 0)
