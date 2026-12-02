/*
 * bench_prefetch.c - Experiment E8: what the hardware prefetchers hide.
 *
 * Idea
 *   One pointer chain over a 64 MB buffer (far bigger than L3) with ONE node per 64 B line, so every
 *   load needs a new line. The loads depend on each other, so the CPU cannot overlap them itself:
 *   a load is fast only if a hardware prefetcher fetched its line in advance. The same lines are
 *   chained in different orders:
 *     stride  ascending, d = 64 B .. 8 KB apart (all lines visited: first 0, d, 2d, ..., then 64, d + 64, ...)
 *     down    descending, 64 B apart
 *     random  a random single cycle: nothing to predict, so this is the full memory latency
 *   1 - cost / random cost = the share of the memory latency the prefetchers hide. Intel's L2
 *   streamer does not cross 4 KB page boundaries, so strides of 4 KB and more are expected to get
 *   no help.
 *
 * Usage
 *   build/bench_prefetch [--reps 7] [--pin 0] [--timer tsc|wall] [--out file.csv]
 *
 * Timing: rdtscp + lfence (default) or the OS wall clock (--timer wall) as a cross-check.
 * Output CSV columns: pattern, stride_bytes, ns_min, ns_median, cycles_min, ghz_local
 * (per load; stride_bytes is 64 for down and 0 for random; ghz_local = core clock measured right
 * after that data point)
 * Lines starting with '#' are metadata (read with pandas comment='#').
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "common/bench.h"

#define BUF_BYTES ((size_t)64 << 20)
#define LINE      ((size_t)64)
#define LINES     (BUF_BYTES / LINE)
#define HOPS      4000000L                /* loads per timing sample */

static void measure(FILE *out, const char *pattern, size_t stride, char *buf, const size_t *order, int reps) {
    for (size_t k = 0; k < LINES; k++)
        *(void **)(buf + order[k] * LINE) = buf + order[(k + 1) % LINES] * LINE;
    void **start = (void **)(buf + order[0] * LINE);
    double samples[64];
    chase(start, HOPS / 4);                               /* warm-up */
    for (int r = 0; r < reps; r++) samples[r] = chase(start, HOPS);
    qsort(samples, (size_t)reps, sizeof(double), cmp_double);
    double ghz_local = estimate_ghz_n(1000000L, 2);
    fprintf(out, "%s,%zu,%.4f,%.4f,%.2f,%.3f\n", pattern, stride, samples[0], samples[reps / 2],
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
    fprintf(out, "# bench=prefetch buf_bytes=%zu reps=%d pinned_cpu=%d pin_ok=%d timer=%s tsc_ghz=%.4f cpu_ghz_est=%.3f\n",
            BUF_BYTES, reps, pin, pinned == 0, use_tsc ? "rdtscp+lfence" : "wall_clock", tsc_rate_ghz, ghz);
    fprintf(out, "pattern,stride_bytes,ns_min,ns_median,cycles_min,ghz_local\n");

    char *buf = ALIGNED_ALLOC(4096, BUF_BYTES);
    size_t *order = malloc(LINES * sizeof *order);
    if (!buf || !order) { fprintf(stderr, "cannot allocate the buffer\n"); return 1; }
    memset(buf, 1, BUF_BYTES);                            /* touch every page so the OS maps them now */

    for (size_t s = 1; s <= 128; s *= 2) {                /* s lines apart: 64 B .. 8 KB */
        size_t k = 0;
        for (size_t off = 0; off < s; off++)
            for (size_t j = off; j < LINES; j += s) order[k++] = j;
        measure(out, "stride", s * LINE, buf, order, reps);
    }
    for (size_t k = 0; k < LINES; k++) order[k] = LINES - 1 - k;
    measure(out, "down", LINE, buf, order, reps);
    for (size_t k = 0; k < LINES; k++) order[k] = k;
    shuffle(order, LINES);
    measure(out, "random", 0, buf, order, reps);

    free(order);
    ALIGNED_FREE(buf);
    if (out_path) fclose(out);
    return 0;
}
