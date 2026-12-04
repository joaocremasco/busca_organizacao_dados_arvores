#include "app.h"

#include <string.h>

int app_run(const CLI_ARGS *args) {
    if (strcmp(args->mode, "index") == 0) return app_run_index(args);
    return app_run_search(args);
}
