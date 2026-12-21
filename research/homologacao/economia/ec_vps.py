"""Dimensionamento de VPS (2/4/8 GB): ESTIMATIVA a partir de (a) tetos do compose lidos do arquivo, (b) medição local,
(c) números documentados (docs/fase-24m/CUSTOS.md). Nada foi consultado na VPS; tudo que depende dela é NÃO VERIFICADO."""
from __future__ import annotations

import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
# serviços cujo teto aparece SÓ no override da VPS; a linha de cada um é lida do arquivo
SERVICOS = ("api", "worker", "telegram", "postgres", "redis", "backup", "backup-contas", "proxy", "prometheus")


def tetos_compose(caminho=None) -> dict:
    txt = Path(caminho or RAIZ / "infra/docker-compose.vps.yml").read_text(encoding="utf-8")
    out, atual = {}, None
    for lin in txt.splitlines():
        m = re.match(r"^  ([a-z-]+):(.*)$", lin)
        if m:
            atual = m.group(1)
            resto = m.group(2)
            mm = re.search(r"mem_limit:\s*([0-9]+)([gm])", resto)
            if mm:
                out[atual] = int(mm.group(1)) * (1024 if mm.group(2) == "g" else 1)
            continue
        mm = re.match(r"^    mem_limit:\s*([0-9]+)([gm])", lin)
        if mm and atual:
            out[atual] = int(mm.group(1)) * (1024 if mm.group(2) == "g" else 1)
    return {k: out[k] for k in SERVICOS if k in out}


# PROPOSTA de tetos por faixa (MB). Premissas: PostgreSQL com shared_buffers ~25% do teto; Prometheus removido em 2 GB
# (alertas.sh/supervisão existentes cobrem o essencial; ver MONITORAMENTO.md); API e trabalhador Python ~110 MB de RSS
# medidos em fixture (mais conexões/IA reais: NÃO VERIFICADO), por isso teto 384-512 já tem folga ~3x.
PROPOSTA = {
    "8GB": {"api": 1024, "worker": 1024, "telegram": 384, "postgres": 1536, "redis": 128, "backup": 256,
            "backup-contas": 256, "proxy": 256, "prometheus": 512},
    "4GB": {"api": 512, "worker": 512, "telegram": 256, "postgres": 768, "redis": 96, "backup": 192,
            "backup-contas": 192, "proxy": 128, "prometheus": 256},
    "2GB": {"api": 384, "worker": 384, "telegram": 192, "postgres": 384, "redis": 64, "backup": 128,
            "backup-contas": 128, "proxy": 64, "prometheus": 0},
}
SO_E_DOCKER_MB = 500       # PREMISSA (não medida): kernel, dockerd, containerd, sshd, cache de página mínimo
USO_DOCUMENTADO_GB = 1.9   # docs/fase-24m/CUSTOS.md: 7,9 GB totais, ≈ 6,0 GB disponíveis com a produção rodando (leitura, 24-M)


def dimensionar() -> dict:
    atual = tetos_compose()
    out = {"tetos_do_arquivo_mb": atual, "soma_tetos_do_arquivo_mb": sum(atual.values()),
           "uso_documentado_producao_gb": USO_DOCUMENTADO_GB,
           "uso_documentado_fonte": "docs/fase-24m/CUSTOS.md (7,9 GB totais; ~6,0 GB disponíveis; leitura da Fase 24-M, NÃO reverificado)",
           "so_e_docker_premissa_mb": SO_E_DOCKER_MB, "faixas": {}}
    total = {"2GB": 2048, "4GB": 4096, "8GB": 8192}
    for f, prop in PROPOSTA.items():
        soma = sum(prop.values())
        uso_prov = USO_DOCUMENTADO_GB * 1024
        out["faixas"][f] = {
            "teto_proposto_mb": prop, "soma_tetos_mb": soma, "soma_tetos_mais_so_mb": soma + SO_E_DOCKER_MB,
            "ram_total_mb": total[f],
            "tetos_cabem_na_ram": soma + SO_E_DOCKER_MB <= total[f],
            "uso_real_documentado_cabe": uso_prov <= total[f] - 256,
            "folga_se_uso_documentado_mb": round(total[f] - uso_prov),
            "veredito": {
                "8GB": "confortável: tetos do arquivo (5.376 MB) + SO cabem; uso documentado ~1,9 GB deixa ~6 GB livres; comporta IA local de 3B (lenta em 2 vCPU)",
                "4GB": "viável com os tetos propostos (soma %d MB + SO); uso documentado 1,9 GB deixa ~2,2 GB; sem IA local; exige MEDIR na VPS antes (NÃO VERIFICADO)" % soma,
                "2GB": "no limite: o uso documentado (~1,9 GB) JÁ consome quase tudo; só com Prometheus removido, PostgreSQL ≤ 384 MB, retenção curta e swap; NÃO RECOMENDADO sem medição na VPS",
            }[f],
        }
    out["ia_local"] = {"qwen2.5:3b": "88-200 s por papel em 2 vCPU (docs/fase-24m/CUSTOS.md); RAM ~2-3 GB para 3B quantizado (ESTIMATIVA, NÃO MEDIDA): inviável em 2/4 GB com a pilha, lento em 8 GB"}
    out["disco"] = {"nota": "crescimento do banco medido só em fixture SQLite (ver medicao); disco real e retenção na VPS: NÃO VERIFICADO"}
    return out
