#ifndef CLI_H
#define CLI_H

#include "tree.h"

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    const char *mode;
    const char *reader;
    const char *input;
    const char *tree_name;
    const char *key;
    const char *query;
    const char *output;
    const char *index_path;
    char **index_paths;
    size_t index_count;
    uint64_t limit;
    int has_limit;
} CLI_ARGS;

/* Preenche args com referências a argv e aloca index_paths; false indica opções inválidas ou falta de memória. */
bool cli_parse(int argc, char **argv, CLI_ARGS *args);
/* Libera index_paths e zera args; aceita NULL. As strings apontadas por args não são liberadas. */
void cli_destroy(CLI_ARGS *args);
/* Imprime a sintaxe de uso em stderr; program é emprestado e NULL não é aceito. */
void cli_usage(const char *program);

#endif
