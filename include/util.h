#ifndef UTIL_H
#define UTIL_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

/* Devolve uma cópia alocada que pertence ao chamador, ou NULL para texto nulo ou falta de memória. */
char *str_dup(const char *text);
/* Grava o inteiro em little-endian; false indica falha de escrita. */
bool write_u32(FILE *file, uint32_t value);
/* Grava o inteiro em little-endian; false indica falha de escrita. */
bool write_u64(FILE *file, uint64_t value);
/* Lê o inteiro em little-endian e só altera *value em sucesso; false indica leitura incompleta. */
bool read_u32(FILE *file, uint32_t *value);
/* Lê o inteiro em little-endian e só altera *value em sucesso; false indica leitura incompleta. */
bool read_u64(FILE *file, uint64_t *value);
/* Devolve o tamanho em bytes e restaura a posição atual; false indica falha de posição ou argumentos inválidos. */
bool file_size(FILE *file, uint64_t *size);
/* Devolve os bytes restantes sem alterar a posição atual; false indica posição ou argumentos inválidos. */
bool file_remaining(FILE *file, uint64_t *remaining);
/* Converte uma contagem de memória; false indica ponteiro nulo ou valor acima de UINT64_MAX. */
bool size_to_u64(size_t value, uint64_t *converted);
/* Converte o offset se ele couber em long; false indica ponteiro nulo ou valor acima de LONG_MAX. */
bool offset_to_long(uint64_t offset, long *converted);
/* Posiciona o arquivo no offset absoluto; false indica offset acima de LONG_MAX ou falha de fseek. */
bool file_seek(FILE *file, uint64_t offset);

#endif
