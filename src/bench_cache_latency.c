/*
 * bench_cache_latency.c - Experiment E2: cache capacity and latency by pointer chasing.
 *
 * Idea
 *   Build a buffer of `stride`-byte nodes. Each node stores the address of the next node, and the
 *   nodes are linked in a RANDOM single cycle. Walking the cycle is a chain of dependent loads:
 *   the CPU cannot start load k+1 before load k finishes, and the random order defeats the hardware
 *   prefetcher. Time per hop = latency of whichever cache level the working set fits in.
 *   Sweep the working-set size: the curve is flat inside a cache level and jumps when the working
 *   set no longer fits. The jump positions are cache capacities, the plateau heights are latencies.
 *
 * Usage
 *   build/bench_cache_latency [--min-kb 4] [--max-kb 65536] [--per-doubling 4]
 *                             [--stride 64] [--reps 7] [--pin 0] [--timer tsc|wall] [--out file.csv]
 *
 * Timing: rdtscp + lfence (default on x86, as in the proposal) or the OS wall clock (--timer wall).
 * Output CSV columns: size_bytes, nodes, stride, ns_min, ns_median, cycles_min, ghz_local
 * (ghz_local = core clock measured right after that data point; cycles_min = ns_min x ghz_local)
 * Lines starting with '#' are metadata (read with pandas comment='#').
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "common/timer.h"

#if defined(_WIN32)
  #include <malloc.h>
  #define ALIGNED_ALLOC(al, sz) _aligned_malloc((sz), (al))
  #define ALIGNED_FREE(p)       _aligned_free(p)
#else
  #define ALIGNED_ALLOC(al, sz) aligned_alloc((al), (sz))
  #define ALIGNED_FREE(p)       free(p)
#endif

static uint64_t rng_state = 0x9E3779B97F4A7C15ULL;   /* fixed seed => reproducible runs */
static uint64_t rng_next(void) {
    rng_state ^= rng_state << 13;
    rng_state ^= rng_state >> 7;
    rng_state ^= rng_state << 17;
    return rng_state;
}

static int cmp_double(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

/* Link nodes (spaced `stride` bytes apart inside buf) into one random cycle. Returns the start node. */
static void **build_chain(char *buf, size_t nodes, size_t stride) {
    size_t *order = malloc(nodes * sizeof *order);
    if (!order) { perror("malloc"); exit(1); }
    for (size_t i = 0; i < nodes; i++) order[i] = i;
    for (size_t i = nodes - 1; i > 0; i--) {              /* Fisher-Yates shuffle */
        size_t j = (size_t)(rng_next() % (i + 1));
        size_t t = order[i]; order[i] = order[j]; order[j] = t;
    }
    for (size_t k = 0; k < nodes; k++) {                  /* order[k] -> order[k+1] gives ONE cycle */
        void **node = (void **)(buf + order[k] * stride);
        *node = buf + order[(k + 1) % nodes] * stride;
    }
    void **start = (void **)(buf + order[0] * stride);
    free(order);
    return start;
}

static int    use_tsc = CPUD_HAVE_TSC;   /* rdtscp timing (default on x86) or OS wall clock */
static double tsc_rate_ghz = 0.0;        /* TSC ticks per ns, set in main when use_tsc */

/* Follow the chain `hops` times; returns ns per hop. */
static double chase(void **start, long hops) {
    void **p = start;
    double ns;
#if CPUD_HAVE_TSC
    if (use_tsc) {
        uint64_t c0 = tsc_begin();
        for (long i = 0; i < hops; i++) p = (void **)*p;  /* each load depends on the previous one */
        DO_NOT_OPTIMIZE(p);                               /* the loop must finish before the end timestamp */
        uint64_t c1 = tsc_end();
        ns = (double)(c1 - c0) / tsc_rate_ghz;
        return ns / (double)hops;
    }
#endif
    double t0 = now_ns();
    for (long i = 0; i < hops; i++) p = (void **)*p;
    DO_NOT_OPTIMIZE(p);
    double t1 = now_ns();
    ns = t1 - t0;
    return ns / (double)hops;
}

int main(int argc, char **argv) {
    size_t min_kb = 4, max_kb = 65536, stride = 64;
    int per_doubling = 4, reps = 7, pin = 0;
    const char *out_path = NULL;

    for (int i = 1; i < argc; i++) {
        if      (!strcmp(argv[i], "--min-kb")       && i + 1 < argc) min_kb = strtoul(argv[++i], 0, 10);
        else if (!strcmp(argv[i], "--max-kb")       && i + 1 < argc) max_kb = strtoul(argv[++i], 0, 10);
        else if (!strcmp(argv[i], "--per-doubling") && i + 1 < argc) per_doubling = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--stride")       && i + 1 < argc) stride = strtoul(argv[++i], 0, 10);
        else if (!strcmp(argv[i], "--reps")         && i + 1 < argc) reps = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--pin")          && i + 1 < argc) pin = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--out")          && i + 1 < argc) out_path = argv[++i];
        else if (!strcmp(argv[i], "--timer")        && i + 1 < argc) {
            const char *t = argv[++i];
            if      (!strcmp(t, "tsc"))  use_tsc = CPUD_HAVE_TSC;
            else if (!strcmp(t, "wall")) use_tsc = 0;
            else { fprintf(stderr, "--timer must be tsc or wall\n"); return 2; }
        }
        else { fprintf(stderr, "unknown/incomplete option: %s\n", argv[i]); return 2; }
    }
    if (stride < sizeof(void *)) stride = sizeof(void *);
    if (reps > 64) reps = 64;

    int pinned = pin_to_cpu(pin);
    if (pinned != 0) fprintf(stderr, "warning: could not pin to CPU %d (results may be noisier)\n", pin);

    double ghz = estimate_ghz();                          /* real core clock (for converting ns to cycles) */
#if CPUD_HAVE_TSC
    if (use_tsc) tsc_rate_ghz = tsc_ghz();                /* constant TSC rate (for converting ticks to ns) */
#endif
    FILE *out = out_path ? fopen(out_path, "w") : stdout;
    if (!out) { perror("fopen"); return 1; }
    fprintf(out, "# bench=cache_latency stride=%zu reps=%d pinned_cpu=%d pin_ok=%d timer=%s tsc_ghz=%.4f cpu_ghz_est=%.3f\n",
            stride, reps, pin, pinned == 0, use_tsc ? "rdtscp+lfence" : "wall_clock", tsc_rate_ghz, ghz);
    fprintf(out, "size_bytes,nodes,stride,ns_min,ns_median,cycles_min,ghz_local\n");

    size_t max_bytes = max_kb * 1024;
    char *buf = ALIGNED_ALLOC(4096, max_bytes);           /* one buffer reused for every size */
    if (!buf) { fprintf(stderr, "cannot allocate %zu KB\n", max_kb); return 1; }
    memset(buf, 1, max_bytes);                            /* touch every page so the OS maps them now */

    double step = pow(2.0, 1.0 / per_doubling);
    for (double kb = (double)min_kb; kb <= (double)max_kb * 1.0001; kb *= step) {
        size_t size = (size_t)(kb * 1024.0);
        size_t nodes = size / stride;
        if (nodes < 2) continue;
        size = nodes * stride;

        void **start = build_chain(buf, nodes, stride);
        long hops = (long)(nodes * 4 > 20000000 ? nodes * 4 : 20000000);   /* >= ~20M hops per timing */
        chase(start, (long)nodes * 2);                    /* warm-up: load the whole working set once */

        double samples[64];
        for (int r = 0; r < reps; r++) samples[r] = chase(start, hops);
        qsort(samples, (size_t)reps, sizeof(double), cmp_double);

        double ghz_local = estimate_ghz_n(1000000L, 2);   /* core clock right now, so a clock change mid-run is visible */
        fprintf(out, "%zu,%zu,%zu,%.4f,%.4f,%.2f,%.3f\n", size, nodes, stride, samples[0], samples[reps / 2],
                samples[0] * ghz_local, ghz_local);       /* cycles = ns x local core GHz (0 if clock unknown) */
        fflush(out);
    }

    ALIGNED_FREE(buf);
    if (out_path) fclose(out);
    return 0;
}
