#include "app.h"
#include "index_file.h"
#include "reader.h"
#include "timer.h"
#include "tree.h"

#include <stdio.h>
#include <string.h>

typedef struct {
    uint64_t input_records;
    uint64_t indexed_records;
    double build_ms;
    double save_ms;
    double read_ms;
    double insert_ms;
} INDEX_METRICS;

static TREE_KIND parse_kind(const char *name) {
    if (strcmp(name, "abb") == 0) return TREE_ABB;
    if (strcmp(name, "avl") == 0) return TREE_AVL;
    if (strcmp(name, "rubro_negra") == 0) return TREE_RB;
    return 0;
}

static const char *kind_name(TREE_KIND kind) {
    if (kind == TREE_ABB) return "abb";
    if (kind == TREE_AVL) return "avl";
    return "rubro_negra";
}

static bool valid_index_args(const CLI_ARGS *args, TREE_KIND *kind) {
    if (args->tree_name == NULL || args->key == NULL || args->index_count != 1) {
        fprintf(stderr, "Indexação exige --tree, --key e um --index\n");
        return false;
    }
    *kind = parse_kind(args->tree_name);
    if (*kind == 0) fprintf(stderr, "Tipo de árvore inválido: %s\n", args->tree_name);
    return *kind != 0;
}

static bool build_tree(const CLI_ARGS *args, READER *reader, TREE *tree,
                       size_t column, INDEX_METRICS *metrics) {
    char **fields;
    size_t field_count;
    uint64_t offset;
    READER_STATUS status = READER_OK;
    double total_start = timer_now_ms();
    while (args->limit == 0 || metrics->input_records < args->limit) {
        double start = timer_now_ms();
        status = reader_next(reader, &fields, &field_count, &offset);
        metrics->read_ms += timer_now_ms() - start;
        if (status == READER_EOF) break;
        if (status == READER_ERROR) break;
        if (column >= field_count) return false;
        metrics->input_records++;
        start = timer_now_ms();
        if (!tree_insert(tree, fields[column], offset)) return false;
        metrics->insert_ms += timer_now_ms() - start;
        metrics->indexed_records++;
    }
    metrics->build_ms = timer_now_ms() - total_start;
    if (status == READER_ERROR) {
        fprintf(stderr, "Falha ao ler a base: %s\n", reader_error(reader));
        return false;
    }
    return true;
}

static void print_index_metrics(bool ok, bool tree_type_valid,
                                bool height_valid, TREE_KIND kind,
                                const char *key,
                                const INDEX_METRICS *metrics,
                                const TREE_STATS *stats) {
    printf("STATUS=%s\n", ok ? "OK" : "ERROR");
    if (tree_type_valid) printf("TREE=%s\n", kind_name(kind));
    printf("KEY=%s\n", key == NULL ? "" : key);
    printf("INPUT_RECORDS=%llu\nINDEXED_RECORDS=%llu\nDISTINCT_KEYS=%llu\n",
           (unsigned long long)metrics->input_records,
           (unsigned long long)metrics->indexed_records,
           (unsigned long long)stats->distinct);
    if (height_valid)
        printf("TREE_HEIGHT=%llu\n", (unsigned long long)stats->height);
    else
        printf("TREE_HEIGHT=NA\n");
    printf("INSERT_COMPARISONS=%llu\nROTATIONS=%llu\nRECOLORS=%llu\n",
           (unsigned long long)stats->comparisons,
           (unsigned long long)stats->rotations, (unsigned long long)stats->recolors);
    printf("READ_MS=%.3f\nINSERT_MS=%.3f\nBUILD_MS=%.3f\nSAVE_INDEX_MS=%.3f\n",
           metrics->read_ms, metrics->insert_ms, metrics->build_ms,
           metrics->save_ms);
}

static bool prepare_index(const CLI_ARGS *args, TREE_KIND kind,
                          READER **reader, TREE **tree, size_t *column) {
    *reader = reader_open(args->input, args->reader);
    *tree = tree_create(kind);
    if (*reader == NULL || *tree == NULL) {
        fprintf(stderr, "Não foi possível iniciar leitor e árvore para '%s'\n", args->input);
        return false;
    }
    *column = reader_column_index(*reader, args->key);
    if (*column == (size_t)-1) fprintf(stderr, "Coluna '%s' não existe na base\n", args->key);
    return *column != (size_t)-1;
}

static bool save_built_index(const CLI_ARGS *args, TREE_KIND kind, TREE **tree,
                             uint64_t records, const TREE_STATS *stats,
                             double *save_ms) {
    INDEX_FILE index;
    double start = timer_now_ms();
    bool ok = index_file_create(&index, args->input, args->key, kind, *tree,
                                records, stats);
    *tree = NULL;
    if (ok) {
        ok = index_file_save(args->index_paths[0], &index);
        index_file_destroy(&index);
    }
    *save_ms = timer_now_ms() - start;
    return ok;
}

int app_run_index(const CLI_ARGS *args) {
    TREE_KIND kind = 0;
    READER *reader = NULL;
    TREE *tree = NULL;
    TREE_STATS stats = {0};
    INDEX_METRICS metrics = {0};
    bool ok = valid_index_args(args, &kind);
    bool height_valid = true;
    bool invalid_tree = !ok && args->tree_name != NULL && args->key != NULL &&
                       args->index_count == 1;
    size_t column = (size_t)-1;
    if (ok) ok = prepare_index(args, kind, &reader, &tree, &column);
    if (ok) ok = build_tree(args, reader, tree, column, &metrics);
    if (ok) {
        stats = tree_stats(tree);
        height_valid = stats.valid;
        if (!height_valid) {
            fprintf(stderr, "Falha ao calcular estatísticas da árvore\n");
            ok = false;
        } else {
            ok = save_built_index(args, kind, &tree, metrics.indexed_records,
                                  &stats, &metrics.save_ms);
        }
    }
    if (!ok) fprintf(stderr, "Falha ao executar indexação\n");
    if (reader != NULL) reader_close(&reader);
    if (tree != NULL) tree_destroy(&tree);
    print_index_metrics(ok, !invalid_tree, height_valid, kind, args->key,
                        &metrics, &stats);
    return ok ? 0 : 1;
}

