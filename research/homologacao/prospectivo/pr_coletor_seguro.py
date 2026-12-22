"""M6: ponto de entrada SEGURO do coletor prospectivo. Envolve `pr_coletor` (congelado, inalterado nos parâmetros e na estatística) com:
trava contra execuções simultâneas, bloqueio na VPS/produção, bloqueio de execução agendada/não interativa, verificação de integridade,
âncora independente, anti-duplicação e recuperação após interrupção. Uso (somente máquina de desenvolvimento autorizada):
    PALACIO_COLETOR_AUTORIZADO=1 python pr_coletor_seguro.py --arquivo <fora do repo>.jsonl [--ancora-dir <outra pasta>]"""
import argparse
import json
import sys
from pathlib import Path

import pr_coletor as CO
import pr_integridade as IN
import pr_spec
import pr_trava as TR


def coletar_seguro(arquivo, pasta=None, fetch=CO._fetch_real, agora_ms=None, dormir=None, env=None, hostname=None) -> dict:
    """Execução única, sob trava. Qualquer divergência (cadeia, âncora, duplicata) interrompe ANTES de gravar."""
    arquivo = Path(arquivo)
    pasta = Path(pasta) if pasta else IN.pasta_ancora_padrao(arquivo)
    if fetch is CO._fetch_real:                                 # caminho com rede real: ambiente precisa estar autorizado
        TR.verificar_ambiente(env, hostname)
    pr_spec.verificar_congelamento()
    with TR.trava_exclusiva(pasta) as info:
        rec = IN.recuperar(arquivo, pasta)
        rel = IN.verificar_integridade(arquivo, pasta)
        if not rel["ok"]:
            msg = "integridade falhou: " + "; ".join(rel["problemas"])
            raise (IN.ErroAncora if any(x.startswith(("truncamento", "regravação", "âncora")) for x in rel["problemas"]) else CO.ErroCadeia)(msg)
        IN.registrar_intencao(arquivo, pasta)
        kw = {"fetch": fetch, "agora_ms": agora_ms}
        if dormir is not None:
            kw["dormir"] = dormir
        r = CO.coletar(arquivo, **kw)
        recs = CO._ler(arquivo)
        CO._estado(recs)                                        # valida de novo o que acabou de ser gravado
        IN.conferir_ancora(recs, IN.ler_ancoras(pasta))
        anc = IN.gravar_ancora(recs, pasta)
        IN.concluir_intencao(pasta)                             # só aqui o lote fica confirmado
        r.update({"registros": len(recs), "ancora_n": anc["n"], "recuperacao": rec, "dono_anterior_morto": info["dono_morto"] is not None})
    return r


def main(argv=None, entrada=input, env=None, hostname=None, stdin_tty=None, stdout_tty=None, desafio=None, fetch=CO._fetch_real, agora_ms=None, dormir=None) -> int:
    ap = argparse.ArgumentParser(description="Coletor SEGURO e manual de candles diários fechados (somente leitura). Nunca agendar; nunca na VPS.")
    ap.add_argument("--arquivo", required=True)
    ap.add_argument("--ancora-dir", default=None, help="pasta da âncora independente (padrão: pasta irmã <arquivo>.ancora)")
    ap.add_argument("--exportar-ancora", default=None, help="grava só n e hashes (sem dados) para registro externo e sai")
    a = ap.parse_args(argv)
    try:
        TR.verificar_ambiente(env, hostname)
        TR.verificar_nao_agendado(env, stdin_tty, stdout_tty)
    except TR.ErroAmbiente as e:
        print(str(e), file=sys.stderr)
        return 3
    raiz = Path(__file__).resolve().parents[3]
    destino = Path(a.arquivo).resolve()
    if raiz in destino.parents:
        print("recusado: o arquivo de dados reais não pode ficar dentro do repositório", file=sys.stderr)
        return 4
    pasta = Path(a.ancora_dir).resolve() if a.ancora_dir else IN.pasta_ancora_padrao(destino)
    if pasta == destino.parent or destino in pasta.parents:
        print("recusado: a âncora precisa ficar em OUTRA pasta que o arquivo de dados", file=sys.stderr)
        return 4
    if not TR.confirmar(entrada, desafio):
        print("cancelado: confirmação ausente ou incorreta", file=sys.stderr)
        return 2
    try:
        if a.exportar_ancora:
            Path(a.exportar_ancora).write_text(json.dumps(IN.exportar_ancora(destino, pasta), sort_keys=True, indent=1) + "\n", encoding="utf-8")
            return 0
        print(json.dumps(coletar_seguro(destino, pasta, fetch, agora_ms, dormir, env, hostname), sort_keys=True))
    except (CO.ErroColeta, TR.ErroTrava, TR.ErroAmbiente) as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
