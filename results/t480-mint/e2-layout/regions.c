/* E2 control: replay the same chain in eight regions, then in reverse region order. */
#define main original_e2_main
#include "bench_cache_latency.c"   /* reuse the exact static build_chain helper */
#undef main
#include "diagnostic.h"

int main(void) {
    if (pin_to_cpu(1)) return 1;
    tsc_rate_ghz = tsc_ghz();
    char *buf[2];
    for (int i = 0; i < 2; i++) {
        buf[i] = aligned_alloc(LEN, LEN);
        if (!buf[i] || madvise(buf[i], LEN, i ? MADV_HUGEPAGE : MADV_NOHUGEPAGE)) return 2;
        memset(buf[i], 1, LEN);
        fprintf(stderr, "pool %d before: AnonHugePages %d KiB\n", i, huge_kb(buf[i]));
    }
    puts("pass,pool,region,kib,ghz,ns_min,ns_median,cycles_min");
    uint64_t seed = rng_state;
    for (int pass = 0; pass < 2; pass++) {
        for (int j = 0; j < 8; j++) {
            for (int i = 0; i < 2; i++) {
                int r = pass ? 7 - j : j, pool = i ^ pass;
                for (int kb = 64; kb <= 192; kb += 64) {
                    rng_state = seed;
                    void **start = build_chain(buf[pool] + r * (LEN / 8), kb * 16, 64);
                    chase(start, kb * 32);
                    double t[7];
                    for (int k = 0; k < 7; k++) t[k] = chase(start, 500000);
                    qsort(t, 7, sizeof(double), cmp_double);
                    double ghz = estimate_ghz_n(1000000L, 2);
                    printf("%d,%d,%d,%d,%.3f,%.4f,%.4f,%.2f\n", pass, pool, r, kb, ghz, t[0], t[3], t[0] * ghz);
                }
            }
        }
    }
    for (int i = 0; i < 2; i++) {
        fprintf(stderr, "pool %d after: AnonHugePages %d KiB\n", i, huge_kb(buf[i]));
        free(buf[i]);
    }
    return 0;
}
