#include "util.h"

#include <limits.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

char *str_dup(const char *text) {
    size_t length;
    char *copy;
    if (text == NULL) return NULL;
    length = strlen(text) + 1;
    copy = malloc(length);
    if (copy != NULL) memcpy(copy, text, length);
    return copy;
}

bool write_u32(FILE *file, uint32_t value) {
    unsigned char bytes[4];
    size_t i;
    for (i = 0; i < 4; i++)
        bytes[i] = (unsigned char)(value >> (8 * i));
    return fwrite(bytes, 1, 4, file) == 4;
}

bool write_u64(FILE *file, uint64_t value) {
    unsigned char bytes[8];
    size_t i;
    for (i = 0; i < 8; i++)
        bytes[i] = (unsigned char)(value >> (8 * i));
    return fwrite(bytes, 1, 8, file) == 8;
}

bool read_u32(FILE *file, uint32_t *value) {
    unsigned char bytes[4];
    size_t i;
    uint32_t result = 0;
    if (fread(bytes, 1, 4, file) != 4) return false;
    for (i = 0; i < 4; i++)
        result |= (uint32_t)bytes[i] << (8 * i);
    *value = result;
    return true;
}

bool read_u64(FILE *file, uint64_t *value) {
    unsigned char bytes[8];
    size_t i;
    uint64_t result = 0;
    if (fread(bytes, 1, 8, file) != 8) return false;
    for (i = 0; i < 8; i++)
        result |= (uint64_t)bytes[i] << (8 * i);
    *value = result;
    return true;
}

bool file_size(FILE *file, uint64_t *size) {
    long current;
    long end;
    if (file == NULL || size == NULL) return false;
    current = ftell(file);
    if (current < 0 || fseek(file, 0, SEEK_END) != 0) return false;
    end = ftell(file);
    if (end < 0 || fseek(file, current, SEEK_SET) != 0) return false;
    *size = (uint64_t)end;
    return true;
}

bool file_remaining(FILE *file, uint64_t *remaining) {
    long current;
    uint64_t size;
    if (file == NULL || remaining == NULL) return false;
    current = ftell(file);
    if (current < 0 || !file_size(file, &size) || size < (uint64_t)current)
        return false;
    *remaining = size - (uint64_t)current;
    return true;
}

bool size_to_u64(size_t value, uint64_t *converted) {
    if (converted == NULL) return false;
#if SIZE_MAX > UINT64_MAX
    if (value > (size_t)UINT64_MAX) return false;
#endif
    *converted = (uint64_t)value;
    return true;
}

bool offset_to_long(uint64_t offset, long *converted) {
    if (converted == NULL || offset > (uint64_t)LONG_MAX) return false;
    *converted = (long)offset;
    return true;
}

bool file_seek(FILE *file, uint64_t offset) {
    long position;
    if (file == NULL || !offset_to_long(offset, &position)) return false;
    return fseek(file, position, SEEK_SET) == 0;
}
