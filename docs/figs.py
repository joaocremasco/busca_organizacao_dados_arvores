#!/usr/bin/env python3
"""Resume os experimentos e gera tabelas concisas e gráficos do relatório."""
import argparse
import csv
import html
import math
import shutil
import statistics
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TREES = ("abb", "avl", "rubro_negra")
BUILD_METRICS = ("INPUT_RECORDS", "INDEXED_RECORDS", "DISTINCT_KEYS", "BUILD_MS",
                 "SAVE_INDEX_MS", "INSERT_COMPARISONS", "ROTATIONS", "RECOLORS", "TREE_HEIGHT")
SEARCH_METRICS = ("QUERY_KEYS", "SEARCH_COMPARISONS", "MATCHED_OFFSETS", "OUTPUT_RECORDS",
                  "SEARCH_MS", "LOAD_INDEX_MS", "DEDUP_MS", "FETCH_MS", "WRITE_MS",
                  "OTHER_MS", "TOTAL_MS")
CARDINALITY_KEYS = {
    "asteroids": ("on_sentry_list", "asteroid_designation"),
    "games": ("Genres", "AppID"),
}
COMPLEX_KEYS = {"asteroids": "year+on_sentry_list",
                "games": "Genres+Release date"}


def latex_escape(value):
    replacements = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%",
                    "$": r"\$", "#": r"\#", "_": r"\_",
                    "{": r"\{", "}": r"\}"}
    return "".join(replacements.get(character, character) for character in str(value))


def load_csv(path):
    with path.open(newline="", encoding="utf-8") as source:
        return list(csv.DictReader(source))


def number(row, field):
    try:
        return float(row[field])
    except (KeyError, TypeError, ValueError):
        return None


def grouped_summary(rows, keys, metrics):
    groups = defaultdict(list)
    for row in rows:
        group = tuple(row[key] for key in keys)
        for metric in metrics:
            value = number(row, metric)
            if value is not None:
                groups[group + (metric,)].append(value)
    result = []
    for group_metric, values in sorted(groups.items()):
        average = statistics.mean(values)
        deviation = statistics.stdev(values) if len(values) > 1 else 0.0
        row = dict(zip(keys, group_metric[:-1]))
        row.update(metric=group_metric[-1], mean=average, stddev=deviation,
                   runs=len(values), reference="abb")
        result.append(row)
    return result


def beta_continued_fraction(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, 201):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-14:
            return h
    raise ArithmeticError("A CDF t não convergiu")


def regularized_beta(x, a, b):
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                     + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return front * beta_continued_fraction(a, b, x) / a
    return 1.0 - front * beta_continued_fraction(b, a, 1.0 - x) / b


def student_t_two_sided_p(t_value, degrees_freedom):
    if math.isinf(t_value):
        return 0.0
    x = degrees_freedom / (degrees_freedom + t_value * t_value)
    return regularized_beta(x, degrees_freedom / 2.0, 0.5)


def paired_t_tests(search_rows, build_rows, degeneration_rows):
    result = []

    def add_configuration(metric, dataset, size, order, search_type, key, query_count,
                          values_by_tree):
        for first, second in (("abb", "avl"), ("avl", "rubro_negra")):
            common = sorted(set(values_by_tree.get(first, {})) &
                            set(values_by_tree.get(second, {})))
            differences = [values_by_tree[first][r] - values_by_tree[second][r]
                           for r in common]
            if len(differences) < 2:
                continue
            first_mean = statistics.mean(values_by_tree[first][r] for r in common)
            second_mean = statistics.mean(values_by_tree[second][r] for r in common)
            mean_diff = statistics.mean(differences)
            sd_diff = statistics.stdev(differences)
            df = len(differences) - 1
            t_value = (0.0 if sd_diff == 0 and mean_diff == 0 else
                       math.copysign(math.inf, mean_diff) if sd_diff == 0 else
                       mean_diff / (sd_diff / math.sqrt(len(differences))))
            p_value = student_t_two_sided_p(abs(t_value), df)
            result.append({"metric": metric, "dataset": dataset, "size": str(size),
                           "input_order": order, "search_type": search_type,
                           "key": key, "query_count": query_count,
                           "pair": f"{first}-{second}", "repetitions": len(differences),
                           "degrees_freedom": df, "first_mean_ms": first_mean,
                           "second_mean_ms": second_mean, "mean_difference_ms": mean_diff,
                           "difference_pct": ((first_mean-second_mean)/second_mean*100
                                              if second_mean else "NA"),
                           "sd_difference_ms": sd_diff, "t": t_value,
                           "p_value": p_value, "reject_h0": p_value < 0.05})

    search_configs = (
        ("asteroids", "simple", "asteroid_designation", 1000),
        ("games", "simple", "AppID", 1000),
        ("asteroids", "complex", COMPLEX_KEYS["asteroids"], 1000),
    )
    for dataset, search_type, key, query_count in search_configs:
        rows = [r for r in search_rows if r["dataset"] == dataset and
                r["search_type"] == search_type and r["key"] == key and
                int(r["query_count"]) == query_count]
        if not rows:
            continue
        size = max(int(r["size"]) for r in rows)
        values = defaultdict(dict)
        for row in rows:
            if int(row["size"]) == size:
                values[row["tree"]][int(row["repetition"])] = float(row["SEARCH_MS"])
        add_configuration("SEARCH_MS", dataset, size, "aleatória", search_type, key,
                          query_count, values)

    random_rows = [r for r in build_rows if r["dataset"] == "asteroids" and
                   r["key"] == "asteroid_designation"]
    if random_rows:
        size = max(int(r["size"]) for r in random_rows)
        values = defaultdict(dict)
        for row in random_rows:
            if int(row["size"]) == size:
                values[row["tree"]][int(row["repetition"])] = float(row["BUILD_MS"])
        add_configuration("BUILD_MS", "asteroids", size, "aleatória", "construção",
                          "asteroid_designation", "—", values)

    ordered_rows = [r for r in degeneration_rows if r.get("size") == "10000" and
                    r.get("status") == "OK"]
    values = defaultdict(dict)
    for row in ordered_rows:
        values[row["tree"]][int(row["repetition"])] = float(row["BUILD_MS"])
    add_configuration("BUILD_MS", "asteroids", 10000, "crescente", "construção",
                      "asteroid_designation", "—", values)
    return result


def write_csv(path, rows, empty_fields=()):
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0]) if rows else list(empty_fields)
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def summary_index(rows):
    return {(tuple(row.get(k, "") for k in row if k not in
                    ("metric", "mean", "stddev", "runs", "reference")), row["metric"]): row
            for row in rows}


def find_metric(rows, **criteria):
    matches = [row for row in rows if all(str(row.get(k)) == str(v)
                                          for k, v in criteria.items())]
    if len(matches) != 1:
        raise ValueError(f"Configuração ausente ou ambígua: {criteria}")
    return matches[0]


def fmt_mean(value, digits=2):
    rounded = f"{value:.{digits}f}"
    return rounded.replace(".", ",")


def fmt_p(value):
    if value < 0.0001:
        mantissa, exponent = f"{value:.3g}".split("e")
        return "$" + mantissa.replace(".", "{,}") + r"\times10^{" + str(int(exponent)) + "}$"
    return fmt_mean(value, 4)


def fmt_pair(row, digits=2):
    if float(row["stddev"]) == 0.0:
        return fmt_mean(row["mean"], digits)
    return f"{fmt_mean(row['mean'], digits)} $\\pm$ {fmt_mean(row['stddev'], digits)}"


def fmt_cost_inline(row):
    def component(value):
        value = float(value)
        digits = 0 if abs(value) >= 1000 else 1 if abs(value) >= 10 else 3
        return fmt_mean(value, digits)
    if float(row["stddev"]) == 0.0:
        return component(row["mean"])
    return component(row["mean"]) + r"$\pm$" + component(row["stddev"])


def fmt_count(value):
    numeric = float(value)
    if not numeric.is_integer():
        raise ValueError(f"Contagem não inteira: {value}")
    return str(int(numeric))


def render_table(path, caption, label, headers, rows, alignments, size=r"\scriptsize",
                 scale=False, tabcolsep=None, row_rules=False):
    lines = [r"\begin{table}[H]", r"\centering", size,
             rf"\caption{{{caption}}}", rf"\label{{{label}}}",
             r"\resizebox{\textwidth}{!}{%" if scale else "",
             rf"\begin{{tabular}}{{{alignments}}}", r"\toprule",
             " & ".join(headers) + " \\\\", r"\midrule"]
    if tabcolsep is not None:
        lines.insert(5, rf"\setlength{{\tabcolsep}}{{{tabcolsep}pt}}")
    for index, row in enumerate(rows):
        lines.append(" & ".join(row) + r" \\")
        if row_rules and index < len(rows) - 1:
            lines.append(r"\midrule")
    lines.extend((r"\bottomrule", r"\end{tabular}"))
    if scale:
        lines.append("}")
    lines.extend((r"\end{table}", r"\setlength{\tabcolsep}{6pt}", r"\normalsize"))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_tables(build, out):
    for dataset, (low_key, high_key) in CARDINALITY_KEYS.items():
        rows = []
        sizes = sorted({int(r["size"]) for r in build if r["dataset"] == dataset})
        table_keys = [(low_key, sizes), (high_key, sizes)]
        if dataset == "asteroids":
            table_keys.append(("year", [max(sizes)]))
        for key, key_sizes in table_keys:
            for size in key_sizes:
                for tree in TREES:
                    base = {"dataset": dataset, "size": str(size), "key": key, "tree": tree}
                    fields = {metric: find_metric(build, **base, metric=metric)
                              for metric in BUILD_METRICS}
                    n = fields["INDEXED_RECORDS"]["mean"]
                    d = fields["DISTINCT_KEYS"]["mean"]
                    rows.append([latex_escape(key), f"{int(n):,}".replace(",", r"\,"),
                                 latex_escape(tree), fmt_pair(fields["BUILD_MS"]),
                                 fmt_pair(fields["SAVE_INDEX_MS"]),
                                 fmt_count(d), fmt_count(fields["INSERT_COMPARISONS"]["mean"]),
                                 fmt_count(fields["ROTATIONS"]["mean"]),
                                 fmt_count(fields["RECOLORS"]["mean"]),
                                 fmt_count(fields["TREE_HEIGHT"]["mean"])])
        caption = (f"Construção — base {dataset}; chaves de baixa cardinalidade "
                   f"{latex_escape(low_key)} e alta cardinalidade {latex_escape(high_key)}; "
                   + ("e year na base integral; " if dataset == "asteroids" else "") + "N por linha; "
                   "BUILD\\_MS e SAVE\\_INDEX\\_MS em ms (média $\\pm$ desvio padrão); contagens médias.")
        render_table(out / f"tabela_construcao_{dataset}.tex", caption,
                     f"tab:build-{dataset}",
                     ["Chave", "$N$", "Árvore", "BUILD\\_MS", "Gravação do índice", "Distintas",
                      "Comparações", "Rotações", "Recolors", "Altura"], rows,
                     "ll l r r r r r r r", scale=True)


def search_tables(build, search, out):
    simple_tables = []
    for dataset, keys in CARDINALITY_KEYS.items():
        table_keys = (*keys, "year") if dataset == "asteroids" else keys
        rows = []
        for key in table_keys:
            for count in (1, 10, 100, 1000):
                for tree in TREES:
                    criteria = {"dataset": dataset, "size": "10000", "search_type": "simple",
                                "key": key, "query_count": str(count), "tree": tree}
                    ms = find_metric(search, **criteria, metric="SEARCH_MS")
                    comparisons = find_metric(search, **criteria, metric="SEARCH_COMPARISONS")
                    matched = find_metric(search, **criteria, metric="MATCHED_OFFSETS")
                    exported = find_metric(search, **criteria, metric="OUTPUT_RECORDS")
                    rows.append([latex_escape(key), str(count), latex_escape(tree), fmt_pair(ms, 4),
                                 fmt_count(comparisons["mean"]), fmt_count(matched["mean"]),
                                 fmt_count(exported["mean"])])
        render_table(out / f"tabela_busca_simples_{dataset}.tex",
                     f"Busca simples — base {dataset}, N=10000; chaves {latex_escape(keys[0])} (baixa) e "
                     f"{latex_escape(keys[1])} (alta cardinalidade)" +
                     (" e year; " if dataset == "asteroids" else "; ") +
                     "SEARCH\\_MS em ms (média $\\pm$ desvio padrão); "
                     "comparações médias.", f"tab:search-simple-{dataset}",
                     ["Chave", "$Q$", "Árvore", "SEARCH\\_MS", "Comparações", "Offsets", "Únicos"], rows,
                     "ll l r r r r r", scale=True)
        simple_tables.extend(rows)

    rows = []
    for dataset, key in COMPLEX_KEYS.items():
        for count in (10, 100, 1000):
            for tree in TREES:
                criteria = {"dataset": dataset, "size": "10000", "search_type": "complex",
                            "key": key, "query_count": str(count), "tree": tree}
                ms = find_metric(search, **criteria, metric="SEARCH_MS")
                comparisons = find_metric(search, **criteria, metric="SEARCH_COMPARISONS")
                matched = find_metric(search, **criteria, metric="MATCHED_OFFSETS")
                exported = find_metric(search, **criteria, metric="OUTPUT_RECORDS")
                rows.append([dataset, latex_escape(key), str(count), latex_escape(tree),
                             fmt_pair(ms, 4), fmt_count(comparisons["mean"]),
                             fmt_count(matched["mean"]), fmt_count(exported["mean"])])
    render_table(out / "tabela_busca_complexa.tex",
                 "Busca complexa — asteroids (year+on\\_sentry\\_list) e games (Genres+Release date), N=10000; "
                 "SEARCH\\_MS em ms (média $\\pm$ desvio padrão); comparações médias.",
                 "tab:search-complex", ["Base", "Chaves", "$Q$", "Árvore", "SEARCH\\_MS",
                                          "Comparações", "Offsets", "Únicos"], rows, "ll l l r r r r", scale=True)

    rows = []
    workloads = []
    for dataset, keys in CARDINALITY_KEYS.items():
        workloads.extend((dataset, "simple", key, 1000) for key in keys)
        workloads.append((dataset, "complex", COMPLEX_KEYS[dataset], 1000))
    for dataset, search_type, key, count in workloads:
        max_size = max(int(row["size"]) for row in search
                       if row["dataset"] == dataset and row["search_type"] == search_type and
                       row["key"] == key and row["query_count"] == str(count))
        tree_metrics = []
        for tree in TREES:
            criteria = {"dataset": dataset, "size": str(max_size), "search_type": search_type,
                        "key": key, "query_count": str(count), "tree": tree}
            tree_metrics.append([find_metric(search, **criteria, metric=name)
                                 for name in ("SEARCH_MS", "LOAD_INDEX_MS", "DEDUP_MS",
                                              "FETCH_MS", "WRITE_MS", "OTHER_MS", "TOTAL_MS",
                                              "MATCHED_OFFSETS", "OUTPUT_RECORDS")])
        key_label = latex_escape(key).replace(r"\_", r"\_\allowbreak{}")
        config_text = f"{dataset}; $N={max_size}$; {search_type}\\\\{key_label}"
        if (dataset, search_type, key) == ("asteroids", "simple", "on_sentry_list"):
            config_text += "\\\\M=" + fmt_count(tree_metrics[0][7]["mean"]) + "; U=" + \
                           fmt_count(tree_metrics[0][8]["mean"])
        config = r"\parbox[t]{2.5cm}{\raggedright " + config_text + "}"
        for tree_index, tree in enumerate(TREES):
            tree_label = {"abb": "ABB", "avl": "AVL", "rubro_negra": "RN"}[tree]
            rows.append([config if tree_index == 0 else "", tree_label] +
                        [fmt_cost_inline(tree_metrics[tree_index][metric_index])
                         for metric_index in range(7)])
    render_table(out / "tabela_custo_arquivo.tex",
                 "Busca, arquivo e registros — bases asteroids e games; N integral por linha; Q=1000; "
                 "cada configuração lista ABB, AVL e RN (rubro-negra); SEARCH\\_MS, LOAD\\_INDEX\\_MS, "
                 "DEDUP\\_MS, FETCH\\_MS, WRITE\\_MS, OTHER\\_MS e TOTAL\\_MS em ms "
                 "(média $\\pm$ desvio padrão); M/U = offsets encontrados/registros únicos.", "tab:file-cost",
                 ["Base, N, modalidade e chave", "Árvore", "SEARCH", "LOAD", "DEDUP", "FETCH", "WRITE", "OTHER", "TOTAL"],
                 rows, "p{2.5cm} l r r r r r r r", size=r"\small", scale=True, tabcolsep=3.0)


def tree_comparison_table(build, search, out):
    """Gera quadro por situação, com resultados comparáveis e unidades explícitas."""
    def b(size, key, tree, metric):
        return find_metric(build, dataset="asteroids", size=str(size), key=key,
                           tree=tree, metric=metric)

    def s(kind, key, q, tree, metric):
        return find_metric(search, dataset="asteroids", size="10000", search_type=kind,
                           key=key, query_count=str(q), tree=tree, metric=metric)

    def cell(*items):
        return r"\parbox[t]{2.7cm}{\raggedright " + r"\\".join(items) + "}"

    def box(text, width):
        return rf"\parbox[t]{{{width}}}{{\raggedright {text}}}"

    def timing_text(measures):
        display = {"abb": "ABB", "avl": "AVL", "rubro_negra": "rubro-negra"}
        order = sorted(measures, key=lambda t: measures[t]["mean"])
        a, z = order[:2]
        x, y = measures[a], measures[z]
        all_tied = all(abs(measures[left]["mean"] - measures[right]["mean"]) <=
                       max(measures[left]["stddev"], measures[right]["stddev"])
                       for i, left in enumerate(measures) for right in list(measures)[i+1:])
        if all_tied:
            return ("empate dentro da variabilidade: " + display[a] + " " + fmt_pair(x) +
                    " ms; " + display[z] + " " + fmt_pair(y) + " ms")
        pct = 100 * (y["mean"] - x["mean"]) / y["mean"]
        return (display[a] + " vence por tempo frente a " + display[z] + " (referência), diferença " +
                fmt_mean(pct, 1) + r"\%: " + fmt_pair(x) + " contra " + fmt_pair(y) + " ms")

    rows = []
    low, high, ordered = [], [], []
    low_times, high_times = {}, {}
    deg = {r["tree"]: r for r in load_csv(ROOT/"resultados/resumo_degeneracao_abb.csv")
           if r["size"] == "10000"}
    for tree in TREES:
        lm = b(10000, "on_sentry_list", tree, "BUILD_MS")
        low_times[tree] = lm
        low.append(cell("h=" + fmt_count(b(10000, "on_sentry_list", tree, "TREE_HEIGHT")["mean"]),
                        "I=" + fmt_count(b(10000, "on_sentry_list", tree, "INSERT_COMPARISONS")["mean"]),
                        "B=" + fmt_pair(lm)))
        hm = b(10000, "asteroid_designation", tree, "BUILD_MS")
        high_times[tree] = hm
        high.append(cell("h=" + fmt_count(b(10000, "asteroid_designation", tree, "TREE_HEIGHT")["mean"]),
                         "I=" + fmt_count(b(10000, "asteroid_designation", tree, "INSERT_COMPARISONS")["mean"]),
                         "R=" + fmt_count(b(10000, "asteroid_designation", tree, "ROTATIONS")["mean"]),
                         "Rc=" + fmt_count(b(10000, "asteroid_designation", tree, "RECOLORS")["mean"])))
        dr = deg[tree]
        ordered.append(cell("h=" + fmt_count(float(dr["mean_TREE_HEIGHT"])),
                            "I=" + fmt_count(float(dr["mean_INSERT_COMPARISONS"])),
                            "B=" + fmt_pair({"mean": float(dr["mean_BUILD_MS"]),
                                             "stddev": float(dr["stddev_BUILD_MS"])})))

    build_cells, simple_cells, complex_cells = [], [], []
    simple_times, complex_times = {}, {}
    for tree in TREES:
        bm = b(10000, "asteroid_designation", tree, "BUILD_MS")
        sm = s("simple", "asteroid_designation", 1000, tree, "SEARCH_MS")
        cm = s("complex", "year+on_sentry_list", 1000, tree, "SEARCH_MS")
        simple_times[tree], complex_times[tree] = sm, cm
        build_cells.append(cell("B=" + fmt_pair(bm),
                                "S=" + fmt_pair(sm),
                                "Cs=" + fmt_count(s("simple", "asteroid_designation", 1000, tree, "SEARCH_COMPARISONS")["mean"]),
                                "R=" + fmt_count(b(10000, "asteroid_designation", tree, "ROTATIONS")["mean"]),
                                "Rc=" + fmt_count(b(10000, "asteroid_designation", tree, "RECOLORS")["mean"])))
        simple_cells.append(cell("S=" + fmt_pair(sm),
                                 "Cs=" + fmt_count(s("simple", "asteroid_designation", 1000, tree, "SEARCH_COMPARISONS")["mean"])))
        complex_cells.append(cell("S=" + fmt_pair(cm),
                                  "Cs=" + fmt_count(s("complex", "year+on_sentry_list", 1000, tree, "SEARCH_COMPARISONS")["mean"]),
                                  "M=" + fmt_count(s("complex", "year+on_sentry_list", 1000, tree, "MATCHED_OFFSETS")["mean"]),
                                  "U=" + fmt_count(s("complex", "year+on_sentry_list", 1000, tree, "OUTPUT_RECORDS")["mean"])))

    rows.append([box(r"Baixa cardinalidade aleatória; on\_sentry\_\allowbreak{}list", "2.5cm")] + low +
                [box(r"Contagens iguais; BUILD\_MS empata dentro da variabilidade.", "4.3cm")])
    rows.append([box(r"Alta cardinalidade aleatória; asteroid\_\allowbreak{}designation", "2.5cm")] + high +
                [box("AVL tem menor altura e menos comparações; AVL e RN fazem rotações, e RN também recolors.", "4.3cm")])
    rows.append([box(r"Entrada crescente; asteroid\_\allowbreak{}designation", "2.5cm")] + ordered +
                [box(r"ABB degenera; AVL/RN mantêm altura menor; BUILD\_MS de AVL e RN empata dentro da variabilidade.", "4.3cm")])
    rows.append([box(r"Construção e busca simples; asteroid\_\allowbreak{}designation", "2.5cm")] + build_cells +
                [box(r"BUILD\_MS e SEARCH\_MS empatam dentro da variabilidade; as contagens são determinísticas.", "4.3cm")])
    rows.append([box("Busca simples e complexa", "2.5cm")] +
                [cell("Simples: S=" + fmt_pair(simple_times[tree]),
                      "Cs=" + fmt_count(s("simple", "asteroid_designation", 1000, tree, "SEARCH_COMPARISONS")["mean"]),
                      "Complexa: S=" + fmt_pair(complex_times[tree]),
                      "Cs=" + fmt_count(s("complex", "year+on_sentry_list", 1000, tree, "SEARCH_COMPARISONS")["mean"]),
                      "M=" + fmt_count(s("complex", "year+on_sentry_list", 1000, tree, "MATCHED_OFFSETS")["mean"]),
                      "U=" + fmt_count(s("complex", "year+on_sentry_list", 1000, tree, "OUTPUT_RECORDS")["mean"]))
                 for tree in TREES] +
                [box("As modalidades usam chaves de cardinalidades distintas; M maior que U indica offsets duplicados.", "4.3cm")])
    render_table(out/"tabela_quadro_arvores.tex",
                 "Comparação por situação — base asteroids; N=10000, Q=1000; chaves indicadas por linha; "
                 "h=altura (nós), I=comparações de inserção, R=rotações, Rc=recolors, Cs=comparações de busca, "
                 "M=offsets encontrados, U=registros únicos; B=BUILD\\_MS e S=SEARCH\\_MS em ms "
                 "(média $\\pm$ desvio padrão).",
                 "tab:tree-comparison", ["Situação", "ABB", "AVL", "Rubro-negra", "Conclusão"],
                 rows, "p{2.5cm} p{2.7cm} p{2.7cm} p{2.7cm} p{4.3cm}",
                 size=r"\small", scale=False, tabcolsep=3.0, row_rules=True)



def statistical_table(tests, out):
    rows = []
    for row in tests:
        mode = ({"simple": "busca simples", "complex": "busca complexa"}[row["search_type"]]
                if row["metric"] == "SEARCH_MS" else "construção")
        key_label = latex_escape(row["key"]).replace(r"\_", r"\_\allowbreak{}")
        config = (r"\parbox[t]{3.5cm}{\raggedright " +
                  f"{row['dataset']}; $N={row['size']}$\\\\" +
                  f"{row['input_order']}; {mode}\\\\" + key_label + "}")
        pair = {"abb-avl": "ABB--AVL", "avl-rubro_negra": "AVL--RN"}.get(
            row["pair"], latex_escape(row["pair"]))
        rows.append([config, pair, str(row["degrees_freedom"]),
                     fmt_mean(row["first_mean_ms"], 4),
                     fmt_mean(row["second_mean_ms"], 4),
                     fmt_mean(row["difference_pct"], 2)
                     if isinstance(row["difference_pct"], float) else row["difference_pct"],
                     fmt_mean(row["sd_difference_ms"], 5), fmt_mean(row["t"], 3),
                     fmt_p(row["p_value"]),
                     "Sim" if row["reject_h0"] is True else "Não"])
    render_table(out / "tabela_testes_pareados.tex",
                 "Teste t pareado — configuração, par, graus de liberdade, médias e diferença percentual por linha; "
                 "tempos em ms; Q=1000 nas buscas; $r=10$; segundo método como referência; decisão a 5\\%.", "tab:paired-t",
                 ["Base e configuração", "Par", "$gl$", "Média A", "Média B", "$\\Delta$\\%",
                  "$s_d$", "$t$", "$p$", "$H_0$"], rows,
                 "p{3.5cm} l r r r r r r r l", size=r"\small", scale=False,
                 tabcolsep=1.5)


def summarize_degeneracy(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["size"], row["tree"])].append(row)
    summary = []
    for (size, tree), group in sorted(groups.items(), key=lambda item: (int(item[0][0]), item[0][1])):
        statuses = [row["status"] for row in group]
        ok_rows = [row for row in group if row["status"] == "OK"]
        timeout_rows = [row for row in group if row["status"] == "TIMEOUT"]
        unavailable = any(row["status"] == "UNAVAILABLE" for row in group)
        item = {"size": size, "tree": tree,
                "status": "UNAVAILABLE" if unavailable else
                          "TIMEOUT" if not ok_rows and timeout_rows else
                          "PARTIAL" if timeout_rows else "OK",
                "available_distinct": group[0].get("available_distinct", ""),
                "success_runs": len(ok_rows), "timeout_runs": len(timeout_rows),
                "requested_runs": 10}
        for metric in ("TREE_HEIGHT", "INSERT_COMPARISONS", "BUILD_MS"):
            values = [float(row[metric]) for row in ok_rows if row.get(metric)]
            item[f"mean_{metric}"] = statistics.mean(values) if values else ""
            item[f"stddev_{metric}"] = statistics.stdev(values) if len(values) > 1 else (
                0.0 if values else "")
        summary.append(item)
    return summary


def degeneration_table(summary, out):
    rows = []
    for row in summary:
        count = (f"OK {row['success_runs']}/10; TIMEOUT {row['timeout_runs']}"
                 if row["status"] in ("OK", "PARTIAL", "TIMEOUT") else row["status"])
        values = []
        for metric in ("TREE_HEIGHT", "INSERT_COMPARISONS", "BUILD_MS"):
            mean, sd = row[f"mean_{metric}"], row[f"stddev_{metric}"]
            if mean == "":
                values.append("—")
            elif metric == "BUILD_MS":
                values.append(fmt_pair({"mean": mean, "stddev": sd}))
            else:
                values.append(fmt_count(mean))
        rows.append([row["size"], latex_escape(row["tree"]), count,
                     row["available_distinct"], *values])
    render_table(out/"tabela_degeneracao_abb.tex",
                 "Degeneração com asteroid\\_designation da base asteroids; chaves distintas em ordem crescente; "
                 "N, árvore e repetições por linha; altura e comparações como contagens inteiras; "
                 "BUILD\\_MS em ms (média e desvio padrão, omitido quando zero).",
                 "tab:degeneration", ["N solicitado", "Árvore", "Execuções", "Distintas disponíveis",
                                      "Altura", "Comparações", "BUILD\\_MS"], rows,
                 "r l l r r r r", scale=True)


def panel_svg(lines, x, y, width, height, title, x_label, y_label, series,
              logarithmic=False, logarithmic_y=False):
    left, right, top, bottom = 150, 35, 75, 110
    plot_w, plot_h = width-left-right, height-top-bottom
    all_points = [point for _, points in series for point in points]
    if not all_points:
        return
    transform_x = (lambda v: math.log10(max(float(v), 1.0))) if logarithmic else float
    transform_y = (lambda v: math.log10(max(float(v), 1e-12))) if logarithmic_y else float
    raw_x = [float(p[0]) for p in all_points]
    tx = [transform_x(v) for v in raw_x]
    ty_low = [transform_y(max(float(p[1])-float(p[2]), 1e-12)
                          if logarithmic_y else float(p[1])-float(p[2]))
              for p in all_points]
    ty_high = [transform_y(float(p[1])+float(p[2])) for p in all_points]
    x_min, x_max = min(tx), max(tx)
    y_min = min(ty_low) if logarithmic_y else 0.0
    y_max = max(ty_high)
    if x_min == x_max:
        x_min -= 1
        x_max += 1
    if y_min == y_max:
        y_max = y_min + 1
    X = lambda value: x + left + (transform_x(value)-x_min)/(x_max-x_min)*plot_w
    Y = lambda value: y + top + plot_h - (transform_y(value)-y_min)/(y_max-y_min)*plot_h
    lines.append(f'<text x="{x+width/2}" y="{y+32}" text-anchor="middle" font-size="32" font-family="sans-serif">{html.escape(title)}</text>')
    lines.append(f'<path d="M{x+left},{y+top} V{y+top+plot_h} H{x+width-right}" fill="none" stroke="#222"/>')
    for tick in range(5):
        ratio = tick/4
        py = y+top+plot_h-ratio*plot_h
        transformed_val = y_min+ratio*(y_max-y_min)
        val = 10 ** transformed_val if logarithmic_y else transformed_val
        tick_label = (f"{int(round(val)):,}".replace(",", ".")
                      if 100 <= val < 100_000 else f"{val:.2g}")
        lines.append(f'<path d="M{x+left},{py:.1f} H{x+width-right}" stroke="#ddd"/>')
        lines.append(f'<text x="{x+left-12}" y="{py+5:.1f}" text-anchor="end" font-size="23" font-family="sans-serif">{tick_label}</text>')
    ticks = sorted(set(raw_x))
    if len(ticks) > 5:
        ticks = [ticks[round(i*(len(ticks)-1)/4)] for i in range(5)]
    for val in ticks:
        px = X(val)
        lines.append(f'<path d="M{px:.1f},{y+top} V{y+top+plot_h}" stroke="#eee"/>')
        lines.append(f'<text x="{px:.1f}" y="{y+top+plot_h+25}" text-anchor="middle" font-size="23" font-family="sans-serif">{val:g}</text>')
    lines.append(f'<text x="{x+width/2}" y="{y+height-18}" text-anchor="middle" font-size="24" font-family="sans-serif">{html.escape(x_label)}</text>')
    lines.append(f'<text transform="translate({x+20} {y+top+plot_h/2}) rotate(-90)" text-anchor="middle" font-size="23" font-family="sans-serif">{html.escape(y_label)}</text>')
    colors = {"abb": "#2457a7", "avl": "#d14a32", "rubro_negra": "#23834a"}
    for si, (label, points) in enumerate(series):
        ordered = sorted(points, key=lambda p: float(p[0]))
        coords = [(X(p[0]), Y(p[1])) for p in ordered]
        color = colors.get(label, ("#2457a7", "#d14a32", "#23834a")[si % 3])
        if len(coords) > 1:
            lines.append('<path d="M' + ' L'.join(f'{px:.1f},{py:.1f}' for px,py in coords) +
                         f'" fill="none" stroke="{color}" stroke-width="2.5"/>')
        for p in ordered:
            low = max(0.0, float(p[1])-float(p[2])) if not logarithmic_y else max(float(p[1])-float(p[2]), 1e-12)
            px, py, y1, y2 = X(p[0]), Y(p[1]), Y(low), Y(float(p[1])+float(p[2]))
            lines.append(f'<path d="M{px:.1f},{y1:.1f} V{y2:.1f} M{px-7:.1f},{y1:.1f} H{px+7:.1f} M{px-7:.1f},{y2:.1f} H{px+7:.1f}" stroke="{color}" stroke-width="2"/>')
            lines.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{color}"/>')
        ly = y+height-48+(si//3)*20
        lx = x+left+(si%3)*190
        lines.append(f'<path d="M{lx},{ly} h26" stroke="{color}" stroke-width="4"/><text x="{lx+34}" y="{ly+5}" font-size="21" font-family="sans-serif">{html.escape(label)}</text>')


def save_composite(path, panels, x_label, y_label, logarithmic=False,
                   logarithmic_y=False, horizontal=False):
    width, panel_height = 1400, 650
    height = panel_height if horizontal else panel_height * len(panels)
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="100%" height="100%" fill="white"/>']
    for i, panel in enumerate(panels):
        x = 10 + i * 690 if horizontal else 10
        y = 0 if horizontal else i * panel_height
        panel_width = 680 if horizontal else 1380
        panel_svg(lines, x, y, panel_width, panel_height, panel["title"],
                  x_label, y_label, panel["series"], logarithmic, logarithmic_y)
    lines.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    converter = shutil.which("rsvg-convert")
    if not converter:
        raise RuntimeError("rsvg-convert é necessário para gerar os gráficos PDF")
    subprocess.run([converter, "-f", "pdf", "-o", str(path.with_suffix(".pdf")), str(path)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def scatter_panel(lines, x, y, width, height, title, x_label, y_label, series):
    left, right, top, bottom = 125, 35, 75, 110
    plot_w, plot_h = width-left-right, height-top-bottom
    points = [point for _, values in series for point in values]
    if not points:
        return
    x_limit = max(float(p[0]) for p in points) * 1.05
    y_limit = max(float(p[1]) for p in points) * 1.08
    x_limit = max(x_limit, 1e-12)
    y_limit = max(y_limit, 1e-12)
    x_threshold = 1.0
    y_threshold = 0.001 if "SEARCH_MS" in y_label else 1.0
    transform = lambda value, threshold: math.log10(1.0 + max(float(value), 0.0)/threshold)
    x_max = transform(x_limit, x_threshold)
    y_max = transform(y_limit, y_threshold)
    X = lambda value: x + left + transform(value, x_threshold)/x_max*plot_w
    Y = lambda value: y + top + plot_h - transform(value, y_threshold)/y_max*plot_h
    lines.append(f'<text x="{x+width/2}" y="{y+34}" text-anchor="middle" font-size="30" font-family="sans-serif">{html.escape(title)}</text>')
    lines.append(f'<path d="M{x+left},{y+top} V{y+top+plot_h} H{x+left+plot_w}" fill="none" stroke="#222"/>')
    for tick in range(5):
        ratio = tick / 4
        px = x + left + ratio * plot_w
        py = y + top + plot_h - ratio * plot_h
        x_tick = x_threshold * (10 ** (ratio*x_max) - 1.0)
        y_tick = y_threshold * (10 ** (ratio*y_max) - 1.0)
        lines.append(f'<path d="M{px:.1f},{y+top} V{y+top+plot_h} M{x+left},{py:.1f} H{x+left+plot_w}" stroke="#e4e4e4"/>')
        lines.append(f'<text x="{px:.1f}" y="{y+top+plot_h+26}" text-anchor="middle" font-size="23" font-family="sans-serif">{x_tick:.3g}</text>')
        lines.append(f'<text x="{x+left-14}" y="{py+5:.1f}" text-anchor="end" font-size="23" font-family="sans-serif">{y_tick:.3g}</text>')
    lines.append(f'<text x="{x+left+plot_w/2}" y="{y+height-18}" text-anchor="middle" font-size="24" font-family="sans-serif">{html.escape(x_label)}</text>')
    lines.append(f'<text transform="translate({x+20} {y+top+plot_h/2}) rotate(-90)" text-anchor="middle" font-size="23" font-family="sans-serif">{html.escape(y_label)}</text>')
    colors = {"abb": "#2457a7", "avl": "#d14a32", "rubro_negra": "#23834a"}
    for i, (tree, values) in enumerate(series):
        color = colors[tree]
        for px, py in values:
            lines.append(f'<circle cx="{X(px):.1f}" cy="{Y(py):.1f}" r="7" fill="{color}" fill-opacity="0.82"/>')
        lx = x + left + i * 150
        ly = y + height - 48
        lines.append(f'<circle cx="{lx+7}" cy="{ly}" r="7" fill="{color}"/><text x="{lx+24}" y="{ly+5}" font-size="21" font-family="sans-serif">{html.escape(tree)}</text>')


def save_scatter_composite(path, panels, x_label, y_label):
    width, height = 1400, 650
    lines = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="100%" height="100%" fill="white"/>']
    for i, panel in enumerate(panels):
        scatter_panel(lines, 10+i*690, 0, 680, height, panel["title"],
                      x_label, y_label, panel["series"])
    lines.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")
    converter = shutil.which("rsvg-convert")
    if not converter:
        raise RuntimeError("rsvg-convert é necessário para gerar os gráficos PDF")
    subprocess.run([converter, "-f", "pdf", "-o", str(path.with_suffix(".pdf")), str(path)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def plot_series(rows, criteria, x_field, metric):
    result = []
    for tree in TREES:
        points = []
        for row in rows:
            if row.get("tree") != tree or row.get("metric") != metric:
                continue
            if all(str(row.get(k)) == str(v) for k,v in criteria.items()):
                points.append((float(row[x_field]), row["mean"], row["stddev"]))
        if points:
            result.append((tree, points))
    return result


def make_required_plots(build, search, output_dir):
    high_keys = {dataset: keys[1] for dataset,keys in CARDINALITY_KEYS.items()}
    panels = []
    for dataset, key in high_keys.items():
        panels.append({"title": f"{dataset}: {key}; alta cardinalidade",
                       "series": plot_series(build, {"dataset": dataset, "key": key},
                                             "size", "BUILD_MS")})
    save_composite(output_dir/"construcao_por_tamanho.svg", panels,
                   "Registros indexados (N)", "BUILD_MS (ms)")

    panels = []
    for dataset, key in high_keys.items():
        panels.append({"title": f"{dataset}: {key}; N=10000",
                       "series": plot_series(search, {"dataset": dataset, "size": "10000",
                           "search_type": "simple", "key": key}, "query_count", "SEARCH_MS")})
    save_composite(output_dir/"busca_simples_por_chaves.svg", panels,
                   "Chaves consultadas (Q)", "SEARCH_MS (ms)", logarithmic=True,
                   horizontal=True)

    panels = []
    for dataset, key in COMPLEX_KEYS.items():
        panels.append({"title": f"{dataset}: {key}; N=10000",
                       "series": plot_series(search, {"dataset": dataset, "size": "10000",
                           "search_type": "complex", "key": key}, "query_count", "SEARCH_MS")})
    save_composite(output_dir/"busca_complexa_por_chaves.svg", panels,
                   "Chaves consultadas (Q)", "SEARCH_MS (ms)", logarithmic=True,
                   horizontal=True)


def make_correlation_plots(build, search, output_dir):
    search_lookup = {(r["dataset"], r["size"], r["search_type"], r["key"],
                      r["query_count"], r["tree"], r["metric"]): r for r in search}
    search_panels = []
    for dataset in ("asteroids", "games"):
        high_key = CARDINALITY_KEYS[dataset][1]
        size = str(max(int(r["size"]) for r in search if r["dataset"] == dataset))
        series = []
        for tree in TREES:
            points = []
            configs = [("simple", high_key, str(q)) for q in (1, 10, 100, 1000)]
            configs.extend(("complex", COMPLEX_KEYS[dataset], str(q))
                           for q in (10, 100, 1000))
            for search_type, key, count in configs:
                xrow = search_lookup.get((dataset, size, search_type, key, count,
                                          tree, "SEARCH_COMPARISONS"))
                yrow = search_lookup.get((dataset, size, search_type, key, count,
                                          tree, "SEARCH_MS"))
                if xrow is not None and yrow is not None:
                    points.append((xrow["mean"], yrow["mean"]))
            series.append((tree, points))
        search_panels.append({"title": f"{dataset}; N={size}",
                              "series": series})
    save_scatter_composite(output_dir/"busca_comparacoes_desempenho.svg",
                           search_panels, "Comparações (escala logarítmica)",
                           "SEARCH_MS (ms; escala logarítmica)")

    build_lookup = {(r["dataset"], r["size"], r["tree"], r["key"], r["metric"]): r
                    for r in build}
    build_panels = []
    for dataset in ("asteroids", "games"):
        high_key = CARDINALITY_KEYS[dataset][1]
        sizes = sorted({r["size"] for r in build if r["dataset"] == dataset and
                        r["key"] == high_key}, key=int)
        series = []
        for tree in TREES:
            points = []
            for size in sizes:
                values = [build_lookup.get((dataset, size, tree, high_key, metric))
                          for metric in ("INSERT_COMPARISONS", "ROTATIONS", "RECOLORS")]
                time_row = build_lookup.get((dataset, size, tree, high_key, "BUILD_MS"))
                if time_row is not None and all(value is not None for value in values):
                    operation_count = sum(float(value["mean"]) for value in values)
                    points.append((operation_count, float(time_row["mean"])))
            series.append((tree, points))
        build_panels.append({"title": f"{dataset}; alta cardinalidade",
                             "series": series})
    save_scatter_composite(output_dir/"construcao_operacoes_desempenho.svg",
                           build_panels,
                           "Operações de inserção (escala logarítmica)",
                           "BUILD_MS (ms; escala logarítmica)")


def make_degeneration_plot(rows, output_dir):
    panels = []
    for metric, title in (("TREE_HEIGHT", "Altura da árvore (nós)"),
                          ("INSERT_COMPARISONS", "Comparações de inserção (operações)")):
        groups = defaultdict(list)
        for row in rows:
            if row["status"] == "OK" and row["size"] in ("1000", "10000"):
                groups[(row["tree"], row["size"])].append(float(row[metric]))
        series = []
        for tree in TREES:
            points = []
            for size in ("1000", "10000"):
                values = groups.get((tree, size), [])
                if values:
                    points.append((int(size), statistics.mean(values),
                                   statistics.stdev(values) if len(values) > 1 else 0.0))
            if points:
                series.append((tree, points))
        panels.append({"title": title, "series": series})
    save_composite(output_dir/"entrada_crescente_altura_comparacoes.svg", panels,
                   "Chaves distintas inseridas em ordem crescente (N)",
                   "Valor da métrica (escala logarítmica)", logarithmic_y=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT/"resultados")
    parser.add_argument("--output-dir", type=Path, default=ROOT/"docs/build/graficos")
    args = parser.parse_args()
    build_raw = load_csv(args.data_dir/"construcao.csv")
    search_raw = load_csv(args.data_dir/"busca.csv")
    for row in search_raw:
        row["OTHER_MS"] = str(float(row["TOTAL_MS"]) - sum(float(row[name]) for name in
            ("LOAD_INDEX_MS", "SEARCH_MS", "DEDUP_MS", "FETCH_MS", "WRITE_MS")))
    build = grouped_summary(build_raw, ["dataset", "size", "tree", "key"], BUILD_METRICS)
    search = grouped_summary(search_raw,
        ["dataset", "size", "search_type", "key", "query_count", "tree"], SEARCH_METRICS)
    degeneracy_path = args.data_dir/"degeneracao_abb.csv"
    degeneracy_raw = load_csv(degeneracy_path) if degeneracy_path.is_file() else []
    degeneracy = summarize_degeneracy(degeneracy_raw) if degeneracy_raw else []
    tests = paired_t_tests(search_raw, build_raw, degeneracy_raw)
    write_csv(args.data_dir/"resumo_construcao.csv", build,
              ("dataset", "size", "tree", "key", "metric", "mean", "stddev", "runs", "reference"))
    write_csv(args.data_dir/"resumo_busca.csv", search,
              ("dataset", "size", "search_type", "key", "query_count", "tree", "metric", "mean", "stddev", "runs", "reference"))
    write_csv(args.data_dir/"resumo_testes_pareados.csv", tests,
              ("metric", "dataset", "size", "input_order", "search_type", "key",
               "query_count", "pair", "repetitions", "degrees_freedom", "first_mean_ms",
               "second_mean_ms", "mean_difference_ms", "difference_pct",
               "sd_difference_ms", "t", "p_value", "reject_h0"))
    if degeneracy:
        write_csv(args.data_dir/"resumo_degeneracao_abb.csv", degeneracy)
    build_tables(build, ROOT/"docs/build")
    search_tables(build, search, ROOT/"docs/build")
    tree_comparison_table(build, search, ROOT/"docs/build")
    statistical_table(tests, ROOT/"docs/build")
    if degeneracy:
        degeneration_table(degeneracy, ROOT/"docs/build")
    make_required_plots(build, search, args.output_dir)
    make_correlation_plots(build, search, args.output_dir)
    if degeneracy_raw:
        make_degeneration_plot(degeneracy_raw, args.output_dir)
    print(f"Resumos CSV salvos em {args.data_dir}; {len(tests)} testes t pareados gerados.")


if __name__ == "__main__":
    main()
