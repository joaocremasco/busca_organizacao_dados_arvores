# Relatório

O PDF pronto está em `relatorio.pdf`; o fonte LaTeX está em `relatorio.tex`.

Para regenerar as tabelas e os gráficos a partir das medições em `resultados/construcao.csv` e `resultados/busca.csv`, execute na raiz:

```sh
python3 docs/figs.py
```

Depois compile o relatório:

```sh
cd docs
pdflatex -interaction=nonstopmode -halt-on-error relatorio.tex
pdflatex -interaction=nonstopmode -halt-on-error relatorio.tex
```

O script de análise grava os resumos completos por configuração em `resultados/resumo_construcao.csv`, `resultados/resumo_busca.csv`, `resultados/resumo_testes_pareados.csv` e `resultados/resumo_degeneracao_abb.csv`. As tabelas compactas do relatório e os gráficos PDF são gerados em `docs/build/`; os três gráficos usam SVG da biblioteca padrão convertido por `rsvg-convert`.

As bases padrão do roteiro de experimentos são `dados/asteroids.csv` e `dados/games.csv`; a segunda precisa ser obtida localmente, conforme explicado em [../dados/README.md](../dados/README.md).
