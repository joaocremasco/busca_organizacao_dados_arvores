#include "app.h"
#include "fetch.h"
#include "index_file.h"
#include "offset_set.h"
#include "query.h"
#include "timer.h"
#include "tree.h"
#include "util.h"

#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    INDEX_FILE *index;
    const QUERY *query;
    TREE_OFFSETS matches;
} QUERY_RESULT;

typedef struct {
    uint64_t comparisons;
    uint64_t matched;
    uint64_t output_records;
    double load_ms;
    double search_ms;
    double dedup_ms;
    double fetch_ms;
    double write_ms;
    double total_ms;
} SEARCH_METRICS;

typedef struct {
    INDEX_FILE *indices;
    size_t loaded;
    QUERY_LIST queries;
    QUERY_RESULT *results;
    OFFSET_SET offsets;
} SEARCH_DATA;

static INDEX_FILE *find_index(INDEX_FILE *indices, size_t count, const char *key) {
    size_t i;
    for (i = 0; i < count; i++) {
        if (strcmp(indices[i].key, key) == 0) return &indices[i];
    }
    return NULL;
}

static bool load_indices(const CLI_ARGS *args, INDEX_FILE *indices,
                         size_t *loaded, double *load_ms) {
    size_t i, j;
    double start = timer_now_ms();
    for (i = 0; i < args->index_count; i++) {
        if (!index_file_load(args->index_paths[i], args->input, &indices[i])) {
            *load_ms = timer_now_ms() - start;
            return false;
        }
        (*loaded)++;
        for (j = 0; j < i; j++) {
            if (strcmp(indices[i].key, indices[j].key) == 0) {
                fprintf(stderr, "Índices repetidos para a coluna '%s'\n", indices[i].key);
                *load_ms = timer_now_ms() - start;
                return false;
            }
        }
    }
    *load_ms = timer_now_ms() - start;
    return true;
}

static QUERY_RESULT *map_queries(const QUERY_LIST *queries, INDEX_FILE *indices,
                                 size_t index_count) {
    QUERY_RESULT *results;
    size_t i;
    results = calloc(queries->count, sizeof(*results));
    if (results == NULL && queries->count != 0) return NULL;
    for (i = 0; i < queries->count; i++) {
        results[i].index = find_index(indices, index_count, queries->items[i].column);
        results[i].query = &queries->items[i];
        if (results[i].index == NULL) {
            fprintf(stderr, "coluna '%s' não possui índice fornecido\n",
                    queries->items[i].column);
            free(results);
            return NULL;
        }
    }
    return results;
}

static void run_tree_search(QUERY_RESULT *queries, size_t count,
                            uint64_t *comparisons) {
    size_t i;
    for (i = 0; i < count; i++) {
        /* false significa chave ausente; os vetores de resultado ficam vazios. */
        tree_find(queries[i].index->tree, queries[i].query->key,
                  &queries[i].matches, comparisons);
    }
}

static double timed_tree_search(QUERY_RESULT *queries, size_t count,
                                uint64_t *comparisons) {
    double start = timer_now_ms();
    run_tree_search(queries, count, comparisons);
    return timer_now_ms() - start;
}

static bool merge_results(QUERY_RESULT *results, size_t count,
                          OFFSET_SET *offsets, uint64_t *matched) {
    size_t i;
    for (i = 0; i < count; i++) {
        uint64_t match_count;
        if (!size_to_u64(results[i].matches.count, &match_count) ||
            *matched > UINT64_MAX - match_count) {
            return false;
        }
        *matched += match_count;
        size_t j;
        /* Consultas diferentes podem apontar ao mesmo registro; a união é por offset. */
        for (j = 0; j < results[i].matches.count; j++) {
            if (!offset_set_add(offsets, results[i].matches.items[j])) {
                return false;
            }
        }
    }
    offset_set_sort_unique(offsets);
    return true;
}

static bool write_one_record(FILE *data, FILE *out, uint64_t offset,
                             char **buffer, size_t *capacity, size_t *length,
                             double *fetch_ms, double *write_ms) {
    double start = timer_now_ms();
    bool ok = fetch_record(data, offset, buffer, capacity, length);
    *fetch_ms += timer_now_ms() - start;
    if (!ok) return false;
    start = timer_now_ms();
    ok = fwrite(*buffer, 1, *length, out) == *length;
    *write_ms += timer_now_ms() - start;
    return ok;
}

static bool write_output(const char *input, const char *output,
                         OFFSET_SET *offsets, double *fetch_ms,
                         double *write_ms) {
    FILE *data;
    FILE *out;
    char *buffer = NULL;
    size_t capacity = 0, length = 0, i;
    bool ok;
    if (input == NULL || output == NULL) return false;
    data = fopen(input, "rb");
    out = fopen(output, "wb");
    ok = data != NULL && out != NULL;
    if (data == NULL) fprintf(stderr, "Não foi possível abrir a base '%s': %s\n", input, strerror(errno));
    if (out == NULL) fprintf(stderr, "Não foi possível criar a saída '%s': %s\n", output, strerror(errno));
    if (ok) ok = write_one_record(data, out, 0, &buffer, &capacity, &length,
                                  fetch_ms, write_ms);
    for (i = 0; ok && i < offsets->count; i++)
        ok = write_one_record(data, out, offsets->items[i], &buffer, &capacity,
                              &length, fetch_ms, write_ms);
    free(buffer);
    if (out != NULL) {
        double start = timer_now_ms();
        if (fflush(out) != 0) ok = false;
        *write_ms += timer_now_ms() - start;
        start = timer_now_ms();
        if (fclose(out) != 0) ok = false;
        *write_ms += timer_now_ms() - start;
    }
    if (data != NULL && fclose(data) != 0) ok = false;
    return ok;
}

static void destroy_indices(INDEX_FILE *indices, size_t count) {
    size_t i;
    for (i = 0; i < count; i++)
        index_file_destroy(&indices[i]);
    free(indices);
}

static void print_search_metrics(bool ok, size_t index_count, size_t query_count,
                                 const SEARCH_METRICS *metrics) {
    printf("STATUS=%s\nINDEX_COUNT=%llu\nQUERY_KEYS=%llu\n", ok ? "OK" : "ERROR",
           (unsigned long long)index_count, (unsigned long long)query_count);
    printf("SEARCH_COMPARISONS=%llu\nMATCHED_OFFSETS=%llu\nOUTPUT_RECORDS=%llu\n",
           (unsigned long long)metrics->comparisons,
           (unsigned long long)metrics->matched,
           (unsigned long long)metrics->output_records);
    printf("LOAD_INDEX_MS=%.3f\nSEARCH_MS=%.3f\nDEDUP_MS=%.3f\n",
           metrics->load_ms, metrics->search_ms, metrics->dedup_ms);
    printf("FETCH_MS=%.3f\nWRITE_MS=%.3f\nTOTAL_MS=%.3f\n",
           metrics->fetch_ms, metrics->write_ms, metrics->total_ms);
}

static bool prepare_search(const CLI_ARGS *args, SEARCH_DATA *data,
                           double *load_ms) {
    size_t bad_line = 0;
    if (args->index_count == 0 || args->query == NULL || args->output == NULL) {
        fprintf(stderr, "Busca exige --index, --query e --output\n");
        return false;
    }
    data->indices = calloc(args->index_count, sizeof(*data->indices));
    if (data->indices == NULL) return false;
    if (!load_indices(args, data->indices, &data->loaded, load_ms)) return false;
    if (!query_read_file(args->query, &data->queries, &bad_line)) {
        if (bad_line != 0)
            fprintf(stderr, "%s:%llu: formato inválido\n", args->query,
                    (unsigned long long)bad_line);
        else fprintf(stderr, "Não foi possível ler consultas '%s'\n", args->query);
        return false;
    }
    data->results = map_queries(&data->queries, data->indices, data->loaded);
    return data->results != NULL || data->queries.count == 0;
}

static bool execute_search(const CLI_ARGS *args, SEARCH_DATA *data,
                           SEARCH_METRICS *metrics) {
    metrics->search_ms = timed_tree_search(data->results, data->queries.count,
                                           &metrics->comparisons);
    double start = timer_now_ms();
    bool ok = merge_results(data->results, data->queries.count,
                            &data->offsets, &metrics->matched);
    metrics->dedup_ms = timer_now_ms() - start;
    if (!size_to_u64(data->offsets.count, &metrics->output_records)) ok = false;
    return ok && write_output(args->input, args->output, &data->offsets,
                              &metrics->fetch_ms, &metrics->write_ms);
}

static void search_data_destroy(SEARCH_DATA *data) {
    query_list_destroy(&data->queries);
    free(data->results);
    offset_set_destroy(&data->offsets);
    destroy_indices(data->indices, data->loaded);
}

int app_run_search(const CLI_ARGS *args) {
    double total_start;
    SEARCH_METRICS metrics = {0};
    SEARCH_DATA data = {0};
    if (args != NULL && args->input != NULL && args->query != NULL &&
        args->output != NULL && args->index_count != 0 &&
        strcmp(args->input, args->output) == 0) {
        fprintf(stderr, "Arquivo de saída não pode ser igual à base de entrada\n");
        print_search_metrics(false, args->index_count, 0, &metrics);
        return 1;
    }
    total_start = timer_now_ms();
    bool ok = prepare_search(args, &data, &metrics.load_ms);
    size_t query_count = data.queries.count;
    uint64_t index_count_metric = 0, query_count_metric = 0;
    if (ok) ok = execute_search(args, &data, &metrics);
    if (!size_to_u64(data.loaded, &index_count_metric) ||
        !size_to_u64(query_count, &query_count_metric)) ok = false;
    if (!ok) fprintf(stderr, "Falha ao executar a busca\n");
    search_data_destroy(&data);
    metrics.total_ms = timer_now_ms() - total_start;
    print_search_metrics(ok, index_count_metric, query_count_metric, &metrics);
    return ok ? 0 : 1;
}

