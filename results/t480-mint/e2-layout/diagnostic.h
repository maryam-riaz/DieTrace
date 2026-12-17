/* Linux-only checks shared by the two E2 layout controls. */
#include <stdio.h>
#include <sys/mman.h>
#include "common/bench.h"

#define LEN (2 * 1024 * 1024)

/* Check the mapping that contains the entire aligned pool. */
static int huge_kb(char *p) {
    FILE *f = fopen("/proc/self/smaps", "r");
    if (!f) return -1;
    char s[512];
    unsigned long a, b;
    int k = -1, inside = 0;
    while (fgets(s, sizeof s, f)) {
        if (sscanf(s, "%lx-%lx", &a, &b) == 2)
            inside = a <= (uintptr_t)p && (uintptr_t)p + LEN <= b;
        if (inside && sscanf(s, "AnonHugePages: %d kB", &k) == 1) break;
    }
    fclose(f);
    return k;
}
