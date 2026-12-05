# Projeto 2 — Árvores de busca

Implementação em C99 de ABB, AVL e rubro-negra para indexar e buscar registros CSV por offset em bytes.

## Organização do código

Os TADs de dados (`abb`, `avl`, `rubro_negra`, `tree`, `item` e `offset_set`) ficam em `data_structures/src/` e seus headers em `data_structures/include/`. A aplicação, os leitores, consultas, persistência e utilitários ficam em `src/` e `include/`.

## Compilar e testar

```sh
make
make test
make asan-test
```

O executável produzido é `./trabalho`. Coloque as bases usadas no Projeto 1 em `dados/asteroids.csv` e `dados/games.csv`; os nomes reais de colunas estão conferidos em [dados/README.md](dados/README.md).

## Exemplos

Indexação e busca simples em asteroides:

```sh
./trabalho --mode index --reader nasa --input dados/asteroids.csv --tree avl --key year --index indices/year.idx --limit 0
./trabalho --mode search --reader nasa --input dados/asteroids.csv --index indices/year.idx --query consultas/asteroides_simples.txt --output resultados/asteroides.csv
```

Busca complexa em asteroides e busca simples/complexa em games:

```sh
./trabalho --mode index --reader nasa --input dados/asteroids.csv --tree rubro_negra --key on_sentry_list --index indices/sentry.idx --limit 0
./trabalho --mode search --reader nasa --input dados/asteroids.csv --index indices/year.idx --index indices/sentry.idx --query consultas/asteroides_complexa.txt --output resultados/asteroides_uniao.csv
./trabalho --mode index --reader games --input dados/games.csv --tree avl --key AppID --index indices/appid.idx --limit 0
./trabalho --mode index --reader games --input dados/games.csv --tree rubro_negra --key Name --index indices/name.idx --limit 0
./trabalho --mode search --reader games --input dados/games.csv --index indices/appid.idx --query consultas/games_simples.txt --output resultados/games.csv
./trabalho --mode search --reader games --input dados/games.csv --index indices/appid.idx --index indices/name.idx --query consultas/games_complexa.txt --output resultados/games_uniao.csv
```

Os arquivos de consulta usam `KEY|coluna|valor`. A busca complexa combina resultados por união e elimina duplicatas pelo offset. As saídas CSV dos exemplos estão em `resultados/`.

## Relatório e dados experimentais

O relatório em PDF está em [docs/relatorio.pdf](docs/relatorio.pdf). Os CSVs brutos das medições e o ambiente usado estão em `resultados/`. Para regenerar tabelas, gráficos e estatísticas a partir desses CSVs, execute `python3 docs/figs.py`; as instruções de compilação estão em [docs/README.md](docs/README.md).
