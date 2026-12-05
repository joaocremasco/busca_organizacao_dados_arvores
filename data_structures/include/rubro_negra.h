#ifndef RUBRO_NEGRA_H
#define RUBRO_NEGRA_H
#include "tree.h"
typedef struct rb_tree RB_TREE;
/* Devolve uma árvore vazia ou NULL se não houver memória. */
RB_TREE *rb_create(void);
/* Libera a árvore e define *tree como NULL; aceita tree ou *tree nulos. */
void rb_destroy(RB_TREE **tree);
/* Insere o offset ou o acrescenta à chave existente; false indica argumento inválido ou falta de memória. */
bool rb_insert(RB_TREE *tree, const char *key, uint64_t offset);
/* Devolve os offsets emprestados da árvore; false indica chave ausente ou argumentos inválidos. */
bool rb_find(const RB_TREE *tree, const char *key, TREE_OFFSETS *result,
             uint64_t *comparisons);
/* Devolve as estatísticas atuais; uma árvore nula produz valores zero. */
TREE_STATS rb_stats(const RB_TREE *tree);
/* Grava a topologia e os itens no arquivo; false indica argumentos inválidos ou falha de escrita. */
bool rb_write(FILE *file, const RB_TREE *tree);
/* Reconstrói a árvore; o chamador passa a ser dono do resultado e recebe NULL em dados inválidos ou falta de memória. */
RB_TREE *rb_read(FILE *file, uint64_t data_size, uint64_t *record_count);
#endif
