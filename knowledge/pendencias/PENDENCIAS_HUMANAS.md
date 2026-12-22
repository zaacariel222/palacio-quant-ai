# O que ainda depende de intervenção humana

1. ~~Confirmar a volta~~ **CONFIRMADA em 2026-12-22T03:22Z** (ver `ESTADO_ATUAL.md`). Texto original: confirmar a volta Claude → Manu: a Manu precisa registrar em `knowledge/manu/` a leitura de `knowledge/claude/respostas/para-manu__4d925c09fc18102fc9ab7f2bab2b216dae8ed545.json` (caminho + sha256). Sem isso, a sincronização bidirecional **não está comprovada**.
2. **Grok**: criar `knowledge/grok/ESTADO_ATUAL.json` em branch `grok/knowledge` (modelo em `docs/central/PROTOCOLO_LEITURA_ESCRITA.md`) e dizer se consegue ler o GitHub.
3. **Exercícios da Manu**: os 40 exercícios informados **não estão** na branch (nenhum arquivo `exercicios/`). Entregar o enunciado público na branch dela e o gabarito **fora do repositório** (canal privado).
4. **Aprovação** de qualquer informação externa como conhecimento operacional (fundador).
5. Habilitar webhook/GitHub App/MCP só se desejar menor latência (não instalado).
6. Autorizar a inclusão de `claude/**` no CI (`validacao-24r.yml`) e o merge de qualquer branch em `main` (nunca feito por Claude).
7. Hipóteses H-20261221-02 e -04 têm critério ambíguo/pouco numérico (ver recibo): decidir se a Manu as reformula como nova hipótese (as originais não podem ser alteradas).
