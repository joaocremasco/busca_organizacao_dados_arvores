#include "tree.h"
#include "offset_set.h"

#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#define KEY_COUNT 700
#define KEY_BUFFER_SIZE 32U
#define LARGE_OFFSET_COUNT UINT64_C(10000001)

static unsigned int next_random(unsigned int *state) {
    *state = *state * 1103515245U + 12345U;
    return *state;
}

static bool files_equal(FILE *left, FILE *right) {
    int a, b;
    rewind(left);
    rewind(right);
    do {
        a = fgetc(left);
        b = fgetc(right);
        if (a != b) return false;
    } while (a != EOF);
    return true;
}

static bool exercise_tree(TREE *tree, TREE_KIND kind, FILE *first, FILE *second,
                          TREE **copy) {
    size_t order[KEY_COUNT];
    unsigned int state = 271828U;
    size_t i;
    uint64_t records = 0;
    TREE_STATS stats;
    for (i = 0; i < KEY_COUNT; i++) order[i] = i;
    for (i = KEY_COUNT - 1; i > 0; i--) {
        size_t j = next_random(&state) % (i + 1);
        size_t temp = order[i];
        order[i] = order[j];
        order[j] = temp;
    }
    for (i = 0; i < KEY_COUNT; i++) {
        char key[KEY_BUFFER_SIZE];
        snprintf(key, sizeof(key), "key%05zu", order[i]);
        if (!tree_insert(tree, key, order[i] * 2) ||
            !tree_insert(tree, key, order[i] * 2 + 1)) return false;
    }
    stats = tree_stats(tree);
    if (!stats.valid || stats.distinct != KEY_COUNT || !tree_write(first, tree))
        return false;
    rewind(first);
    *copy = tree_read(first, kind, UINT64_MAX, &records);
    if (*copy == NULL || records != KEY_COUNT * 2) return false;
    if (!tree_write(second, *copy) || !files_equal(first, second)) return false;
    for (i = 0; i < KEY_COUNT; i++) {
        char key[KEY_BUFFER_SIZE];
        TREE_OFFSETS found;
        snprintf(key, sizeof(key), "key%05zu", i);
        if (!tree_find(*copy, key, &found, NULL) || found.count != 2 ||
            found.items[0] != i * 2 || found.items[1] != i * 2 + 1) {
            return false;
        }
    }
    return true;
}

static bool test_offset_set_capacity_overflow(void) {
    uint64_t placeholder = 0;
    size_t capacity = ((size_t)-1 / sizeof(uint64_t)) / 2 + 1;
    OFFSET_SET set = {&placeholder, capacity, capacity};
    return !offset_set_add(&set, UINT64_C(1)) &&
           set.items == &placeholder && set.count == capacity &&
           set.capacity == capacity;
}

static bool test_tree(TREE_KIND kind) {
    TREE *tree = tree_create(kind);
    TREE *copy = NULL;
    FILE *first = tmpfile();
    FILE *second = tmpfile();
    bool ok = tree != NULL && first != NULL && second != NULL;
    if (ok) ok = exercise_tree(tree, kind, first, second, &copy);
    tree_destroy(&tree);
    tree_destroy(&copy);
    if (first != NULL) fclose(first);
    if (second != NULL) fclose(second);
    return ok;
}

static bool test_large_offset_item(TREE_KIND kind) {
    TREE *tree = tree_create(kind);
    TREE *copy = NULL;
    FILE *file = tmpfile();
    uint64_t records = 0;
    TREE_OFFSETS found;
    uint64_t i;
    bool ok = tree != NULL && file != NULL;

    for (i = 0; ok && i < LARGE_OFFSET_COUNT; i++)
        ok = tree_insert(tree, "same-key", i);
    if (ok) ok = tree_write(file, tree);
    if (ok) {
        rewind(file);
        copy = tree_read(file, kind, UINT64_MAX, &records);
        ok = copy != NULL && records == LARGE_OFFSET_COUNT &&
             tree_stats(copy).distinct == 1 &&
             tree_find(copy, "same-key", &found, NULL) &&
             found.count == (size_t)LARGE_OFFSET_COUNT &&
             found.items[0] == 0 &&
             found.items[(size_t)LARGE_OFFSET_COUNT - 1] ==
                 LARGE_OFFSET_COUNT - 1;
    }

    tree_destroy(&tree);
    tree_destroy(&copy);
    if (file != NULL) fclose(file);
    return ok;
}

int main(void) {
    TREE_KIND kinds[] = {TREE_ABB, TREE_AVL, TREE_RB};
    size_t i;
    if (!test_offset_set_capacity_overflow()) {
        fputs("overflow de capacidade do conjunto de offsets não foi rejeitado\n", stderr);
        return 1;
    }
    for (i = 0; i < sizeof(kinds) / sizeof(kinds[0]); i++) {
        if (!test_tree(kinds[i])) {
            fprintf(stderr, "roundtrip falhou para árvore %u\n", (unsigned int)kinds[i]);
            return 1;
        }
    }
    for (i = 0; i < sizeof(kinds) / sizeof(kinds[0]); i++) {
        if (!test_large_offset_item(kinds[i])) {
            fprintf(stderr, "roundtrip com muitos offsets falhou para árvore %u\n",
                    (unsigned int)kinds[i]);
            return 1;
        }
    }
    puts("roundtrip: OK");
    return 0;
}
