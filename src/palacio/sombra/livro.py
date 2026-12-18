"""Livro de ordens SIMULADO do modo sombra (long-only, spot, sem alavancagem) e estratégias de referência com os MESMOS custos.
Modelo de execução (conservador e sem informação futura): a decisão é tomada no FECHAMENTO do candle i e executa na ABERTURA do candle i+1
(latência mínima = 1 candle; `latencia_ms` é só registro, pois o preço usado já é o da abertura seguinte). Preço de compra = abertura × (1 + meio-spread + derrapagem);
venda = abertura × (1 − meio-spread − derrapagem); taxa sobre o valor negociado. Total por lado = taxa + meio-spread + derrapagem = 0,15% (premissa de 24-M, NÃO medida em conta real)."""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class CustosSombra:
    taxa_pct: float = 0.10
    spread_pct: float = 0.04            # spread inteiro; cada lado paga a metade
    derrapagem_pct: float = 0.03
    latencia_ms: int = 1500             # registrada; o modelo usa a abertura do candle seguinte (≥ 1 h), muito mais conservador

    @property
    def lado_pct(self) -> float:
        return self.taxa_pct + self.spread_pct / 2 + self.derrapagem_pct


class Livro:
    def __init__(self, nome: str, caixa: float, custos: CustosSombra):
        self.nome, self.custos = nome, custos
        self.caixa, self.posicoes, self.pendentes = float(caixa), {}, []
        self.capital_inicial = float(caixa)
        self.ordens: list[dict] = []
        self.custos_pagos = 0.0

    # ---- ordens
    def pedir(self, simbolo: str, lado: str, quantidade: float | None, motivo: str, ciclo: int) -> None:
        self.pendentes.append({"simbolo": simbolo, "lado": lado, "quantidade": quantidade, "motivo": motivo, "ciclo": ciclo})

    def executar_pendentes(self, abertura: dict[str, float], quando_ms: int) -> list[dict]:
        feitas, restantes = [], []
        compras = sum(1 for o in self.pendentes if o["lado"] == "BUY" and o["quantidade"] is None and abertura.get(o["simbolo"]) is not None)
        for o in self.pendentes:
            preco = abertura.get(o["simbolo"])
            if preco is None:
                restantes.append(o)                                     # ainda não há abertura desse ativo: continua pendente
                continue
            feitas.append(self._fill(o, preco, quando_ms, compras))
            if o["lado"] == "BUY" and o["quantidade"] is None:
                compras -= 1
        self.pendentes = restantes
        return feitas

    def _fill(self, o, abertura, quando_ms, compras=1):
        c, s = self.custos, o["simbolo"]
        meio = c.spread_pct / 2 / 100
        slip = c.derrapagem_pct / 100
        base = {"ordem": o, "executada_em_ms": quando_ms, "abertura_ref": abertura}
        if o["lado"] == "BUY":
            preco = abertura * (1 + meio + slip)
            valor = o["quantidade"] * preco if o["quantidade"] else self.caixa / (1 + c.taxa_pct / 100) / max(1, compras)   # sem quantidade: caixa dividido entre as compras pendentes
            valor = min(valor, self.caixa / (1 + c.taxa_pct / 100))             # sem alavancagem: nunca além do caixa
            if valor <= 1e-9:
                return {**base, "status": "recusada", "motivo": "sem caixa"}
            qtd, taxa = valor / preco, valor * c.taxa_pct / 100
            self.caixa -= valor + taxa
            self.posicoes[s] = self.posicoes.get(s, 0.0) + qtd
        else:
            tem = self.posicoes.get(s, 0.0)
            qtd = min(o["quantidade"], tem) if o["quantidade"] else tem
            if qtd <= 1e-12:
                return {**base, "status": "recusada", "motivo": "sem posição"}
            preco = abertura * (1 - meio - slip)
            valor, taxa = qtd * preco, qtd * preco * c.taxa_pct / 100
            self.caixa += valor - taxa
            self.posicoes[s] = tem - qtd
            if self.posicoes[s] <= 1e-12:
                self.posicoes.pop(s)
        custo_total = taxa + qtd * abs(preco - abertura)
        self.custos_pagos += custo_total
        r = {**base, "status": "executada", "preco": preco, "quantidade": qtd, "taxa": taxa, "custo_total": custo_total}
        self.ordens.append(r)
        return r

    def patrimonio(self, fechamento: dict[str, float]) -> float:
        return self.caixa + sum(q * fechamento.get(s, 0.0) for s, q in self.posicoes.items())

    # ---- persistência
    def exportar(self) -> dict:
        return {"nome": self.nome, "caixa": self.caixa, "posicoes": self.posicoes, "pendentes": self.pendentes, "capital_inicial": self.capital_inicial,
                "custos_pagos": self.custos_pagos, "n_ordens": len(self.ordens), "custos": asdict(self.custos)}

    @classmethod
    def importar(cls, d: dict) -> "Livro":
        lv = cls(d["nome"], d["capital_inicial"], CustosSombra(**d["custos"]))
        lv.caixa, lv.posicoes, lv.pendentes, lv.custos_pagos = d["caixa"], d["posicoes"], d["pendentes"], d["custos_pagos"]
        return lv


# ---------------------------------------------------------------- referências (mesmos custos, mesma regra de execução)
class Referencia:
    """caixa | comprar_manter (divide igualmente entre os ativos no 1º ciclo) | sma100 (comprado se fechamento > SMA100, senão caixa; por ativo)."""
    def __init__(self, tipo: str, capital: float, custos: CustosSombra, simbolos: tuple[str, ...]):
        self.tipo, self.simbolos = tipo, simbolos
        self.livro = Livro(tipo, capital, custos)
        self.comprou = False

    def decidir(self, simbolo: str, fechos: list[float], ciclo: int) -> None:
        lv = self.livro
        if self.tipo == "comprar_manter" and not self.comprou:
            self.comprou = True
            for s in self.simbolos:
                lv.pedir(s, "BUY", None, "entrada única", ciclo)
        elif self.tipo == "sma100" and len(fechos) >= 100:
            sma = sum(fechos[-100:]) / 100
            tem = lv.posicoes.get(simbolo, 0.0) > 0 or any(p["simbolo"] == simbolo and p["lado"] == "BUY" for p in lv.pendentes)
            if fechos[-1] > sma and not tem:
                lv.pedir(simbolo, "BUY", None, "fechamento acima da SMA100", ciclo)
            elif fechos[-1] <= sma and tem:
                lv.pedir(simbolo, "SELL", None, "fechamento abaixo da SMA100", ciclo)
