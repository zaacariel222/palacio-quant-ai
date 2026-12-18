"""Resume o JUnit da suíte no runner Linux e anota. Uso: resultado_suite.py junit.xml saida.txt"""
import collections
import platform
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from anotar import notice  # noqa: E402

junit, saida = sys.argv[1], Path(sys.argv[2]).read_text(encoding="utf-8", errors="replace")
cont, falhas, mod = collections.Counter(), [], collections.Counter()
for tc in ET.parse(junit).getroot().iter("testcase"):
    f = next((c for c in tc if c.tag in ("failure", "error", "skipped")), None)
    k = "ok" if f is None else f.tag
    cont[k] += 1
    mod[tc.get("classname", "").split(".")[-1]] += 1
    if f is not None:
        falhas.append(f"{k.upper()} {tc.get('classname')}::{tc.get('name')} :: {(f.get('message') or '')[:300]}")
ultima = [l for l in saida.splitlines() if " passed" in l or " failed" in l][-1:]
notice("LINUX suíte completa", f"{platform.platform()} | Python {platform.python_version()} | {dict(cont)} | {ultima}\n" + "\n".join(falhas[:25]),
       erro=bool(falhas))
notice("LINUX testes por módulo", ", ".join(f"{m}={n}" for m, n in sorted(mod.items())))
