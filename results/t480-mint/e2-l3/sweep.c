/* E2 supplement on T480 Mint. Compare two page sizes at identical chain lengths. */
#define main original_e2_main
#include "bench_cache_latency.c"
#undef main
#include <sys/mman.h>

#define MIB (1024UL * 1024)
#define SIZE (16 * MIB)
#define HOPS (1L << 21)
#define REPS 7

/* Aligned pools with unmapped guard space, so each has its own smaps entry. */
static char *pool(int huge) {
    size_t len = SIZE + 4 * MIB;
    char *base = mmap(NULL, len, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (base == MAP_FAILED) return NULL;
    size_t offset = 2 * MIB - (uintptr_t)base % (2 * MIB);
    char *p = base + offset;
    if (mprotect(p, SIZE, PROT_READ | PROT_WRITE) ||
        madvise(p, SIZE, huge ? MADV_HUGEPAGE : MADV_NOHUGEPAGE)) return NULL;
    memset(p, 1, SIZE);
    return p;
}

static void verify(char *p, int huge) {
    FILE *f = fopen("/proc/self/smaps", "r");
    if (!f) { perror("smaps"); exit(2); }
    char line[512];
    unsigned long lo, hi;
    int inside = 0, kb = -1;
    while (fgets(line, sizeof line, f)) {
        if (sscanf(line, "%lx-%lx", &lo, &hi) == 2)
            inside = lo == (uintptr_t)p && hi - lo == SIZE;
        if (inside && sscanf(line, "AnonHugePages: %d kB", &kb) == 1) break;
    }
    fclose(f);
    if (kb != (huge ? 16384 : 0)) {
        fprintf(stderr, "Unexpected mapping for pool %d: %d KiB huge\n", huge, kb);
        exit(3);
    }
}

int main(int argc, char **argv) {
    if (argc != 2 || (strcmp(argv[1], "0") && strcmp(argv[1], "1"))) return 1;
    int reverse = atoi(argv[1]);
    if (pin_to_cpu(1)) return 2;
    double ghz = estimate_ghz();
    tsc_rate_ghz = tsc_ghz();
    char *buf[2];
    for (int i = 0; i < 2; i++) {
        int h = i ^ reverse;
        buf[h] = pool(h);
        if (!buf[h]) { perror("pool"); return 2; }
        verify(buf[h], h);
    }
    printf("# bench=e2_l3 stride=64 reps=%d hops=%ld per_doubling=12 pinned_cpu=1 pin_ok=1 "
           "timer=rdtscp+lfence tsc_ghz=%.4f cpu_ghz_est=%.3f reverse=%d\n", REPS, HOPS, tsc_rate_ghz, ghz, reverse);
    puts("point,page_kib,size_bytes,ns_min,ns_median,cycles_min,ghz_local");
    for (int point = 0; point <= 48; point++) {
        size_t nodes = (size_t)(MIB * exp2(point / 12.0)) / 64;
        uint64_t seed = rng_state;
        for (int j = 0; j < 2; j++) {
            int h = (point & 1) ^ j ^ reverse;
            verify(buf[h], h);
            rng_state = seed;
            void **start = build_chain(buf[h], nodes, 64);
            chase(start, 2 * nodes);
            double t[REPS];
            for (int r = 0; r < REPS; r++) t[r] = chase(start, HOPS);
            qsort(t, REPS, sizeof(double), cmp_double);
            double local = estimate_ghz_n(1000000L, 2);
            printf("%d,%d,%zu,%.4f,%.4f,%.2f,%.3f\n", point, h ? 2048 : 4, nodes * 64,
                   t[0], t[REPS / 2], t[0] * local, local);
            fflush(stdout);
        }
    }
    for (int i = 0; i < 2; i++) verify(buf[i], i);
    return 0;
}
