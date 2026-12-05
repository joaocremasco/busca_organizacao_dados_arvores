#include "tree.h"
#include "abb.h"
#include "avl.h"
#include "rubro_negra.h"

#include <stdlib.h>

typedef struct {
    void *(*create)(void);
    void (*destroy)(void *);
    bool (*insert)(void *, const char *, uint64_t);
    bool (*find)(const void *, const char *, TREE_OFFSETS *, uint64_t *);
    TREE_STATS (*stats)(const void *);
    bool (*write)(FILE *, const void *);
    void *(*read)(FILE *, uint64_t, uint64_t *);
} TREE_OPS;

struct tree {
    TREE_KIND kind;
    void *implementation;
};

static void *abb_create_op(void) { return abb_create(); }
static void abb_destroy_op(void *tree) {
    ABB *implementation = tree;
    abb_destroy(&implementation);
}
static bool abb_insert_op(void *tree, const char *key, uint64_t offset) {
    return abb_insert(tree, key, offset);
}
static bool abb_find_op(const void *tree, const char *key,
                        TREE_OFFSETS *result, uint64_t *comparisons) {
    return abb_find(tree, key, result, comparisons);
}
static TREE_STATS abb_stats_op(const void *tree) { return abb_stats(tree); }
static bool abb_write_op(FILE *file, const void *tree) {
    return abb_write(file, tree);
}
static void *abb_read_op(FILE *file, uint64_t data_size,
                         uint64_t *record_count) {
    return abb_read(file, data_size, record_count);
}

static void *avl_create_op(void) { return avl_create(); }
static void avl_destroy_op(void *tree) {
    AVL *implementation = tree;
    avl_destroy(&implementation);
}
static bool avl_insert_op(void *tree, const char *key, uint64_t offset) {
    return avl_insert(tree, key, offset);
}
static bool avl_find_op(const void *tree, const char *key,
                        TREE_OFFSETS *result, uint64_t *comparisons) {
    return avl_find(tree, key, result, comparisons);
}
static TREE_STATS avl_stats_op(const void *tree) { return avl_stats(tree); }
static bool avl_write_op(FILE *file, const void *tree) {
    return avl_write(file, tree);
}
static void *avl_read_op(FILE *file, uint64_t data_size,
                         uint64_t *record_count) {
    return avl_read(file, data_size, record_count);
}

static void *rb_create_op(void) { return rb_create(); }
static void rb_destroy_op(void *tree) {
    RB_TREE *implementation = tree;
    rb_destroy(&implementation);
}
static bool rb_insert_op(void *tree, const char *key, uint64_t offset) {
    return rb_insert(tree, key, offset);
}
static bool rb_find_op(const void *tree, const char *key,
                       TREE_OFFSETS *result, uint64_t *comparisons) {
    return rb_find(tree, key, result, comparisons);
}
static TREE_STATS rb_stats_op(const void *tree) { return rb_stats(tree); }
static bool rb_write_op(FILE *file, const void *tree) {
    return rb_write(file, tree);
}
static void *rb_read_op(FILE *file, uint64_t data_size,
                        uint64_t *record_count) {
    return rb_read(file, data_size, record_count);
}

static const TREE_OPS OPERATIONS[] = {
    {NULL, NULL, NULL, NULL, NULL, NULL, NULL},
    {abb_create_op, abb_destroy_op, abb_insert_op, abb_find_op,
     abb_stats_op, abb_write_op, abb_read_op},
    {avl_create_op, avl_destroy_op, avl_insert_op, avl_find_op,
     avl_stats_op, avl_write_op, avl_read_op},
    {rb_create_op, rb_destroy_op, rb_insert_op, rb_find_op,
     rb_stats_op, rb_write_op, rb_read_op}
};

static const TREE_OPS *operations_for(TREE_KIND kind) {
    if (kind < TREE_ABB || kind > TREE_RB) return NULL;
    return &OPERATIONS[kind];
}

TREE *tree_create(TREE_KIND kind) {
    const TREE_OPS *operations = operations_for(kind);
    TREE *tree;
    if (operations == NULL) return NULL;
    tree = calloc(1, sizeof(*tree));
    if (tree == NULL) return NULL;
    tree->implementation = operations->create();
    if (tree->implementation == NULL) {
        free(tree);
        return NULL;
    }
    tree->kind = kind;
    return tree;
}

void tree_destroy(TREE **tree) {
    const TREE_OPS *operations;
    if (tree == NULL || *tree == NULL) return;
    operations = operations_for((*tree)->kind);
    if (operations != NULL) operations->destroy((*tree)->implementation);
    free(*tree);
    *tree = NULL;
}

bool tree_insert(TREE *tree, const char *key, uint64_t offset) {
    const TREE_OPS *operations;
    if (tree == NULL) return false;
    operations = operations_for(tree->kind);
    return operations != NULL &&
           operations->insert(tree->implementation, key, offset);
}

bool tree_find(const TREE *tree, const char *key, TREE_OFFSETS *result,
               uint64_t *comparisons) {
    const TREE_OPS *operations;
    if (tree == NULL) return false;
    operations = operations_for(tree->kind);
    return operations != NULL &&
           operations->find(tree->implementation, key, result, comparisons);
}

TREE_STATS tree_stats(const TREE *tree) {
    TREE_STATS stats = {0};
    const TREE_OPS *operations;
    if (tree == NULL) return stats;
    operations = operations_for(tree->kind);
    return operations == NULL ? stats : operations->stats(tree->implementation);
}

bool tree_write(FILE *file, const TREE *tree) {
    const TREE_OPS *operations;
    if (file == NULL || tree == NULL) return false;
    operations = operations_for(tree->kind);
    return operations != NULL &&
           operations->write(file, tree->implementation);
}

TREE *tree_read(FILE *file, TREE_KIND kind, uint64_t data_size,
                uint64_t *record_count) {
    const TREE_OPS *operations = operations_for(kind);
    TREE *tree;
    if (file == NULL || record_count == NULL || operations == NULL) return NULL;
    tree = calloc(1, sizeof(*tree));
    if (tree == NULL) return NULL;
    tree->implementation = operations->read(file, data_size, record_count);
    if (tree->implementation == NULL) {
        free(tree);
        return NULL;
    }
    tree->kind = kind;
    return tree;
}
