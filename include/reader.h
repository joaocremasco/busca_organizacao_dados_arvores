#ifndef READER_H
#define READER_H

#include <stddef.h>
#include <stdint.h>

typedef struct reader READER;
typedef enum { READER_ERROR = -1, READER_EOF = 0, READER_OK = 1 } READER_STATUS;

/* Abre e valida uma base NASA ou games; o chamador é dono do leitor, ou recebe NULL em caso de erro. */
READER *reader_open(const char *path, const char *reader_name);
/* Fecha e libera o leitor e define *reader como NULL; aceita ponteiro ou leitor nulos. */
void reader_close(READER **reader);
/* Ignora linhas vazias e devolve campos emprestados até a próxima chamada ou fechamento; EOF encerra e ERROR indica falha de leitura ou CSV inválido. */
READER_STATUS reader_next(READER *reader, char ***fields, size_t *field_count,
                          uint64_t *offset);
/* Devolve o índice da coluna ou SIZE_MAX se o nome não existir ou os argumentos forem inválidos. */
size_t reader_column_index(const READER *reader, const char *name);
/* Devolve a quantidade de colunas; um leitor nulo resulta em zero. */
size_t reader_column_count(const READER *reader);
/* Devolve o nome da coluna emprestado até reader_close, ou NULL para índice inválido. */
const char *reader_column_name(const READER *reader, size_t index);
/* Devolve o delimitador da base; para leitor nulo usa vírgula. */
char reader_delimiter(const READER *reader);
/* Devolve a mensagem interna emprestada até outro erro ou reader_close; leitor nulo retorna texto estático. */
const char *reader_error(const READER *reader);

#endif
