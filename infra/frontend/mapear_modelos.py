"""Copia os modelos 3D do Muse (branch muse/3d-assets) para os caminhos /__l5e/assets-v1/<asset_id>/<arquivo>
que o frontend do Lovable usa, conferindo o tamanho de cada arquivo com o declarado no .asset.json.
Uso: python3 mapear_modelos.py FONTE_FRONTEND ASSETS_MUSE DESTINO   (falha se algum modelo faltar ou divergir)"""
import json
import shutil
import sys
from pathlib import Path

fonte, muse, destino = map(Path, sys.argv[1:4])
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
for f in faltas:
    print("  FALTA", f)
sys.exit(1 if faltas else 0)
