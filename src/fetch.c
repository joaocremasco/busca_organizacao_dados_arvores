#include "fetch.h"
#include "util.h"

#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

#define FETCH_INITIAL_BUFFER_CAPACITY 256U

static bool append_char(char **buffer, size_t *length, size_t *capacity, int ch) {
    char *grown;
    size_t next;
    if (*length + 1 >= *capacity) {
        next = *capacity == 0 ? FETCH_INITIAL_BUFFER_CAPACITY : *capacity * 2;
        if (next <= *capacity) return false;
        grown = realloc(*buffer, next);
        if (grown == NULL) return false;
        *buffer = grown;
        *capacity = next;
    }
    (*buffer)[(*length)++] = (char)ch;
    return true;
}

bool fetch_record(FILE *data, uint64_t offset, char **buffer,
                  size_t *capacity, size_t *length) {
    bool quoted = false;
    int ch;
    if (offset > (uint64_t)LONG_MAX) {
        fprintf(stderr, "Offset excede o limite LONG_MAX de fseek (%ld bytes)\n", LONG_MAX);
        return false;
    }
    if (!file_seek(data, offset)) {
        fprintf(stderr, "Falha ao posicionar a base no offset %llu\n",
                (unsigned long long)offset);
        return false;
    }
    *length = 0;
    while ((ch = fgetc(data)) != EOF) {
        if (!append_char(buffer, length, capacity, ch)) return false;
        if (ch == '"') {
            if (quoted) {
                int next = fgetc(data);
                if (next == '"') {
                    if (!append_char(buffer, length, capacity, next)) return false;
                } else {
                    quoted = false;
                    if (next != EOF) ungetc(next, data);
                }
            } else {
                quoted = true;
            }
        } else if (ch == '\n' && !quoted) {
            break;
        }
    }
    if (ferror(data) || quoted || *length == 0) return false;
    return true;
}
