"""Parada de emergência independente (Fase 24-O).

Um arquivo-sentinela no disco. O sistema pode ACIONAR (parar mais, nunca menos) e pode LER; só o fundador LIBERA, apagando o arquivo
por fora (ou apresentando a assinatura). Não há função `liberar` sem a assinatura humana. Acionada: nenhuma operação autônoma além de
modo seguro e alerta (ver niveis.autorizar)."""
from __future__ import annotations

import json
import time
from pathlib import Path

from palacio.autonomo import niveis


class Parada:
    def __init__(self, caminho: str | Path, segredo_humano: bytes | None = None, clock=time.time):
        self.caminho, self._segredo, self._clock = Path(caminho), segredo_humano, clock

    def acionada(self) -> bool:
        return self.caminho.exists()                      # qualquer leitura falha = considera acionada abaixo

    def acionar(self, motivo: str, quem: str = "sistema") -> None:
        self.caminho.parent.mkdir(parents=True, exist_ok=True)
        if not self.caminho.exists():
            self.caminho.write_text(json.dumps({"motivo": motivo[:200], "quem": quem, "em": self._clock()}), encoding="utf-8")

    def liberar(self, aprovacao: niveis.Aprovacao | None) -> bool:
        """Só com assinatura humana válida. O sistema não possui o segredo."""
        if niveis.aprovacao_valida(self._segredo, aprovacao, "desativar_parada_de_emergencia", str(self.caminho)):
            self.caminho.unlink(missing_ok=True)
            return True
        return False
