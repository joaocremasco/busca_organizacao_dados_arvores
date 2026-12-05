#ifndef QUERY_H
#define QUERY_H

#include <stdbool.h>
#include <stddef.h>

typedef struct {
    char *column;
    char *key;
} QUERY;

typedef struct {
    QUERY *items;
    size_t count;
    size_t capacity;
} QUERY_LIST;

/* Acrescenta consultas alocadas à lista inicializada; em falha, entradas parciais seguem pertencendo a queries. bad_line recebe a linha malformada. False indica arquivo, I/O, sintaxe ou memória inválidos. */
bool query_read_file(const char *path, QUERY_LIST *queries, size_t *bad_line);
/* Libera colunas, chaves e vetor da lista e a zera; aceita NULL. */
void query_list_destroy(QUERY_LIST *queries);

#endif
