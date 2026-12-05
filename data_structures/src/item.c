#include "item.h"
#include "util.h"

#include <stdlib.h>
#include <stdint.h>
#include <string.h>

#define MAX_ITEM_OFFSETS UINT64_C(10000000)
#define MAX_ITEM_KEY_BYTES 1048576U
#define SERIALIZED_OFFSET_BYTES 8U

bool item_init(ITEM *item, const char *key, uint64_t offset) {
    if (item == NULL || key == NULL) return false;
    memset(item, 0, sizeof(*item));
    item->key = str_dup(key);
    item->offsets = malloc(sizeof(*item->offsets));
    if (item->key == NULL || item->offsets == NULL) {
        item_destroy(item);
        return false;
    }
    item->offsets[0] = offset;
    item->offset_count = 1;
    item->offset_capacity = 1;
    return true;
}

bool item_append(ITEM *item, uint64_t offset) {
    if (item == NULL) return false;
    if (item->offset_count == item->offset_capacity) {
        size_t capacity = item->offset_capacity == 0 ? 4 : item->offset_capacity * 2;
        uint64_t *grown;
        if (capacity < item->offset_capacity) return false;
        grown = realloc(item->offsets, capacity * sizeof(*grown));
        if (grown == NULL) return false;
        item->offsets = grown;
        item->offset_capacity = capacity;
    }
    item->offsets[item->offset_count++] = offset;
    return true;
}

void item_destroy(ITEM *item) {
    if (item == NULL) return;
    free(item->key);
    free(item->offsets);
    memset(item, 0, sizeof(*item));
}

bool item_write(FILE *file, const ITEM *item) {
    uint64_t offset_count;
    if (file == NULL || item == NULL || item->key == NULL || item->offset_count == 0)
        return false;
    size_t length = strlen(item->key);
    if (length > UINT32_MAX || !size_to_u64(item->offset_count, &offset_count))
        return false;
    if (!write_u32(file, (uint32_t)length) || !write_u64(file, offset_count))
        return false;
    if (fwrite(item->key, 1, length, file) != length) return false;
    for (size_t i = 0; i < item->offset_count; i++) {
        if (!write_u64(file, item->offsets[i])) return false;
    }
    return true;
}

bool item_read(FILE *file, ITEM *item, uint64_t data_size,
               uint64_t *record_count) {
    if (file == NULL || item == NULL || record_count == NULL) return false;
    memset(item, 0, sizeof(*item));
    uint32_t key_length;
    if (!read_u32(file, &key_length) || key_length > MAX_ITEM_KEY_BYTES)
        return false;
    uint64_t offset_count;
    if (!read_u64(file, &offset_count) || offset_count == 0) return false;
    uint64_t remaining;
    if (offset_count > MAX_ITEM_OFFSETS ||
        !file_remaining(file, &remaining) || key_length > remaining) return false;
    remaining -= key_length;
    if (offset_count > remaining / SERIALIZED_OFFSET_BYTES ||
        offset_count > (uint64_t)(size_t)-1 / sizeof(*item->offsets))
        return false;
    item->key = malloc((size_t)key_length + 1);
    item->offsets = malloc((size_t)offset_count * sizeof(*item->offsets));
    if (item->key == NULL || item->offsets == NULL ||
        fread(item->key, 1, key_length, file) != key_length) {
        item_destroy(item);
        return false;
    }
    item->key[key_length] = '\0';
    size_t count = (size_t)offset_count;
    for (size_t i = 0; i < count; i++) {
        uint64_t offset;
        if (!read_u64(file, &offset) || offset >= data_size) {
            item_destroy(item);
            return false;
        }
        item->offsets[i] = offset;
    }
    if (*record_count > UINT64_MAX - offset_count) {
        item_destroy(item);
        return false;
    }
    item->offset_count = count;
    item->offset_capacity = count;
    *record_count += offset_count;
    return true;
}
