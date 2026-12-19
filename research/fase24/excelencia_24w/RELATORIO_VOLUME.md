# 24-W — VOLUME V2 (experimental)

Código: `src/palacio/aprimoramento/volume_v2.py`. Reprodução (cerca de 4 minutos, sem rede):
`python research/fase24/excelencia_24w/avaliar_volume.py PASTA_DIARIOS` → `RESULTADO_VOLUME.json`.
Testes: `tests/test_fase24w_volume.py`. A produção não foi alterada.

**Leia antes dos números:** os picos, a manipulação e a falta de liquidez simulada são artificiais e desenhados por nós, com o
mesmo autor para a simulação e o detector. Os resultados mostram que a regra reconhece as formas que desenhamos; **não provam
detecção de manipulação real**, previsão ou rentabilidade. `padrao_suspeito` é uma anomalia, nunca manipulação comprovada.
O histórico já tinha sido examinado por fases anteriores.

## Hipóteses (3)
Fixadas como regras de escolha no script (`escolher`) antes de a validação ser calculada; este texto foi escrito depois.

- **H1:** volume da vela dividido pela mediana das 20 anteriores identifica pico anormal.
- **H2:** salto rápido com volume anormal, devolvido em poucas velas, separa o padrão suspeito de movimentos legítimos.
- **H3:** combinar a última vela (contra a mediana de 20) com a mediana das 5 últimas (contra as 30 anteriores) identifica liquidez baixa.

Parâmetros escolhidos no desenvolvimento (antes de 2024): pico ≥ 4×; liquidez < 0,3× (vela) ou < 0,4× (5 velas); suspeito:
volume ≥ 4×, salto ≥ 10% e ≥ 2 desvios, devolução ≥ 65%, até 2 velas depois. A primeira execução parou na trava do script porque
os valores provisórios do módulo diferiam dos escolhidos; adotamos os do desenvolvimento, sem ter visto a validação.

## Antes e depois (validação, 2024 a 12/2026; IC de Wilson 95%)

| Detecção | V1 | V2 |
|---|---|---|
| Pico seguido de colapso (24-V) como `padrao_suspeito` | 0% (0/128) | 100% (128/128; 97,1–100) |
| Pico injetado, 5× a mediana | 0% (sem esse alerta) | 100% (128/128) |
| Pico injetado, 8× o volume da própria vela | 0% (sem esse alerta) | 90,6% (116/128; 84,3–94,6) |
| Liquidez baixa natural | 100% (60/60) | 100% (60/60; 94,0–100) |
| Liquidez baixa simulada (5 velas × 0,1) | 99,0% (97/98) | 98,0% (96/98; 92,9–99,4) |

O único alerta do V1 é "volume abaixo da média". Ele acerta a liquidez baixa, mas dispara em **28,5% dos movimentos legítimos**
(45/158), chegando a 55% na lateralização. No V2, `liquidez_insuficiente` disparou em 0/158.
A liquidez natural é rotulada por "última vela < 0,3× a mediana", quase a mesma regra do V2: esses 100% saem por construção.

## Falsos positivos do V2 em movimentos legítimos (validação, n = 158)

| Sinal | Taxa | Limite superior do IC95 |
|---|---|---|
| `padrao_suspeito` | 1/158 (0,6%) | 3,5% |
| `colapso` | 1/158 | 3,5% |
| `liquidez_insuficiente` | 0/158 | 2,4% |
| `pico_anormal` | 9/158 (5,7%) | 10,5% |
| `divergencia` | 8/158 (5,1%) | 9,7% |
| `rompimento_sem_confirmacao` | 7/158 (4,4%) | 8,9% |

Por tipo, a amostra é pequena: o `padrao_suspeito` em tendência de alta foi 1/38 (limite superior 13,5%), e mesmo os zeros em 60
casos têm limite de 6,0%. **O critério de 5% passa no conjunto dos três tipos, não em cada tipo isolado.** `pico_anormal` marcou
7/38 das tendências de alta: um pico de volume é um fato, não uma suspeita.

## Critérios do protocolo

| Critério | Resultado |
|---|---|
| Pico seguido de colapso ≥ 80% | **passou** (100%) |
| Pico injetado ≥ 90% | **passou por pouco** (pior definição 90,6%; o limite inferior do IC, 84,3%, não passa) |
| Liquidez baixa ≥ 90% | **passou** para a simulação definida (98,0%) e a natural (100%); falha com reduções mais suaves (abaixo) |
| `padrao_suspeito` em legítimos, IC superior ≤ 5% | **passou** (3,5%, conjunto) |

O protocolo não define "pico injetado". Usamos duas definições (5× a mediana e 8× o volume da própria vela); com fatores menores o
resultado reprova.

## Onde a detecção cai (validação, V2)

| Variação | Detecção |
|---|---|
| Pico = fator × mediana: 3,9× / 4× | 0% / 100% (degrau do limiar) |
| Pico = fator × volume da própria vela: 2 / 3 / 4 / 5 / 8 / 15 | 26 / 43 / 63 / 74 / 91 / 100% |
| 5 velas × 0,05 / 0,1 / 0,2 / 0,3 / 0,4 / 0,5 | 100 / 98 / **89 / 77 / 48 / 31%** |
| Volume × 0,1 em 1 / 2 / 3 / 5 velas | **87 / 87** / 92 / 98% |
| Suspeito, salto de 3 a 8% / 10% / 15% / 20% ou mais | **0%** / 95 / 99 / 100% |
| Suspeito, volume do salto até 3× / 5× ou mais | **4%** / 100% |
| Suspeito, fração devolvida até 50% / 60% / 70% ou mais | **0 / 1%** / 100% |
| Suspeito, colapso 1 ou 2 velas depois / 3 ou mais | 100% / **0%** |
| Suspeito, sobe e devolve na mesma vela (salto 6 / 10 / 20%) | 1 / 90 / 100% |

## O que falhou ou ficou sem prova
- Manipulação lenta (3 velas ou mais), salto abaixo de 10%, volume abaixo de 4× ou devolução parcial passam sem alerta.
- Só se procura alta seguida de queda; o inverso (derrubar e recomprar) não é detectado.
- `divergencia`, `colapso` e `rompimento_sem_confirmacao` não têm critério nem conjunto rotulado de positivos: há apenas testes
  sintéticos e a taxa em movimentos legítimos. Não sabemos se são úteis.
- Não medimos o efeito financeiro, outros intervalos além do diário, nem a integração com os outros agentes.
- A escolha de H2 usa a forma da simulação também no desenvolvimento: a separação temporal evita ajuste às janelas de validação,
  mas não ajuste ao desenho da simulação.
- A validação tem 8 ativos correlacionados; as janelas não são independentes e os intervalos são otimistas.
