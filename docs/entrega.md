# Conteúdo da entrega

O pacote deve conter o código-fonte, os arquivos necessários para compilar e testar, os exemplos, o relatório e os dados experimentais exigidos pelo Projeto 2.

## Estrutura do repositório

| Caminho | Conteúdo | Para a entrega |
| --- | --- | --- |
| `Makefile`, `src/`, `include/` | Aplicação, leitores, consultas, persistência e utilitários C99 | Incluir |
| `data_structures/src/`, `data_structures/include/` | Implementações próprias e TADs das três árvores | Incluir |
| `consultas/`, `exemplos/saidas/` | Consultas de exemplo e saídas `NOME=VALOR` | Incluir |
| `tests/` | Testes de integração, round-trip e bases sintéticas de teste | Incluir |
| `indices/.gitkeep` | Preserva o diretório de destino dos índices nos exemplos | Incluir; os arquivos `.idx` são recriados |
| `dados/asteroids.csv`, `dados/README.md` | Base versionada e instruções das bases | Incluir |
| `dados/games.csv` | Base local do Projeto 1, não versionada; atualmente cerca de 401 MB | Incluir se o limite do sistema de entrega permitir; caso contrário, entregar separadamente ou combinar com o professor como disponibilizá-la |
| `docs/relatorio.pdf` | Relatório técnico e experimental exigido | Incluir |
| `docs/relatorio.tex`, `docs/figs.py`, `docs/README.md` | Fonte e instruções para regenerar o relatório | Incluir para permitir revisão e reprodução |
| `resultados/` | Saídas de exemplo, dados brutos e resumos experimentais em CSV, além do ambiente | Incluir |
| `scripts/rodar_experimentos.py` | Roteiro para regenerar os experimentos | Incluir |
| `README.md` | Compilação, comandos e organização do projeto | Incluir |
| `docs/linha_base_fase0.md` | Registro histórico da linha de base durante o desenvolvimento | Opcional; não é exigido para entender ou executar a versão final |
| `projeto2.pdf` | Enunciado fornecido pelo curso | Não é artefato do grupo; pode ficar fora do pacote |

## Arquivos locais e gerados que não entram no ZIP

Não incluir `.git/`, executáveis `trabalho` e `trabalho_asan`, `build/`, índices `indices/*.idx`, gráficos e tabelas intermediários em `docs/build/`, nem arquivos auxiliares do LaTeX (`.aux`, `.log`, `.out`, `.toc`). O `make` recria os binários; `docs/figs.py` recria os intermediários; os índices podem ser reconstruídos pelas instruções do README.

As cópias antigas `games.csv` e `asteroid_dataset_20251019.csv` da raiz foram removidas após a confirmação de que eram idênticas às bases canônicas em `dados/`. A cópia dos asteroides é `dados/asteroids.csv`; a dos jogos é `dados/games.csv`. Mantenha apenas essas cópias canônicas.

## Criar o ZIP

Na raiz do repositório, depois de atualizar o relatório e os resultados, um pacote sem a base local grande pode ser criado assim:

```sh
zip -r entrega_projeto2.zip \
  .gitignore Makefile README.md src include data_structures \
  consultas exemplos tests indices/.gitkeep \
  dados/README.md dados/asteroids.csv \
  docs/README.md docs/entrega.md docs/figs.py docs/relatorio.tex docs/relatorio.pdf \
  resultados scripts
```

Se o limite aceitar a base de jogos, acrescente `dados/games.csv` à lista. Caso contrário, não inclua a cópia da raiz; combine uma forma de disponibilizar a base indicada em `dados/README.md`, pois ela é necessária para reproduzir os exemplos e experimentos de games.

Depois de extrair o pacote, os testes podem ser refeitos com:

```sh
make clean && make && make test && make asan-test
```
