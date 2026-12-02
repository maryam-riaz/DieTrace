/*
 * bench_line_size.c - Experiment E3: cache line size.
 *
 * Idea
 *   Three methods, each timed as a chain of dependent loads (each address is read from the previous
 *   node), so loads cannot overlap. pair and stride use one 128 MB buffer (far bigger than L3).
 *
 *   pair   The buffer is cut into 1 KB regions, visited in a random single cycle (defeats prefetchers).
 *          In each region the chain loads `base`, then `base + d`, then jumps to the next region.
 *          The first load misses to DRAM. The second is an L1 hit while d < line size (same line),
 *          and a second miss once d >= line size. Sweep d = 8 .. 512 B: the cost per load steps up
 *          at d = line size.
 *   stride The classic method: nodes `d` bytes apart, followed in address order. While d < line size,
 *          several loads share one miss, so the cost per load rises with d until d = line size.
 *          Sequential access is what hardware prefetchers detect, so this curve shows how much the
 *          prefetchers hide; compare it with `pair`. Sweep d = 8 .. 512 B. At d = 512 the chain still
 *          touches 16 MB of distinct lines, so it never fits in L3.
 *   split  Not affected by prefetchers. 32 slots of 512 B (16 KB, stays in L1), visited in a random
 *          cycle. The pointer in each slot sits at offset o. A load whose 8 bytes cross a line
 *          boundary (o mod line > line - 8) costs extra cycles, so sweeping o = 0 .. 252 in 4 B steps
 *          gives spikes that repeat every line size.
 *
 * Usage
 *   build/bench_line_size [--reps 7] [--pin 0] [--timer tsc|wall] [--out file.csv]
 *
 * Timing: rdtscp + lfence (default) or the OS wall clock (--timer wall) as a cross-check.
 * Output CSV columns: method, offset_bytes, ns_min, ns_median, cycles_min, ghz_local
 * (per load; offset_bytes = d for pair and stride, o for split; ghz_local = core clock measured
 * right after that data point)
 * Lines starting with '#' are metadata (read with pandas comment='#').
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "common/timer.h"

#if defined(_WIN32)
  #include <malloc.h>
  #define ALIGNED_ALLOC(al, sz) _aligned_malloc((sz), (al))
  #define ALIGNED_FREE(p)       _aligned_free(p)
#else
  #define ALIGNED_ALLOC(al, sz) aligned_alloc((al), (sz))
  #define ALIGNED_FREE(p)       free(p)
#endif

#define BUF_BYTES    ((size_t)128 << 20)  /* 128 MB: much bigger than any L3 we test */
#define REGION_BYTES ((size_t)1024)       /* pair method: one region per visit; holds d up to 512 */
#define SPLIT_SLOTS  32                   /* split method: 32 x 512 B = 16 KB, inside any L1d */
#define SLOT_BYTES   ((size_t)512)
#define HOPS         4000000L             /* loads per timing sample */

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

/* pair: regions in random cycle order; in each region base -> base+d -> next region's base. */
static void **build_pair_chain(char *buf, size_t d) {
    size_t regions = BUF_BYTES / REGION_BYTES;
    size_t *order = malloc(regions * sizeof *order);
    if (!order) { perror("malloc"); exit(1); }
    for (size_t i = 0; i < regions; i++) order[i] = i;
    for (size_t i = regions - 1; i > 0; i--) {             /* Fisher-Yates shuffle */
        size_t j = (size_t)(rng_next() % (i + 1));
        size_t t = order[i]; order[i] = order[j]; order[j] = t;
    }
    for (size_t k = 0; k < regions; k++) {
        char *base = buf + order[k] * REGION_BYTES;
        char *next = buf + order[(k + 1) % regions] * REGION_BYTES;
        *(void **)base = base + d;
        *(void **)(base + d) = next;
    }
    void **start = (void **)(buf + order[0] * REGION_BYTES);
    free(order);
    return start;
}

/* stride: nodes d bytes apart in address order, the last one pointing back to the first. */
static void **build_stride_chain(char *buf, size_t d) {
    size_t nodes = BUF_BYTES / d;
    for (size_t i = 0; i < nodes; i++)
        *(void **)(buf + i * d) = buf + ((i + 1) % nodes) * d;
    return (void **)buf;
}

/* split: slots in random cycle order; slot k's pointer sits at byte offset o (often unaligned). */
static void **build_split_chain(char *buf, size_t o) {
    size_t order[SPLIT_SLOTS];
    for (size_t i = 0; i < SPLIT_SLOTS; i++) order[i] = i;
    for (size_t i = SPLIT_SLOTS - 1; i > 0; i--) {
        size_t j = (size_t)(rng_next() % (i + 1));
        size_t t = order[i]; order[i] = order[j]; order[j] = t;
    }
    for (size_t k = 0; k < SPLIT_SLOTS; k++) {
        void *next = buf + order[(k + 1) % SPLIT_SLOTS] * SLOT_BYTES + o;
        memcpy(buf + order[k] * SLOT_BYTES + o, &next, sizeof next);   /* memcpy: unaligned store */
    }
    return (void **)(buf + order[0] * SLOT_BYTES + o);
}

static int    use_tsc = 1;              /* rdtscp timing (default) or OS wall clock */
static double tsc_rate_ghz = 0.0;        /* TSC ticks per ns, set in main when use_tsc */

/* Follow the chain `hops` times; returns ns per hop. */
static double chase(void **start, long hops) {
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

static void measure(FILE *out, const char *method, void **start, size_t d, int reps) {
    double samples[64];
    chase(start, HOPS / 4);                               /* warm-up: TLB, page tables, clock */
    for (int r = 0; r < reps; r++) samples[r] = chase(start, HOPS);
    qsort(samples, (size_t)reps, sizeof(double), cmp_double);
    double ghz_local = estimate_ghz_n(1000000L, 2);       /* core clock right now */
    fprintf(out, "%s,%zu,%.4f,%.4f,%.2f,%.3f\n", method, d, samples[0], samples[reps / 2],
            samples[0] * ghz_local, ghz_local);
    fflush(out);
}

int main(int argc, char **argv) {
    int reps = 7, pin = 0;
    const char *out_path = NULL;

    for (int i = 1; i < argc; i++) {
        if      (!strcmp(argv[i], "--reps") && i + 1 < argc) reps = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--pin")  && i + 1 < argc) pin = atoi(argv[++i]);
        else if (!strcmp(argv[i], "--out")  && i + 1 < argc) out_path = argv[++i];
        else if (!strcmp(argv[i], "--timer") && i + 1 < argc) {
            const char *t = argv[++i];
            if      (!strcmp(t, "tsc"))  use_tsc = 1;
            else if (!strcmp(t, "wall")) use_tsc = 0;
            else { fprintf(stderr, "--timer must be tsc or wall\n"); return 2; }
        }
        else { fprintf(stderr, "unknown/incomplete option: %s\n", argv[i]); return 2; }
    }
    if (reps < 1) reps = 1;
    if (reps > 64) reps = 64;

    int pinned = pin_to_cpu(pin);
    if (pinned != 0) fprintf(stderr, "warning: could not pin to CPU %d (results may be noisier)\n", pin);

    double ghz = estimate_ghz();
    if (use_tsc) tsc_rate_ghz = tsc_ghz();
    FILE *out = out_path ? fopen(out_path, "w") : stdout;
    if (!out) { perror("fopen"); return 1; }
    fprintf(out, "# bench=line_size buf_bytes=%zu region_bytes=%zu reps=%d pinned_cpu=%d pin_ok=%d timer=%s tsc_ghz=%.4f cpu_ghz_est=%.3f\n",
            BUF_BYTES, REGION_BYTES, reps, pin, pinned == 0, use_tsc ? "rdtscp+lfence" : "wall_clock", tsc_rate_ghz, ghz);
    fprintf(out, "method,offset_bytes,ns_min,ns_median,cycles_min,ghz_local\n");

    char *buf = ALIGNED_ALLOC(4096, BUF_BYTES);
    if (!buf) { fprintf(stderr, "cannot allocate %zu bytes\n", BUF_BYTES); return 1; }
    memset(buf, 1, BUF_BYTES);                            /* touch every page so the OS maps them now */

    for (size_t d = 8; d <= REGION_BYTES / 2; d *= 2)
        measure(out, "pair", build_pair_chain(buf, d), d, reps);
    for (size_t d = 8; d <= REGION_BYTES / 2; d *= 2)
        measure(out, "stride", build_stride_chain(buf, d), d, reps);
    for (size_t o = 0; o <= SLOT_BYTES / 2 - 4; o += 4)
        measure(out, "split", build_split_chain(buf, o), o, reps);

    ALIGNED_FREE(buf);
    if (out_path) fclose(out);
    return 0;
}
