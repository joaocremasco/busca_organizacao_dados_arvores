# Linha de base — Fase 0

Data da execução: 2026-12-05.

Comandos concluídos: `make clean`, `make`, `make test` e `make asan-test`.
Compilação C99 com `-Wall -Wextra -Wpedantic`, sem avisos. Testes roundtrip e de integração passaram; o alvo ASan/UBSan também passou (com `detect_leaks=0`, conforme o Makefile atual).

CSV pequeno usado: `tests/dados/complex.csv`; chave: `group`. Consultas salvas em `build/baseline_phase0/query.txt`. Índices, saídas e arquivos de métricas individuais ficaram em `build/baseline_phase0/` para comparação após a Fase 1; essa pasta é gerada e não será versionada.

MD5 das três saídas: `209ae27c2acf34788728438b784adc88`. `cmp` confirmou igualdade byte a byte entre ABB, AVL e rubro-negra.

Contagens da indexação:

| Árvore | Altura | Comparações de inserção | Rotações | Recolors |
| --- | ---: | ---: | ---: | ---: |
| ABB | 3 | 4 | 0 | 0 |
| AVL | 2 | 4 | 1 | 0 |
| Rubro-negra | 2 | 4 | 1 | 3 |

Contagens comuns da busca: 4 consultas, 7 comparações, 5 offsets encontrados e 3 registros únicos exportados. Os tempos estão registrados nos arquivos `*.metrics` em `build/baseline_phase0/`; eles não são usados como critério de igualdade porque variam entre execuções.

As bases de trabalho `asteroid_dataset_20251019.csv` e `games.csv` foram encontradas na raiz, conforme informado; não foram movidas nem incluídas no commit.
