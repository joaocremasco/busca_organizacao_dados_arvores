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

O script de análise gera os arquivos auxiliares em `docs/build/`. Se matplotlib estiver instalado, gera PNG e PDF; sem ele, gera SVG pela biblioteca padrão e converte os gráficos para PDF quando `rsvg-convert` estiver disponível.
