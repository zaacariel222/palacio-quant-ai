# Secret Island V5.0 — capturas e vídeo

Sirva a raiz do repositório (`python3 -m http.server 8000`) e abra cada URL.
Use o botão **Capturar vista** para baixar o PNG, ou capture a tela.
Recomendado: `&qualidade=ultra` no computador, `&qualidade=alta` no celular.
A página sinaliza `window.__palacioReady = true` quando a cena está pronta
(útil para automação com Playwright).

## Ilha — dia e noite

- Dia: `preview/secret-island.html?captura=ilha&hora=10.5`
- Pôr do sol: `preview/secret-island.html?captura=ilha&hora=18.1`
- Noite: `preview/secret-island.html?captura=ilha-noite`
- Marina e iate: `preview/secret-island.html?captura=marina&hora=16.8`
- Heliponto: `preview/secret-island.html?captura=heliponto&hora=10.5`
- Cobertura e piscina: `preview/secret-island.html?captura=cobertura&hora=17.4`

## Seis andares

- 1º Recepção e Inteligência de Mercado: `?captura=andar-1`
- 2º Análise Técnica: `?captura=andar-2`
- 3º Inteligência Quantitativa: `?captura=andar-3`
- 4º Proteção Patrimonial: `?captura=andar-4`
- 5º Conselho Executivo (MAGNUS): `?captura=andar-5`
- 6º Execução e Auditoria: `?captura=andar-6`

Para a vista explodida completa, use o controle **Andares** no painel
(esquerda) ou o **Tour dos departamentos**.

## Veículos e funcionários

- Frota circulando: `?captura=veiculos&hora=18.1` (faróis acendendo)
- Funcionários no Conselho Executivo: `?captura=funcionarios`
  (ative **Nomes** para os rótulos; **Reunião executiva** reúne os quatro)
- Chegada do visitante: reproduza a **Abertura** e capture aos ~27 s.

## Vídeo cinematográfico de 60 segundos

1. Abra `preview/secret-island.html?qualidade=ultra` em tela cheia.
2. Ligue o **Som ambiente** (controle de volume) antes de gravar.
3. Grave a abertura completa (~54 s): oceano → ilha → vegetação →
   edifício → veículo → recepção → elevador → departamentos → cobertura.
4. Continue gravando ~6 s de órbita lenta arrastando o mouse, totalizando
   60 s. Corte no editor de sua preferência.

Alternativa automatizada: Playwright com `recordVideo`, aguardando
`window.__palacioReady` e gravando 60 s a partir do carregamento.

## Benchmark

`preview/secret-island.html?benchmark=12` — circule pela ilha durante a
medição. O JSON final (FPS médio, frame p95, draw calls, triângulos,
qualidade e resolução) aparece na tela e em `window.__palacioBenchmark`.
Meta: 60 FPS no computador e 30 FPS no celular.
