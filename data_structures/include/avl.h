#ifndef AVL_H
#define AVL_H
#include "tree.h"
typedef struct avl AVL;
/* Devolve uma AVL vazia ou NULL se não houver memória. */
AVL *avl_create(void);
/* Libera a árvore e define *avl como NULL; aceita avl ou *avl nulos. */
void avl_destroy(AVL **avl);
/* Insere o offset ou o acrescenta à chave existente; false indica argumento inválido ou falta de memória. */
bool avl_insert(AVL *avl, const char *key, uint64_t offset);
/* Devolve os offsets emprestados da árvore; false indica chave ausente ou argumentos inválidos. */
bool avl_find(const AVL *avl, const char *key, TREE_OFFSETS *result,
              uint64_t *comparisons);
/* Devolve as estatísticas atuais; uma árvore nula produz valores zero. */
TREE_STATS avl_stats(const AVL *avl);
/* Grava a topologia e os itens no arquivo; false indica argumentos inválidos ou falha de escrita. */
bool avl_write(FILE *file, const AVL *avl);
/* Reconstrói a AVL; o chamador passa a ser dono do resultado e recebe NULL em dados inválidos ou falta de memória. */
AVL *avl_read(FILE *file, uint64_t data_size, uint64_t *record_count);
#endif
