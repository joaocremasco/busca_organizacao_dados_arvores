#include "timer.h"

#include <time.h>

double timer_now_ms(void) {
    clock_t now = clock();
    if (now == (clock_t)-1) return 0.0;
    return (double)now * 1000.0 / (double)CLOCKS_PER_SEC;
}
