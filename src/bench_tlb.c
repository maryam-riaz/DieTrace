/*
 * bench_tlb.c - Experiment E5: TLB reach (L1 dTLB and second-level STLB entries for 4 KB pages).
 *
 * Idea
 *   pages  A pointer chain with ONE node in each of n pages, pages visited in a random cycle. Each
 *          load needs a different page translation, so once n exceeds the number of TLB entries
 *          the loads also pay a TLB miss (a second-level TLB lookup, or a page walk).
 *          The node in page i is cache line (i + i / 64) mod 64 of that page. That spreads the nodes
 *          evenly over the 64 L1 sets, and also over L2 sets up to 1024 pages, even when the OS
 *          gives consecutive pages consecutive physical "colours" (Windows does: with offset
 *          (i mod 64) x 64 only 64 of the L2 sets were used and the data spilled to L3).
 *   lines  The control: the same number of cache lines, but packed next to each other (n x 64 bytes,
 *          a few pages), visited in a random cycle. Same data-cache behaviour, almost no TLB misses.
 *          A few packed pages can happen to share L2 sets (the OS picks the physical pages), so the
 *          control is measured in 4 regions of the buffer and the fastest is kept.
 *   pages minus lines = the cost of address translation. It steps up once n passes the L1 dTLB
 *   entries and again once it passes the STLB entries. Sweep n = 8 .. 16384 pages (64 MB).
 *   Large pages would hide the effect. Windows backs a normal allocation with 4 KB pages; on Linux
 *   the buffer is marked MADV_NOHUGEPAGE so transparent huge pages do not apply.
 *
 * Usage
 *   build/bench_tlb [--reps 7] [--pin 0] [--timer tsc|wall] [--out file.csv]
 *
 * Timing: rdtscp + lfence (default) or the OS wall clock (--timer wall) as a cross-check.
 * Output CSV columns: method, n, ns_min, ns_median, cycles_min, ghz_local
 * (per load; n = pages for `pages`, lines for `lines`; ghz_local = core clock measured right after
 * that data point)
 * Lines starting with '#' are metadata (read with pandas comment='#').
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "common/bench.h"
#if defined(__linux__)
  #include <sys/mman.h>
#endif

#define PAGE       ((size_t)4096)
#define LINE       ((size_t)64)
#define MAX_PAGES  ((size_t)16384)
#define HOPS       4000000L                 /* loads per timing sample */

#define REGIONS    4

/* Time a random cycle through nodes[0..n); min and median ns per load go to res[0], res[1]. */
static void time_cycle(char **nodes, size_t n, int reps, double res[2]) {
    size_t *order = malloc(n * sizeof *order);
    char **cyc = malloc(n * sizeof *cyc);
    if (!order || !cyc) { perror("malloc"); exit(1); }
    for (size_t i = 0; i < n; i++) order[i] = i;
    shuffle(order, n);
    for (size_t i = 0; i < n; i++) cyc[i] = nodes[order[i]];
    void **start = link_cycle(cyc, n);
    free(cyc);
    free(order);

    double samples[64];
    chase(start, HOPS / 4);                               /* warm-up */
    for (int r = 0; r < reps; r++) samples[r] = chase(start, HOPS);
    qsort(samples, (size_t)reps, sizeof(double), cmp_double);
    res[0] = samples[0];
    res[1] = samples[reps / 2];
}

static void print_row(FILE *out, const char *method, size_t n, const double res[2]) {
    double ghz_local = estimate_ghz_n(1000000L, 2);        /* core clock right now */
    fprintf(out, "%s,%zu,%.4f,%.4f,%.2f,%.3f\n", method, n, res[0], res[1], res[0] * ghz_local, ghz_local);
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
    fprintf(out, "# bench=tlb page_bytes=%zu reps=%d pinned_cpu=%d pin_ok=%d timer=%s tsc_ghz=%.4f cpu_ghz_est=%.3f\n",
            PAGE, reps, pin, pinned == 0, use_tsc ? "rdtscp+lfence" : "wall_clock", tsc_rate_ghz, ghz);
    fprintf(out, "method,n,ns_min,ns_median,cycles_min,ghz_local\n");

    char *buf = ALIGNED_ALLOC(PAGE, MAX_PAGES * PAGE);
    char **nodes = malloc(MAX_PAGES * sizeof *nodes);
    if (!buf || !nodes) { fprintf(stderr, "cannot allocate the buffer\n"); return 1; }
#if defined(__linux__)
    if (madvise(buf, MAX_PAGES * PAGE, MADV_NOHUGEPAGE) != 0) perror("madvise(MADV_NOHUGEPAGE)");
#endif
    memset(buf, 1, MAX_PAGES * PAGE);                     /* touch every page so the OS maps them now */

    size_t last = 0;
    for (double nd = 8.0; nd <= MAX_PAGES * 1.0001; nd *= pow(2.0, 0.25)) {
        size_t n = (size_t)(nd + 0.5);
        if (n == last) continue;
        last = n;
        for (size_t i = 0; i < n; i++) nodes[i] = buf + i * PAGE + ((i + i / 64) % (PAGE / LINE)) * LINE;
        double res[2], best[2] = {1e30, 1e30};
        time_cycle(nodes, n, reps, res);
        print_row(out, "pages", n, res);
        for (size_t r = 0; r < REGIONS; r++) {            /* control: keep the fastest of 4 regions */
            char *base = buf + r * (MAX_PAGES / REGIONS) * PAGE;
            for (size_t i = 0; i < n; i++) nodes[i] = base + i * LINE;
            time_cycle(nodes, n, reps, res);
            if (res[0] < best[0]) { best[0] = res[0]; best[1] = res[1]; }
        }
        print_row(out, "lines", n, best);
    }

    free(nodes);
    ALIGNED_FREE(buf);
    if (out_path) fclose(out);
    return 0;
}
