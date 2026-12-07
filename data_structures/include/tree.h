#ifndef TREE_H
#define TREE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

typedef enum { TREE_ABB = 1, TREE_AVL = 2, TREE_RB = 3 } TREE_KIND;
typedef struct tree TREE;

typedef struct {
    uint64_t distinct;
    uint64_t height;
    uint64_t comparisons;
    uint64_t rotations;
    uint64_t recolors;
    bool valid;
} TREE_STATS;

typedef struct {
    const uint64_t *items;
    size_t count;
} TREE_OFFSETS;

/* Cria a implementação indicada; o chamador é dono do resultado, ou recebe NULL se kind for inválido ou faltar memória. */
TREE *tree_create(TREE_KIND kind);
/* Destrói a árvore e define *tree como NULL; aceita tree ou *tree nulos. */
void tree_destroy(TREE **tree);
/* Insere a associação ou acrescenta um offset à chave; false indica argumentos inválidos ou falta de memória. */
bool tree_insert(TREE *tree, const char *key, uint64_t offset);
/* Devolve offsets emprestados, válidos até mutação ou destruição; false indica chave ausente ou argumentos inválidos. */
bool tree_find(const TREE *tree, const char *key, TREE_OFFSETS *result,
               uint64_t *comparisons);
/* Devolve estatísticas atuais; valid é false se a medição falhar ou a árvore for nula. */
TREE_STATS tree_stats(const TREE *tree);
/* Grava a topologia e os itens; false indica argumentos inválidos ou falha de escrita. */
bool tree_write(FILE *file, const TREE *tree);
/* Reconstrói a árvore; o chamador é dono do resultado, ou recebe NULL em dados inválidos ou falta de memória. */
TREE *tree_read(FILE *file, TREE_KIND kind, uint64_t data_size,
                uint64_t *record_count);

#endif
