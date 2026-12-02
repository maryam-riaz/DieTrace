/*
 * bench_branch_history.c - Experiment E6: how long a branch pattern the predictor can learn
 * (and the data for E7, the misprediction penalty).
 *
 * Idea
 *   A loop runs one conditional branch per iteration (written in inline asm as test + jz, so the
 *   compiler cannot turn it into a branch-free conditional move). The branch follows a random
 *   taken / not-taken pattern of period P (fixed seed), repeated over and over. A predictor that
 *   can memorise P outcomes predicts every branch; once P is too long, about half of the branches
 *   mispredict. Sweep P = 1 .. 65536 and measure cycles per iteration.
 *     periodic  the P sweep. Short periods are learned, so their cost is the baseline cost of one
 *               correctly predicted iteration.
 *     random    a 1 Mi-entry random pattern (too long to learn): about 50 percent mispredicted, so
 *               misprediction penalty (E7) = 2 x (random - baseline) cycles.
 *   The pattern array is walked in order, so its loads hit the cache and are prefetched.
 *
 * Usage
 *   build/bench_branch_history [--reps 7] [--pin 0] [--timer tsc|wall] [--out file.csv]
 *
 * Timing: rdtscp + lfence (default) or the OS wall clock (--timer wall) as a cross-check.
 * Output CSV columns: pattern, period, ns_min, ns_median, cycles_min, ghz_local
 * (per iteration = per branch; period is 0 for random; ghz_local = core clock measured
 * right after that data point)
 * Lines starting with '#' are metadata (read with pandas comment='#').
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "common/timer.h"

#define MIN_LEN    ((size_t)1 << 16)   /* the pattern is repeated to fill at least this many entries */
#define RANDOM_LEN ((size_t)1 << 20)   /* random pattern: far longer than any history */
#define ITERS      (1L << 23)          /* branches per timing sample (about 8 million) */
#define MAX_PERIOD 65536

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

static int    use_tsc = 1;              /* rdtscp timing (default) or OS wall clock */
static double tsc_rate_ghz = 0.0;        /* TSC ticks per ns, set in main when use_tsc */

/* Run the branch over a[0..len) `passes` times; returns ns per branch. */
static double run(const unsigned char *a, size_t len, long passes) {
    unsigned long taken = 0;
    double t0 = 0.0;
    uint64_t c0 = 0;
    if (use_tsc) c0 = tsc_begin(); else t0 = now_ns();
    for (long p = 0; p < passes; p++) {
        for (size_t j = 0; j < len; j++) {
            unsigned long v = a[j];
            /* Both outcomes run exactly one taken jump (jz, or jmp after a not-taken jz), so a
               correctly predicted iteration costs the same whatever the pattern's mix of 0 and 1. */
            __asm__ volatile("test %1, %1\n\t"
                             "jz 1f\n\t"
                             "add $1, %0\n\t"
                             "jmp 2f\n"
                             "1:\n\t"
                             "add $2, %0\n"
                             "2:"
                             : "+r"(taken) : "r"(v) : "cc");
        }
    }
    DO_NOT_OPTIMIZE(taken);
    double ns = use_tsc ? (double)(tsc_end() - c0) / tsc_rate_ghz : now_ns() - t0;
    return ns / ((double)passes * (double)len);
}

static void measure(FILE *out, const char *pattern, size_t period, const unsigned char *a, size_t len, int reps) {
    long passes = ITERS / (long)len;
    if (passes < 1) passes = 1;
    double samples[64];
    run(a, len, passes);                                  /* warm-up: lets the predictor learn the pattern */
    for (int r = 0; r < reps; r++) samples[r] = run(a, len, passes);
    qsort(samples, (size_t)reps, sizeof(double), cmp_double);
    double ghz_local = estimate_ghz_n(1000000L, 2);       /* core clock right now */
    fprintf(out, "%s,%zu,%.4f,%.4f,%.3f,%.3f\n", pattern, period, samples[0], samples[reps / 2],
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
    fprintf(out, "# bench=branch_history iters=%ld reps=%d pinned_cpu=%d pin_ok=%d timer=%s tsc_ghz=%.4f cpu_ghz_est=%.3f\n",
            ITERS, reps, pin, pinned == 0, use_tsc ? "rdtscp+lfence" : "wall_clock", tsc_rate_ghz, ghz);
    fprintf(out, "pattern,period,ns_min,ns_median,cycles_min,ghz_local\n");

    unsigned char *a = malloc(RANDOM_LEN + MAX_PERIOD);
    if (!a) { fprintf(stderr, "cannot allocate the pattern\n"); return 1; }

    size_t last = 0;
    for (double pd = 1.0; pd <= MAX_PERIOD * 1.0001; pd *= pow(2.0, 0.25)) {
        size_t period = (size_t)(pd + 0.5);
        if (period == last) continue;                     /* small periods repeat after rounding */
        last = period;
        for (size_t j = 0; j < period; j++) a[j] = (unsigned char)(rng_next() & 1);
        size_t len = (MIN_LEN + period - 1) / period * period;   /* whole repeats of the pattern */
        for (size_t j = period; j < len; j++) a[j] = a[j - period];
        measure(out, "periodic", period, a, len, reps);
    }

    for (size_t j = 0; j < RANDOM_LEN; j++) a[j] = (unsigned char)(rng_next() & 1);
    measure(out, "random", 0, a, RANDOM_LEN, reps);

    free(a);
    if (out_path) fclose(out);
    return 0;
}
