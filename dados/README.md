# Bases usadas pelo programa

O programa espera `asteroids.csv` e `games.csv` neste diretório. Use os mesmos arquivos do Projeto 1: `asteroid_dataset_20251019.csv` e `games.csv`.

Se os repositórios do Projeto 1 e do Projeto 2 estiverem lado a lado, estes links apontam para as bases locais:

```sh
ln -s ../../Busca_Organizacao_Dados/asteroid_dataset_20251019.csv asteroids.csv
ln -s ../../Busca_Organizacao_Dados/games.csv games.csv
```

Colunas usadas nos exemplos, conferidas nos cabeçalhos reais: `asteroid_designation`, `year`, `on_sentry_list`, `AppID` e `Name`. O leitor `games` reconhece e divide o cabeçalho unido `DiscountDLC count`, sem alterar a linha original exportada.
