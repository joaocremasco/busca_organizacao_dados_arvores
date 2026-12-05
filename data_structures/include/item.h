#ifndef ITEM_H
#define ITEM_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

typedef struct {
    char *key;
    uint64_t *offsets;
    size_t offset_count;
    size_t offset_capacity;
} ITEM;

/* Inicializa com uma cópia da chave e um offset; false indica argumento inválido ou falta de memória. */
bool item_init(ITEM *item, const char *key, uint64_t offset);
/* Acrescenta um offset; false indica item inválido ou falha de alocação. */
bool item_append(ITEM *item, uint64_t offset);
/* Libera chave e offsets pertencentes ao item e zera seus campos. */
void item_destroy(ITEM *item);
/* Serializa sem assumir propriedade do FILE; false indica item inválido ou falha de escrita. */
bool item_write(FILE *file, const ITEM *item);
/* Lê e aloca chave e offsets; false indica arquivo inválido/truncado ou falta de memória e deixa item vazio. */
bool item_read(FILE *file, ITEM *item, uint64_t data_size,
               uint64_t *record_count);

#endif
