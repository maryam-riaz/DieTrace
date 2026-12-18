/*
 * pmc.c - Linux-only helper for the E7 hardware-counter cross-check (not an experiment).
 *
 * Works like `perf stat -I <ms> -e cycles,branches,branch-misses` for distributions that do not
 * package `perf` for their kernel: it opens the three counters with perf_event_open (user mode only,
 * the child process only), then starts the program.
 *
 * Usage
 *   build/pmc <interval_ms> <program> [args...]
 * Needs kernel.perf_event_paranoid <= 2. How it was used: results/v15-ubuntu/perf/README.md.
 * Output (stdout): time_s, cycles, branches, branch_misses, one line of deltas per interval.
 */
#include <inttypes.h>
#include <linux/perf_event.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static int open_counter(pid_t pid, uint64_t config) {
    struct perf_event_attr a;
    memset(&a, 0, sizeof a);
    a.size = sizeof a;
    a.type = PERF_TYPE_HARDWARE;
    a.config = config;
    a.disabled = 1;
    a.enable_on_exec = 1;
    a.exclude_kernel = 1;
    a.exclude_hv = 1;
    int fd = (int)syscall(SYS_perf_event_open, &a, pid, -1, -1, 0);
    if (fd < 0) { perror("perf_event_open"); exit(1); }
    return fd;
}

int main(int argc, char **argv) {
    if (argc < 3) { fprintf(stderr, "usage: %s <interval_ms> <program> [args...]\n", argv[0]); return 2; }
    long ms = atol(argv[1]);
    int go[2];
    if (pipe(go)) { perror("pipe"); return 1; }
    pid_t child = fork();
    if (child == 0) {
        char c; close(go[1]);
        if (read(go[0], &c, 1) != 1) _exit(1);   /* wait until the counters are attached */
        execvp(argv[2], argv + 2);
        perror("execvp"); _exit(127);
    }
    close(go[0]);
    const uint64_t cfg[3] = {PERF_COUNT_HW_CPU_CYCLES, PERF_COUNT_HW_BRANCH_INSTRUCTIONS, PERF_COUNT_HW_BRANCH_MISSES};
    int fd[3];
    for (int i = 0; i < 3; i++) fd[i] = open_counter(child, cfg[i]);
    if (write(go[1], "x", 1) != 1) return 1;
    close(go[1]);

    printf("time_s,cycles,branches,branch_misses\n");
    uint64_t prev[3] = {0, 0, 0};
    struct timespec t0, t, d = {ms / 1000, (ms % 1000) * 1000000L};
    clock_gettime(CLOCK_MONOTONIC, &t0);
    int status, done = 0;
    while (!done) {
        nanosleep(&d, NULL);
        done = waitpid(child, &status, WNOHANG) == child;
        uint64_t v[3];
        for (int i = 0; i < 3; i++) if (read(fd[i], &v[i], sizeof v[i]) != sizeof v[i]) v[i] = prev[i];
        clock_gettime(CLOCK_MONOTONIC, &t);
        printf("%.3f,%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n", (t.tv_sec - t0.tv_sec) + (t.tv_nsec - t0.tv_nsec) / 1e9,
               v[0] - prev[0], v[1] - prev[1], v[2] - prev[2]);
        memcpy(prev, v, sizeof prev);
    }
    return WIFEXITED(status) ? WEXITSTATUS(status) : 1;
}
