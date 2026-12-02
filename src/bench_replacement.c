/*
 * bench_replacement.c - Experiment E9: L1 data cache replacement policy.
 *
 * Idea
 *   All lines used here are 4 KB apart, so they fall into ONE L1 set (the L1 set index lies inside
 *   the 4 KB page offset; E4 measures this set span). The benchmark replays fixed access sequences
 *   over those lines, over and over, as a chain of dependent loads, and measures cycles per load:
 *   about the L1 latency when a load hits, about the L2 latency when it misses. Each policy (true
 *   LRU, tree pseudo-LRU, random) misses a different share of each sequence; analysis/infer.py
 *   simulates every sequence under every policy (sim/cache_sim.py) and picks the policy whose
 *   predicted miss rates explain the measured costs best.
 *   A line holds 8 pointer slots, so a line can appear at most 8 times per repeat of a sequence:
 *   its k-th appearance uses slot k.
 *
 *   Sequences (W = ways, found first by the cyclic ones, as in E4):
 *     cyclic       0 1 .. n-1, n = 1 .. 24: hits while n <= W; LRU and PLRU then miss every load,
 *                  random replacement keeps some lines
 *     hot          per round: lines 0 .. h-1, then one line from a pool of c cold lines;
 *                  h = W-3 .. W-1, c = 2, 4, 8
 *     retouch      per round: fill the set (0 .. W-1), touch the first t lines again, then one new
 *                  line from a pool of c; t = 1, 2, 3, W/2, 3W/4; c = 2, 4. Separates LRU from PLRU.
 *     retouchlast  the same, re-touching the last t lines filled; t = 1, 2, 3; c = 2, 4
 *
 * Usage
 *   build/bench_replacement [--reps 7] [--pin 0] [--timer tsc|wall] [--out file.csv]
 *
 * Timing: rdtscp + lfence (default) or the OS wall clock (--timer wall) as a cross-check.
 * Output CSV columns: kind, lines, period, sequence, ns_min, ns_median, cycles_min, ghz_local
 * (per load; sequence = the line numbers of one repeat, space separated; ghz_local = core clock
 * measured right after that data point). The metadata line records the ways found.
 * Lines starting with '#' are metadata (read with pandas comment='#').
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "common/bench.h"

#define SPAN      ((size_t)4096)          /* addresses this far apart share an L1 set */
#define MAX_LINES 24
#define MAX_SEQ   256
#define SLOTS     8                       /* 8-byte pointer slots in a 64 B line */
#define HOPS      2000000L                /* loads per timing sample */

typedef struct { double ns_min, ns_median, ghz_local; int lines; } result;

static char *buf;
static int reps = 7;
static FILE *out;

/* Time the sequence seq[0..len), repeated as one pointer cycle. */
static result time_seq(const int *seq, int len) {
    int used[MAX_LINES] = {0}, lines = 0;
    char *node[MAX_SEQ];
    for (int i = 0; i < len; i++) {
        int id = seq[i];
        if (id >= MAX_LINES || used[id] >= SLOTS) { fprintf(stderr, "sequence breaks the slot limit\n"); exit(1); }
        node[i] = buf + (size_t)id * SPAN + (size_t)used[id]++ * sizeof(void *);
        if (id + 1 > lines) lines = id + 1;
    }
    for (int i = 0; i < len; i++) *(void **)node[i] = node[(i + 1) % len];

    double samples[64];
    chase((void **)node[0], HOPS / 4);                    /* warm-up: the set reaches its steady state */
    for (int r = 0; r < reps; r++) samples[r] = chase((void **)node[0], HOPS);
    qsort(samples, (size_t)reps, sizeof(double), cmp_double);
    result res = {samples[0], samples[reps / 2], estimate_ghz_n(1000000L, 2), lines};
    return res;
}

static void print_row(const char *kind, const int *seq, int len, result res) {
    fprintf(out, "%s,%d,%d,", kind, res.lines, len);
    for (int i = 0; i < len; i++) fprintf(out, i ? " %d" : "%d", seq[i]);
    fprintf(out, ",%.4f,%.4f,%.2f,%.3f\n", res.ns_min, res.ns_median, res.ns_min * res.ghz_local, res.ghz_local);
    fflush(out);
}

/* `pool` rounds of: lines 0..fill-1, the first t_first lines again, the last t_last lines again,
   then line fill + round (one line from a pool of `pool` lines). Returns the length. */
static int build_rounds(int *seq, int fill, int t_first, int t_last, int pool) {
    int len = 0;
    for (int r = 0; r < pool; r++) {
        for (int i = 0; i < fill; i++) seq[len++] = i;
        for (int i = 0; i < t_first; i++) seq[len++] = i;
        for (int i = fill - t_last; i < fill; i++) seq[len++] = i;
        seq[len++] = fill + r;
    }
    return len;
}

int main(int argc, char **argv) {
    int pin = 0;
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

    buf = ALIGNED_ALLOC(SPAN, SPAN * MAX_LINES);
    if (!buf) { fprintf(stderr, "cannot allocate the buffer\n"); return 1; }
    memset(buf, 1, SPAN * MAX_LINES);                     /* touch every page so the OS maps them now */

    /* The metadata line records the ways, so the cyclic sequences (which find them) are printed later. */
    int seq[MAX_SEQ];
    result cyc[MAX_LINES + 1];
    for (int n = 1; n <= MAX_LINES; n++) {
        for (int i = 0; i < n; i++) seq[i] = i;
        cyc[n] = time_seq(seq, n);
    }
    double base = (cyc[1].ns_min + cyc[2].ns_min + cyc[3].ns_min + cyc[4].ns_min) / 4.0;
    int ways = 0;
    for (int n = 5; n <= MAX_LINES && !ways; n++)
        if (cyc[n].ns_min > 1.3 * base) ways = n - 1;
    if (ways < 4 || ways > MAX_LINES - 8) { fprintf(stderr, "could not find the number of ways (got %d)\n", ways); return 1; }

    out = out_path ? fopen(out_path, "w") : stdout;
    if (!out) { perror("fopen"); return 1; }
    fprintf(out, "# bench=replacement ways=%d set_span=%zu reps=%d pinned_cpu=%d pin_ok=%d timer=%s tsc_ghz=%.4f cpu_ghz_est=%.3f\n",
            ways, SPAN, reps, pin, pinned == 0, use_tsc ? "rdtscp+lfence" : "wall_clock", tsc_rate_ghz, ghz);
    fprintf(out, "kind,lines,period,sequence,ns_min,ns_median,cycles_min,ghz_local\n");
    for (int n = 1; n <= MAX_LINES; n++) {
        for (int i = 0; i < n; i++) seq[i] = i;
        print_row("cyclic", seq, n, cyc[n]);
    }

    int pools[] = {2, 4, 8};
    for (int h = ways - 3; h <= ways - 1; h++)
        for (int p = 0; p < 3; p++) {
            int len = build_rounds(seq, h, 0, 0, pools[p]);
            print_row("hot", seq, len, time_seq(seq, len));
        }
    int t_first[] = {1, 2, 3, ways / 2, 3 * ways / 4};
    for (int k = 0; k < 5; k++)
        for (int c = 2; c <= 4; c += 2) {
            int len = build_rounds(seq, ways, t_first[k], 0, c);
            print_row("retouch", seq, len, time_seq(seq, len));
        }
    for (int t = 1; t <= 3; t++)
        for (int c = 2; c <= 4; c += 2) {
            int len = build_rounds(seq, ways, 0, t, c);
            print_row("retouchlast", seq, len, time_seq(seq, len));
        }

    ALIGNED_FREE(buf);
    if (out_path) fclose(out);
    return 0;
}
