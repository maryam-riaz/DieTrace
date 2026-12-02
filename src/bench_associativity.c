/*
 * bench_associativity.c - Experiment E4: L1 data cache associativity (and number of sets).
 *
 * Idea
 *   A pointer chain through k addresses spaced `stride` bytes apart, visited in a random cycle.
 *   L1 picks the set from address bits just above the line offset, so addresses one set-span
 *   (sets x line size, 4 KB on the CPUs we test) apart all land in ONE set. While k <= ways they
 *   all stay in L1; at k = ways + 1 they keep evicting each other and every load goes to L2.
 *   With half that stride the addresses alternate between 2 sets, so the jump comes at 2 x ways;
 *   a quarter, 4 sets, 4 x ways. Sweep k = 1 .. 40 for strides 1, 2, 4 and 8 KB.
 *   The set index of L1 lies inside the 4 KB page offset, so virtual addresses decide it. L2 and L3
 *   use physical addresses (and L3 hashes them), so this test is limited to L1 (PLAN.md section 4).
 *
 * Usage
 *   build/bench_associativity [--reps 7] [--pin 0] [--timer tsc|wall] [--out file.csv]
 *
 * Timing: rdtscp + lfence (default) or the OS wall clock (--timer wall) as a cross-check.
 * Output CSV columns: stride_bytes, k, ns_min, ns_median, cycles_min, ghz_local
 * (per load; ghz_local = core clock measured right after that data point)
 * Lines starting with '#' are metadata (read with pandas comment='#').
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "common/bench.h"

#define MAX_K  40
#define HOPS   2000000L                   /* loads per timing sample */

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
    fprintf(out, "# bench=associativity reps=%d pinned_cpu=%d pin_ok=%d timer=%s tsc_ghz=%.4f cpu_ghz_est=%.3f\n",
            reps, pin, pinned == 0, use_tsc ? "rdtscp+lfence" : "wall_clock", tsc_rate_ghz, ghz);
    fprintf(out, "stride_bytes,k,ns_min,ns_median,cycles_min,ghz_local\n");

    size_t max_stride = 8192;
    char *buf = ALIGNED_ALLOC(4096, max_stride * MAX_K);
    if (!buf) { fprintf(stderr, "cannot allocate the buffer\n"); return 1; }
    memset(buf, 1, max_stride * MAX_K);                   /* touch every page so the OS maps them now */

    char *nodes[MAX_K];
    size_t order[MAX_K];
    for (size_t stride = 1024; stride <= max_stride; stride *= 2) {
        for (size_t k = 1; k <= MAX_K; k++) {
            for (size_t i = 0; i < k; i++) order[i] = i;
            shuffle(order, k);
            for (size_t i = 0; i < k; i++) nodes[i] = buf + order[i] * stride;
            void **start = link_cycle(nodes, k);

            double samples[64];
            chase(start, HOPS / 4);                       /* warm-up */
            for (int r = 0; r < reps; r++) samples[r] = chase(start, HOPS);
            qsort(samples, (size_t)reps, sizeof(double), cmp_double);
            double ghz_local = estimate_ghz_n(1000000L, 2);
            fprintf(out, "%zu,%zu,%.4f,%.4f,%.2f,%.3f\n", stride, k, samples[0], samples[reps / 2],
                    samples[0] * ghz_local, ghz_local);
            fflush(out);
        }
    }

    ALIGNED_FREE(buf);
    if (out_path) fclose(out);
    return 0;
}
