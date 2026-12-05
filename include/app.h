#ifndef APP_H
#define APP_H

#include "cli.h"

/* Devolve 0 ao concluir o modo indicado; args e suas strings continuam sob controle do chamador. */
int app_run(const CLI_ARGS *args);
/* Devolve 0 se a indexação concluir; args e seus dados são emprestados durante a chamada. */
int app_run_index(const CLI_ARGS *args);
/* Devolve 0 se a busca concluir; args e seus dados são emprestados durante a chamada. */
int app_run_search(const CLI_ARGS *args);

#endif
