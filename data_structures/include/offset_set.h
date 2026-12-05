#ifndef OFFSET_SET_H
#define OFFSET_SET_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint64_t *items;
    size_t count;
    size_t capacity;
} OFFSET_SET;

/* Acrescenta offset ao vetor possuído pelo set inicializado; false indica falha ao ampliar o vetor. */
bool offset_set_add(OFFSET_SET *set, uint64_t offset);
/* Ordena os offsets no próprio vetor e remove repetidos; não aloca memória. */
void offset_set_sort_unique(OFFSET_SET *set);
/* Libera o vetor e zera o conjunto; aceita NULL. */
void offset_set_destroy(OFFSET_SET *set);

#endif
