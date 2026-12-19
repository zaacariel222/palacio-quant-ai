# Unificação do frontend (plano; nada publicado)

## Situação (19/12/2026)
| Onde | Versão | Como sabemos |
|---|---|---|
| GitHub `main` | `be4afcf` | git |
| Lovable | equivalente à `main` | inferido pelos textos do código público; o build não informa o commit |
| VPS | equivalente a `b6d9d48` (`claude/fase-20-secret-island`, 9 commits à frente) | idem; é construída de uma pasta `frontend-build` fora do git |
| `claude/integracao-parada` | `main` + os 9 commits + correções | CI Linux 50529866076 aprovado (confirmado pelo gestor) para o commit anterior a esta rodada |

## Fonte oficial: `main` do GitHub
O Lovable sincroniza com ela e a VPS passa a ser construída de um commit dela. Nenhum dos dois é editado por fora.

## Preservação dos dois lados
- Só na `main`: `be4afcf` (relatórios de pesquisa restritos a operador ou superior, com migração em `drizzle/`).
- Só na ilha: `8828dc1`, `628d109`, `8ddeb8f`, `a81cc3c`, `5ea3fea`, `f72a16d`, `193876e`, `ccbb0cb`, `b6d9d48` (Fases 15–24).
- A integração (`7078cd4`) contém os dois lados; `main` é ancestral dela, então a entrada é avanço simples, sem reescrever histórico.

## Passos (dependem do dono)
1. Revisar o pull request `claude/integracao-parada` → `main`, com o CI verde do **último** commit.
2. Antes do merge, anotar a versão publicada no Lovable (para voltar pelo histórico do Lovable).
3. Merge. O Lovable recebe o código; **a publicação no Lovable é um passo separado** (botão Publish/Update).
   Isso corrige o parecer anterior, que dizia que o merge publicaria sozinho. NÃO VERIFICADO neste projeto: conferir.
4. No Lovable, conferir a migração da `main` e o modo de infraestrutura (`VITE_PALACIO_INFRA`): o Lovable e a VPS podem usar logins/dados diferentes.
5. VPS: implantar pelo `PACOTE_IMPLANTACAO.md`, construindo a partir do mesmo commit.
6. Depois: exibir o commit no rodapé (pendência; hoje não dá para provar o que está no ar) e proibir edição direta na VPS.

## Riscos
- A publicação leva as Fases 15–24 inteiras ao Lovable, não só a correção.
- Telas autenticadas com conta real: NÃO VERIFICADAS.
