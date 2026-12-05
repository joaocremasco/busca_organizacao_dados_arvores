#ifndef FETCH_H
#define FETCH_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/* Lê o registro no offset e define *length; pode realocar *buffer, cujo conteúdo não é NUL-terminado. O chamador mantém e libera o buffer mesmo em falha. False indica offset, CSV, I/O ou alocação inválidos. */
bool fetch_record(FILE *data, uint64_t offset, char **buffer,
                  size_t *capacity, size_t *length);

#endif
