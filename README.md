# Projeto 2 — Árvores de busca

Implementação em C99 de ABB, AVL e rubro-negra para indexar e buscar registros CSV por offset em bytes.

## Organização do código

Os TADs de dados (`abb`, `avl`, `rubro_negra`, `tree`, `item` e `offset_set`) ficam em `data_structures/src/` e seus headers em `data_structures/include/`. A aplicação, os leitores, consultas, persistência e utilitários ficam em `src/` e `include/`.

O conteúdo recomendado para a entrega ZIP, incluindo bases, resultados experimentais e artefatos locais que devem ficar de fora, está listado em [docs/entrega.md](docs/entrega.md).

## Compilar e testar

```sh
make
make test
make asan-test
```

O executável produzido é `./trabalho`. A base de asteroides está versionada em `dados/asteroids.csv`. Coloque `dados/games.csv` localmente: ela não é versionada por causa do tamanho e corresponde à mesma base usada no Projeto 1. A origem e as colunas utilizadas estão descritas em [dados/README.md](dados/README.md).

## Exemplos

Indexação e busca simples em asteroides:

```sh
./trabalho --mode index --reader nasa --input dados/asteroids.csv --tree abb --key asteroid_designation --index indices/asteroid_designation.idx --limit 0
./trabalho --mode search --reader nasa --input dados/asteroids.csv --index indices/asteroid_designation.idx --query consultas/asteroides_simples.txt --output resultados/asteroides_simples.csv
```

Busca complexa em asteroides e busca simples/complexa em games:

```sh
./trabalho --mode index --reader nasa --input dados/asteroids.csv --tree avl --key year --index indices/year.idx --limit 0
./trabalho --mode search --reader nasa --input dados/asteroids.csv --index indices/asteroid_designation.idx --index indices/year.idx --query consultas/asteroides_complexa.txt --output resultados/asteroides_complexa.csv
./trabalho --mode index --reader games --input dados/games.csv --tree rubro_negra --key AppID --index indices/games_appid.idx --limit 0
./trabalho --mode search --reader games --input dados/games.csv --index indices/games_appid.idx --query consultas/games_simples.txt --output resultados/games_simples.csv
./trabalho --mode index --reader games --input dados/games.csv --tree avl --key Name --index indices/games_name.idx --limit 0
./trabalho --mode search --reader games --input dados/games.csv --index indices/games_appid.idx --index indices/games_name.idx --query consultas/games_complexa.txt --output resultados/games_complexa.csv
```

Os arquivos de consulta usam `KEY|coluna|valor`. Cada busca recebe um índice para todas as colunas citadas em sua consulta; os exemplos usam ABB, AVL e rubro-negra. A busca complexa combina resultados por união e elimina duplicatas pelo offset. As saídas CSV correspondentes estão em `resultados/asteroides_simples.csv`, `resultados/asteroides_complexa.csv`, `resultados/games_simples.csv` e `resultados/games_complexa.csv`. As saídas reais no formato `NOME=VALOR` de cada comando de exemplo estão em `exemplos/saidas/`.

## Relatório e dados experimentais

O relatório em PDF está em [docs/relatorio.pdf](docs/relatorio.pdf). Para repetir a coleta completa (amostras de até 100000 registros e base integral, dez repetições, consultas e cenário ordenado das três árvores), execute `python3 scripts/rodar_experimentos.py`. Para repetir somente a degeneração, use `--degenerate-only`. Os caminhos padrão das bases são `dados/asteroids.csv` e `dados/games.csv`; caminhos alternativos podem ser informados com `--asteroids` e `--games`. `--sizes` permite limitar tamanhos para uma execução parcial, e `--skip-degenerate` omite o cenário ordenado. Os CSVs brutos e resumos são gravados em `resultados/`. Para regenerar tabelas, gráficos e estatísticas, execute `python3 docs/figs.py`; as instruções de compilação estão em [docs/README.md](docs/README.md).
