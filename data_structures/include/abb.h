#ifndef ABB_H
#define ABB_H
#include "tree.h"
typedef struct abb ABB;
/* Devolve uma ABB vazia ou NULL se não houver memória. */
ABB *abb_create(void);
/* Libera a árvore e define *abb como NULL; aceita abb ou *abb nulos. */
void abb_destroy(ABB **abb);
/* Insere o offset ou o acrescenta à chave existente; false indica argumento inválido ou falta de memória. */
bool abb_insert(ABB *abb, const char *key, uint64_t offset);
/* Devolve os offsets emprestados da árvore; false indica chave ausente ou argumentos inválidos. */
bool abb_find(const ABB *abb, const char *key, TREE_OFFSETS *result,
              uint64_t *comparisons);
/* Devolve as estatísticas atuais; uma árvore nula produz valores zero. */
TREE_STATS abb_stats(const ABB *abb);
/* Grava a topologia e os itens no arquivo; false indica argumentos inválidos ou falha de escrita. */
bool abb_write(FILE *file, const ABB *abb);
/* Reconstrói a ABB; o chamador passa a ser dono do resultado e recebe NULL em dados inválidos ou falta de memória. */
ABB *abb_read(FILE *file, uint64_t data_size, uint64_t *record_count);
#endif
