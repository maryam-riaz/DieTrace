/*
 * bench.h - pieces shared by the benchmarks (on top of timer.h).
 *
 *   ALIGNED_ALLOC / ALIGNED_FREE   page-aligned buffers on Windows and Linux
 *   rng_next()                     xorshift64 with a fixed seed, so every run builds the same chains
 *   shuffle(order, n)              Fisher-Yates shuffle of an index array
 *   cmp_double                     qsort comparator for the timing samples
 *   use_tsc, tsc_rate_ghz          timer choice: rdtscp (default) or wall clock (--timer wall)
 *   chase(start, hops)             follow a pointer chain; returns ns per hop
 *   link_cycle(nodes, n)           link node addresses into ONE cycle in the given order
 */
#ifndef DIETRACE_BENCH_H
#define DIETRACE_BENCH_H

#include <stdlib.h>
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
static inline uint64_t rng_next(void) {
    rng_state ^= rng_state << 13;
    rng_state ^= rng_state >> 7;
    rng_state ^= rng_state << 17;
    return rng_state;
}

static inline void shuffle(size_t *order, size_t n) {
    for (size_t i = n - 1; i > 0; i--) {
        size_t j = (size_t)(rng_next() % (i + 1));
        size_t t = order[i]; order[i] = order[j]; order[j] = t;
    }
}

static inline int cmp_double(const void *a, const void *b) {
    double x = *(const double *)a, y = *(const double *)b;
    return (x > y) - (x < y);
}

static int    use_tsc = 1;              /* rdtscp timing (default) or OS wall clock */
static double tsc_rate_ghz = 0.0;        /* TSC ticks per ns, set in main when use_tsc */

/* Follow the chain `hops` times; returns ns per hop. */
static inline double chase(void **start, long hops) {
    void **p = start;
    if (use_tsc) {
        uint64_t c0 = tsc_begin();
        for (long i = 0; i < hops; i++) p = (void **)*p;  /* each load depends on the previous one */
        DO_NOT_OPTIMIZE(p);                               /* the loop must finish before the end timestamp */
        uint64_t c1 = tsc_end();
        return (double)(c1 - c0) / tsc_rate_ghz / (double)hops;
    }
    double t0 = now_ns();
    for (long i = 0; i < hops; i++) p = (void **)*p;
    DO_NOT_OPTIMIZE(p);
    double t1 = now_ns();
    return (t1 - t0) / (double)hops;
}

/* nodes[k] -> nodes[k+1] -> ... -> nodes[0]: one cycle through all n addresses. Returns nodes[0]. */
static inline void **link_cycle(char **nodes, size_t n) {
    for (size_t k = 0; k < n; k++) *(void **)nodes[k] = nodes[(k + 1) % n];
    return (void **)nodes[0];
}

#endif
