#ifndef INDEX_FILE_H
#define INDEX_FILE_H

#include "tree.h"

#include <stdbool.h>
#include <stdint.h>

typedef struct {
    char *key;
    char *base_name;
    TREE_KIND kind;
    TREE *tree;
    uint64_t data_size;
    uint64_t input_records;
    uint64_t checksum;
    uint64_t distinct_keys;
} INDEX_FILE;

/* Usa input, key e stats por empréstimo; index recebe cópias de key/base_name e assume tree. Em falha, libera tree e index. */
bool index_file_create(INDEX_FILE *index, const char *input, const char *key,
                       TREE_KIND kind, TREE *tree, uint64_t records,
                       const TREE_STATS *stats);
/* Persiste index em path; false indica falha ao abrir ou gravar o arquivo. Os argumentos são emprestados. */
bool index_file_save(const char *path, const INDEX_FILE *index);
/* Carrega para um destino vazio; em sucesso index passa a possuir árvore e strings, em falha fica vazio. */
bool index_file_load(const char *path, const char *input, INDEX_FILE *index);
/* Libera a árvore e as strings de index e o zera; aceita NULL. */
void index_file_destroy(INDEX_FILE *index);

#endif
