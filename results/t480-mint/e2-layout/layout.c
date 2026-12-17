/* E2 control: alternate the layout of the same random chain within one huge page. */
#include <string.h>
#include "diagnostic.h"

int main(void) {
    if (pin_to_cpu(1)) return 1;
    tsc_rate_ghz = tsc_ghz();
    char *buf = aligned_alloc(LEN, LEN);
    if (!buf || madvise(buf, LEN, MADV_HUGEPAGE)) return 2;
    memset(buf, 1, LEN);
    if (huge_kb(buf) != 2048) return 3;
    uint64_t seed = rng_state;
    puts("pass,layout,kib,ghz,ns_min,ns_median,cycles_min");
    for (int pass = 0; pass < 4; pass++) {
        for (int kb = 64; kb <= 192; kb += 64) {
            for (int j = 0; j < 2; j++) {
                int balanced = j ^ (pass % 2);
                size_t n = kb * 16, order[3072];
                char *nodes[3072];
                for (size_t k = 0; k < n; k++) order[k] = k;
                rng_state = seed;
                shuffle(order, n);
                for (size_t k = 0; k < n; k++) {
                    size_t page = order[k] / 64;
                    /* Visit even chunks only, or alternate parity every eight chunks. */
                    size_t chunk = 2 * page + (balanced ? (page / 8) % 2 : 0);
                    nodes[k] = buf + 4096 * chunk + 64 * (order[k] % 64);
                }
                void **start = link_cycle(nodes, n);
                chase(start, 2 * n);
                double t[7];
                for (int k = 0; k < 7; k++) t[k] = chase(start, 1000000);
                qsort(t, 7, sizeof(double), cmp_double);
                double ghz = estimate_ghz_n(1000000L, 2);
                printf("%d,%s,%d,%.3f,%.4f,%.4f,%.2f\n", pass, balanced ? "balanced" : "even",
                       kb, ghz, t[0], t[3], t[0] * ghz);
            }
        }
    }
    if (huge_kb(buf) != 2048) return 4;
    free(buf);
    return 0;
}
