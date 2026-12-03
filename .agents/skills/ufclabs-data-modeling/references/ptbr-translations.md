# Tabela Canônica de Traduções PT-BR — UfcLabs

Use exatamente estas traduções nos seeds e modelos `staging` / `marts` para manter consistência entre banco de dados, análises e frontend.

## 1. Categorias de Peso (`weight_class_en` → `weight_class_pt`)

| UFCStats (EN) | Padrão UfcLabs (PT-BR) | Limite (kg) |
| :--- | :--- | :--- |
| `Women's Strawweight` | `Peso-Palha Feminino` | 52,2 |
| `Women's Flyweight` | `Peso-Mosca Feminino` | 56,7 |
| `Women's Bantamweight` | `Peso-Galo Feminino` | 61,2 |
| `Women's Featherweight` | `Peso-Pena Feminino` | 65,8 |
| `Flyweight` | `Peso-Mosca` | 56,7 |
| `Bantamweight` | `Peso-Galo` | 61,2 |
| `Featherweight` | `Peso-Pena` | 65,8 |
| `Lightweight` | `Peso-Leve` | 70,3 |
| `Welterweight` | `Peso-Meio-Médio` | 77,1 |
| `Middleweight` | `Peso-Médio` | 83,9 |
| `Light Heavyweight` | `Peso-Meio-Pesado` | 93,0 |
| `Heavyweight` | `Peso-Pesado` | 120,2 |
| `Catch Weight` | `Peso-Casado` | — |
| `Open Weight` | `Peso-Aberto` | — |

> Remover sufixos como `"Bout"` e prefixos como `"UFC"` / `"Interim"` antes de mapear, registrando `is_title_bout = TRUE` quando `"Title"` estiver presente.

## 2. Base / Postura (`stance_raw` → `stance_pt`)

| UFCStats (EN) | Padrão UfcLabs (PT-BR) |
| :--- | :--- |
| `Orthodox` | `Destro` |
| `Southpaw` | `Canhoto` |
| `Switch` | `Ambidestro` |
| `Open Stance` | `Base Aberta` |
| `Sideways` | `Lateral` |

## 3. Agrupamento de Método de Vitória (`method_raw` → `method_group`)

| Padrão no `method_raw` | `method_group` (PT-BR) |
| :--- | :--- |
| `KO/TKO` | `KO/TKO` |
| `Submission` | `Finalização` |
| `Decision - Unanimous` | `Decisão Unânime` |
| `Decision - Split` | `Decisão Dividida` |
| `Decision - Majority` | `Decisão Majoritária` |
| `TKO - Doctor's Stoppage` | `KO/TKO` |
| `DQ`, `Overturned`, `Could Not Continue`, `Other` | `Outros` |

## 4. Arquétipos do Radar de Estilo (`style_archetype`)

- `Striker de Volume`
- `Nocauteador`
- `Wrestler de Controle`
- `Finalizador`
- `Equilibrado`
