#!/usr/bin/env python3
"""Executa de forma reprodutível os experimentos das árvores do Projeto 2."""
import argparse
import csv
import hashlib
import os
import platform
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261125
TREES = ("abb", "avl", "rubro_negra")
SIZES = (1000, 10000, 50000, 100000)
SIMPLE_COUNTS = (1, 10, 100, 1000)
COMPLEX_COUNTS = (10, 100, 1000)
BUILD_FIELDS = ("INPUT_RECORDS", "INDEXED_RECORDS", "DISTINCT_KEYS", "TREE_HEIGHT",
                "INSERT_COMPARISONS", "ROTATIONS", "RECOLORS", "READ_MS", "INSERT_MS",
                "BUILD_MS", "SAVE_INDEX_MS")
SEARCH_FIELDS = ("INDEX_COUNT", "QUERY_KEYS", "SEARCH_COMPARISONS", "MATCHED_OFFSETS",
                 "OUTPUT_RECORDS", "LOAD_INDEX_MS", "SEARCH_MS", "DEDUP_MS", "FETCH_MS",
                 "WRITE_MS", "TOTAL_MS")
BUILD_HEADER = ("dataset", "size", "repetition", "tree", "key") + BUILD_FIELDS
SEARCH_HEADER = ("dataset", "size", "repetition", "tree", "search_type", "key", "query_count") + SEARCH_FIELDS


def csv_reader(path):
    stream = path.open("r", encoding="utf-8-sig", newline="")
    sample = stream.read(8192)
    stream.seek(0)
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    header = next(csv.reader(stream, dialect=dialect), [])
    if "DiscountDLC count" in header:
        position = header.index("DiscountDLC count")
        header[position:position + 1] = ["Discount", "DLC count"]
    stream.seek(0)
    rows = csv.DictReader(stream, dialect=dialect, fieldnames=header)
    next(rows, None)
    return stream, rows


def inspect_base(path):
    stream, rows = csv_reader(path)
    try:
        headers = rows.fieldnames or []
        count = sum(1 for _ in rows)
        return headers, count
    finally:
        stream.close()


def reservoir_sample(path, count, seed, output):
    """Mantém no máximo count linhas na memória e grava na ordem embaralhada."""
    stream, rows = csv_reader(path)
    reservoir = []
    rng = random.Random(seed)
    try:
        headers = rows.fieldnames or []
        for seen, row in enumerate(rows, 1):
            if seen <= count:
                reservoir.append(row)
            else:
                slot = rng.randrange(seen)
                if slot < count:
                    reservoir[slot] = row
    finally:
        stream.close()
    rng.shuffle(reservoir)
    with output.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(reservoir)


def write_rows(path, headers, rows):
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=headers, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def metrics(output):
    values = {}
    for line in output.splitlines():
        if "=" in line:
            name, value = line.split("=", 1)
            values[name] = value
    return values


def run(command, timeout):
    result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=timeout)
    parsed = metrics(result.stdout)
    if result.returncode or parsed.get("STATUS") != "OK":
        raise RuntimeError("Falha ao executar: " + " ".join(map(str, command)) +
                           "\n" + result.stderr + "\n" + result.stdout)
    return parsed


def usable_values(path, column, limit=200000):
    stream, rows = csv_reader(path)
    values = []
    seen = set()
    try:
        for row in rows:
            value = row.get(column, "")
            if value and "|" not in value and "\n" not in value and "\r" not in value:
                if value not in seen:
                    seen.add(value)
                    values.append(value)
                    if len(values) >= limit:
                        break
    finally:
        stream.close()
    return values


def query_values(values, amount, rng):
    if not values:
        raise RuntimeError("A coluna não possui valores utilizáveis")
    result = [values[rng.randrange(len(values))] for _ in range(amount)]
    # Cada lote inclui uma chave presente, uma ausente e repetição quando há espaço.
    if amount >= 1:
        result[0] = values[0]
    if amount >= 2:
        result[1] = "__CHAVE_INEXISTENTE_PROJETO2__"
    if amount >= 3:
        result[2] = result[0]
    return result


def save_queries(path, entries):
    path.write_text("".join(f"KEY|{column}|{value}\n" for column, value in entries),
                    encoding="utf-8")


def digest(path):
    value = hashlib.md5()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def write_environment(path):
    cpu = "indisponível"
    try:
        for line in Path("/proc/cpuinfo").read_text(errors="replace").splitlines():
            if line.lower().startswith(("model name", "hardware")):
                cpu = line.split(":", 1)[-1].strip()
                break
    except OSError:
        pass
    ram = "indisponível"
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                ram = f"{int(line.split()[1]) // 1024} MiB"
                break
    except OSError:
        pass
    compiler = "indisponível"
    cc = os.environ.get("CC", "cc")
    try:
        compiler = subprocess.run([cc, "--version"], text=True, capture_output=True,
                                  check=False).stdout.splitlines()[0]
    except (OSError, IndexError):
        pass
    governors = sorted(Path("/sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_governor"))
    governor = "indisponível"
    if governors:
        try:
            governor = governors[0].read_text().strip()
        except OSError:
            pass
    rotational = sorted(Path("/sys/block").glob("*/queue/rotational"))
    storage = "indisponível"
    if rotational:
        try:
            storage = "rotacional" if any(p.read_text().strip() == "1" for p in rotational) else "não rotacional"
        except OSError:
            pass
    path.write_text(
        f"CPU: {cpu}\nRAM: {ram}\nSO: {platform.platform()}\n"
        f"Compilador: {compiler}\nFlags: -std=c99 -Wall -Wextra -Wpedantic -O2\n"
        f"Armazenamento: {storage}\nGovernor: {governor}\nSemente: {SEED}\n",
        encoding="utf-8")


def collect_queries(path, columns, rng):
    mapping = {column: usable_values(path, column) for column in columns}
    simple = {}
    for column, values in mapping.items():
        for amount in SIMPLE_COUNTS:
            simple[(column, amount)] = query_values(values, amount, rng)
    first, second = columns[:2]
    complex_queries = {}
    for amount in COMPLEX_COUNTS:
        left = (amount + 1) // 2
        right = amount // 2
        complex_queries[amount] = ([(first, value) for value in query_values(mapping[first], left, rng)] +
                                   [(second, value) for value in query_values(mapping[second], right, rng)])
    return simple, complex_queries


def run_experiments(args):
    binary = (ROOT / "trabalho").resolve()
    datasets = [
        ("asteroids", args.asteroids, "nasa", ("year", "on_sentry_list", "asteroid_designation")),
        ("games", args.games, "games", ("Genres", "Release date", "AppID")),
    ]
    out = ROOT / "resultados"
    out.mkdir(exist_ok=True)
    write_environment(out / "ambiente.txt")
    build_path, search_path = out / "construcao.csv", out / "busca.csv"
    build_file = build_path.open("w", newline="", encoding="utf-8")
    search_file = search_path.open("w", newline="", encoding="utf-8")
    build_writer = csv.DictWriter(build_file, BUILD_HEADER, lineterminator="\n")
    search_writer = csv.DictWriter(search_file, SEARCH_HEADER, lineterminator="\n")
    build_writer.writeheader(); search_writer.writeheader()
    try:
        with tempfile.TemporaryDirectory(prefix="projeto2-exp-") as temporary:
            temp = Path(temporary)
            for dataset, original, reader, columns in datasets:
                if not original.is_file():
                    raise RuntimeError(f"Base ausente: {original}")
                headers, total = inspect_base(original)
                missing = [column for column in columns if column not in headers]
                if missing:
                    raise RuntimeError(f"Colunas ausentes em {original}: {missing}")
                requested = set(min(size, total) for size in args.sizes if total)
                if not args.skip_full:
                    requested.add(total)
                targets = sorted(requested)
                sample_rows = []
                max_sample = max((size for size in targets if size < total), default=0)
                sample_path = temp / f"{dataset}_reservoir.csv"
                if max_sample > 0:
                    reservoir_sample(original, max_sample, SEED, sample_path)
                    sample_stream, sample_reader = csv_reader(sample_path)
                    try:
                        for row in sample_reader:
                            sample_rows.append(row)
                    finally:
                        sample_stream.close()
                    # Os tamanhos menores são prefixos da mesma amostra aleatória.
                    for size in targets:
                        if size == total:
                            continue
                        path = temp / f"{dataset}_{size}.csv"
                        write_rows(path, headers, sample_rows[:size])
                
                for size in targets:
                    if size == total:
                        input_path = original
                    elif max_sample > 0:
                        input_path = temp / f"{dataset}_{size}.csv"
                    else:
                        reservoir_sample(original, size, SEED + size, temp / f"{dataset}_{size}.csv")
                        input_path = temp / f"{dataset}_{size}.csv"
                    query_rng = random.Random(SEED + size + (0 if dataset == "asteroids" else 1_000_000))
                    simple_queries, complex_queries = collect_queries(input_path, columns, query_rng)
                    query_paths = {}
                    for (column, amount), entries in simple_queries.items():
                        qpath = temp / f"q_{dataset}_{size}_{column}_{amount}.txt"
                        save_queries(qpath, [(column, value) for value in entries])
                        query_paths[("simple", column, amount)] = qpath
                    for amount, entries in complex_queries.items():
                        qpath = temp / f"q_{dataset}_{size}_complex_{amount}.txt"
                        save_queries(qpath, entries)
                        query_paths[("complex", "pair", amount)] = qpath
                    print(f"{dataset}: N={size} (base={total})", flush=True)
                    for repetition in range(10):
                        print(f"  repetição {repetition + 1}/10", flush=True)
                        order = TREES[repetition % 3:] + TREES[:repetition % 3]
                        index_paths = {}
                        for column in columns:
                            for tree in order:
                                index_path = temp / f"{dataset}_{size}_{repetition}_{tree}_{columns.index(column)}.idx"
                                parsed = run([str(binary), "--mode", "index", "--reader", reader,
                                              "--input", str(input_path), "--tree", tree, "--key", column,
                                              "--index", str(index_path), "--limit", "0"], args.timeout)
                                build_writer.writerow({"dataset": dataset, "size": size,
                                    "repetition": repetition, "tree": tree, "key": column,
                                    **{field: parsed.get(field, "") for field in BUILD_FIELDS}})
                                index_paths[(tree, column)] = index_path
                        output_hashes = {}
                        for tree in order:
                            for column in columns:
                                for amount in SIMPLE_COUNTS:
                                    qpath = query_paths[("simple", column, amount)]
                                    output = temp / f"out_{tree}_{column}_{amount}.csv"
                                    parsed = run([str(binary), "--mode", "search", "--reader", reader,
                                        "--input", str(input_path), "--index", str(index_paths[(tree, column)]),
                                        "--query", str(qpath), "--output", str(output)], args.timeout)
                                    output_hashes[("simple", column, amount, tree)] = digest(output)
                                    search_writer.writerow({"dataset": dataset, "size": size,
                                        "repetition": repetition, "tree": tree, "search_type": "simple",
                                        "key": column, "query_count": amount,
                                        **{field: parsed.get(field, "") for field in SEARCH_FIELDS}})
                            for amount in COMPLEX_COUNTS:
                                first, second = columns[:2]
                                qpath = query_paths[("complex", "pair", amount)]
                                output = temp / f"out_{tree}_complex_{amount}.csv"
                                parsed = run([str(binary), "--mode", "search", "--reader", reader,
                                    "--input", str(input_path), "--index", str(index_paths[(tree, first)]),
                                    "--index", str(index_paths[(tree, second)]), "--query", str(qpath),
                                    "--output", str(output)], args.timeout)
                                output_hashes[("complex", "pair", amount, tree)] = digest(output)
                                search_writer.writerow({"dataset": dataset, "size": size,
                                    "repetition": repetition, "tree": tree, "search_type": "complex",
                                    "key": f"{first}+{second}", "query_count": amount,
                                    **{field: parsed.get(field, "") for field in SEARCH_FIELDS}})
                        for workload in {(kind, col, amount) for kind, col, amount, _ in output_hashes}:
                            hashes = {output_hashes[(*workload, tree)] for tree in TREES}
                            if len(hashes) != 1:
                                raise RuntimeError(f"Saídas divergentes: {dataset}, {size}, {workload}, rep={repetition}")
                        build_file.flush(); search_file.flush()
    finally:
        build_file.close(); search_file.close()


def run_degenerate(args):
    binary = (ROOT / "trabalho").resolve()
    base = args.asteroids
    with tempfile.TemporaryDirectory(prefix="projeto2-degeneracao-") as temporary:
        temp = Path(temporary)
        headers, total = inspect_base(base)
        if "asteroid_designation" not in headers:
            raise RuntimeError("Coluna asteroid_designation ausente")
        stream, rows = csv_reader(base)
        selected = []
        seen = set()
        try:
            for row in rows:
                value = row["asteroid_designation"]
                if value and value not in seen:
                    seen.add(value)
                    selected.append(row)
                    if len(selected) >= 50000:
                        break
        finally:
            stream.close()
        selected.sort(key=lambda row: row["asteroid_designation"].encode("utf-8"))
        requested_sizes = (1000, 10000, 50000)
        available = len(selected)
        path = ROOT / "resultados/degeneracao_abb.csv"
        with path.open("w", newline="", encoding="utf-8") as output:
            fields = ("size", "tree", "repetition", "status", "available_distinct",
                      "TREE_HEIGHT", "INSERT_COMPARISONS", "BUILD_MS", "timeout_seconds", "detail")
            writer = csv.DictWriter(output, fieldnames=fields,
                                    lineterminator="\n")
            writer.writeheader()
            for size in requested_sizes:
                if size > available:
                    for tree in TREES:
                        writer.writerow({"size": size, "tree": tree, "repetition": "",
                            "status": "UNAVAILABLE", "available_distinct": available,
                            "timeout_seconds": args.degenerate_timeout,
                            "detail": f"apenas {available} designações distintas não vazias na base"})
                    output.flush()
                    continue
                input_path = temp / f"sorted_{size}.csv"
                write_rows(input_path, headers, selected[:size])
                for repetition in range(10):
                    order = TREES[repetition % 3:] + TREES[:repetition % 3]
                    print(f"degeneração: N={size}, repetição {repetition + 1}/10", flush=True)
                    for tree in order:
                        index_path = temp / f"sorted_{size}_{tree}_{repetition}.idx"
                        command = [str(binary), "--mode", "index", "--reader", "nasa",
                                   "--input", str(input_path), "--tree", tree,
                                   "--key", "asteroid_designation", "--index", str(index_path),
                                   "--limit", "0"]
                        row = {"size": size, "tree": tree, "repetition": repetition + 1,
                               "available_distinct": available,
                               "timeout_seconds": args.degenerate_timeout}
                        try:
                            parsed = run(command, args.degenerate_timeout)
                            row.update(status="OK", detail="")
                            row.update({name: parsed.get(name, "") for name in
                                        ("TREE_HEIGHT", "INSERT_COMPARISONS", "BUILD_MS")})
                        except subprocess.TimeoutExpired:
                            row.update(status="TIMEOUT", detail="limite por execução excedido")
                        writer.writerow(row)
                        output.flush()
            if available < 50000:
                print(f"N=50000 indisponível: apenas {available} designações distintas não vazias.",
                      flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asteroids", type=Path, default=ROOT / "dados" / "asteroids.csv")
    parser.add_argument("--games", type=Path, default=ROOT / "dados" / "games.csv")
    parser.add_argument("--timeout", type=int, default=1800, help="limite em segundos por execução normal")
    parser.add_argument("--degenerate-timeout", type=int, default=120)
    parser.add_argument("--sizes", type=int, nargs="+", default=list(SIZES),
                        help="tamanhos de amostra; a base completa é sempre incluída")
    parser.add_argument("--skip-full", action="store_true",
                        help="omitir a base completa; útil para validar o pipeline")
    parser.add_argument("--skip-degenerate", action="store_true")
    parser.add_argument("--degenerate-only", action="store_true",
                        help="executar apenas o cenário ordenado das árvores")
    args = parser.parse_args()
    args.asteroids = args.asteroids.resolve()
    args.games = args.games.resolve()
    if args.degenerate_only:
        run_degenerate(args)
        return
    run_experiments(args)
    if not args.skip_degenerate:
        run_degenerate(args)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, csv.Error) as error:
        print(f"Erro: {error}", file=sys.stderr)
        raise SystemExit(1)
