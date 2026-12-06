# Bases usadas pelo programa

O caminho de cada base é informado explicitamente no argumento `--input`.

- `asteroids.csv` é a base de asteroides do Projeto 1. Seu nome original é `asteroid_dataset_20251019.csv`; a cópia usada neste projeto está versionada neste diretório.
- `games.csv` é a base de jogos do Projeto 1. Devido ao tamanho, ela deve ser colocada localmente neste diretório e não é versionada.

Os exemplos usam as colunas `asteroid_designation` e `year` na base de asteroides e `AppID` e `Name` na base de jogos. O leitor `games` reconhece e divide o cabeçalho unido `DiscountDLC count`, sem alterar a linha original exportada.
