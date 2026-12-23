/*
 * timer.h - helpers shared by all DieTrace benchmarks (Intel x86-64, Windows and Linux).
 *
 *   now_ns()          monotonic wall-clock time in nanoseconds
 *   pin_to_cpu(n)     pin this thread to logical CPU n
 *   DO_NOT_OPTIMIZE   stop the compiler from deleting / hoisting a value
 *   estimate_ghz()    estimate the *actual* core clock with a 1-cycle dependent add chain
 *   estimate_ghz_n()  the same, quick version (used once per data point)
 *   tsc_begin/end()   rdtscp + lfence timestamps;  tsc_ghz()  TSC ticks per ns
 *
 * Supported compilers: GCC / Clang (including MinGW on Windows). MSVC is not supported.
 */
#ifndef DIETRACE_TIMER_H
#define DIETRACE_TIMER_H

#if !defined(__x86_64__)
  #error "DieTrace supports x86-64 only (see docs/decisions.md D8)"
#endif

/* On Linux, CPU_SET / sched_setaffinity need _GNU_SOURCE defined BEFORE any system header.
 * The Makefile passes -D_GNU_SOURCE; if you compile by hand, add that flag too. */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif

#include <stdint.h>
#include <stdio.h>
#include <x86intrin.h>

#if defined(_WIN32)
  #define WIN32_LEAN_AND_MEAN
  #include <windows.h>
  static inline double now_ns(void) {
      static LARGE_INTEGER f = {0};
      LARGE_INTEGER c;
      if (!f.QuadPart) QueryPerformanceFrequency(&f);
      QueryPerformanceCounter(&c);
      return (double)c.QuadPart * 1e9 / (double)f.QuadPart;
  }
  static inline int pin_to_cpu(int cpu) {
      /* a higher priority class also reduces interference from background processes */
      SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS);
      return SetThreadAffinityMask(GetCurrentThread(), (DWORD_PTR)1 << cpu) != 0 ? 0 : -1;
  }
#elif defined(__linux__)
  #include <time.h>
  #include <sched.h>
  static inline double now_ns(void) {
      struct timespec ts;
      clock_gettime(CLOCK_MONOTONIC, &ts);
      return (double)ts.tv_sec * 1e9 + (double)ts.tv_nsec;
  }
  static inline int pin_to_cpu(int cpu) {
      cpu_set_t set;
      CPU_ZERO(&set);
      CPU_SET(cpu, &set);
      return sched_setaffinity(0, sizeof(set), &set);
  }
#else
  #error "DieTrace supports Windows and Linux only (see docs/decisions.md D8)"
#endif

/* Force the compiler to treat v as used and modified (empty asm with a register constraint). */
#define DO_NOT_OPTIMIZE(v) __asm__ volatile("" : "+r"(v) : : "memory")

/*
 * Estimate the real core frequency in GHz.
 * A chain of dependent 1-cycle adds runs at exactly one add per cycle on modern x86 cores,
 * so (adds / elapsed ns) = cycles per ns = GHz. Needed because turbo / power saving means the
 * advertised frequency is not what the core ran at.
 *
 * The chain is UNROLLED (32 adds per loop pass). With one add per pass, the loop's own jump can
 * become the bottleneck: on Skylake-family cores a tiny loop that straddles a 32-byte code boundary
 * runs from the slow decoders (the "JCC erratum" fix), and the estimate came out about 25 percent
 * too low on one of our machines (docs/decisions.md D6).
 */
#define DIETRACE_ADD1  __asm__ volatile("add %1, %0" : "+r"(x) : "r"(y));
#define DIETRACE_ADD4  DIETRACE_ADD1 DIETRACE_ADD1 DIETRACE_ADD1 DIETRACE_ADD1
#define DIETRACE_ADD32 DIETRACE_ADD4 DIETRACE_ADD4 DIETRACE_ADD4 DIETRACE_ADD4 DIETRACE_ADD4 DIETRACE_ADD4 DIETRACE_ADD4 DIETRACE_ADD4

/* Quick estimate: `passes` loop passes of 32 dependent adds, repeated `reps` times, best run wins. */
static inline double estimate_ghz_n(long passes, int reps) {
    uint64_t x = 0, y = 1;
    DO_NOT_OPTIMIZE(y);           /* the compiler must not know y is 1 */
    double best = 0.0;
    for (int rep = 0; rep < reps; rep++) {
        double t0 = now_ns();
        for (long i = 0; i < passes; i++) {
            DIETRACE_ADD32
        }
        double t1 = now_ns();
        double ghz = (double)passes * 32.0 / (t1 - t0);
        if (ghz > best) best = ghz;   /* fastest run = least interference */
    }
    DO_NOT_OPTIMIZE(x);
    return best;
}

/* Careful estimate for the start of a run: spin ~300 ms first so an idle core has time to ramp its clock up. */
static inline double estimate_ghz(void) {
    uint64_t y = 0;
    double t0 = now_ns();
    while (now_ns() - t0 < 3e8) { y++; }
    DO_NOT_OPTIMIZE(y);
    return estimate_ghz_n(3000000L, 3);
}

/*
 * rdtscp-based timing, as described in the proposal.
 *
 *   t0 = tsc_begin();   ...code under test...   DO_NOT_OPTIMIZE(result);   t1 = tsc_end();
 *
 * lfence keeps earlier instructions from drifting into the timed region and later ones from
 * starting early; rdtscp waits for the timed instructions to finish before it reads the counter.
 * The TSC ticks at a CONSTANT rate that is not the core clock, so convert with tsc_ghz() to get ns,
 * and with estimate_ghz() (real core clock) to get core cycles. Call tsc_ghz() after pinning.
 */
static inline uint64_t tsc_begin(void) {
    _mm_lfence();
    uint64_t t = __rdtsc();
    _mm_lfence();
    return t;
}
static inline uint64_t tsc_end(void) {
    unsigned aux;
    uint64_t t = __rdtscp(&aux);
    _mm_lfence();
    return t;
}
/* TSC ticks per ns, measured against the OS clock over ~100 ms. */
static inline double tsc_ghz(void) {
    double t0 = now_ns();
    uint64_t c0 = tsc_begin();
    while (now_ns() - t0 < 1e8) { }
    uint64_t c1 = tsc_end();
    double t1 = now_ns();
    return (double)(c1 - c0) / (t1 - t0);
}

#endif /* DIETRACE_TIMER_H */
