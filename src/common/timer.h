/*
 * timer.h - small cross-platform helpers shared by all CPU Detective benchmarks.
 *
 *   now_ns()          monotonic wall-clock time in nanoseconds
 *   pin_to_cpu(n)     pin this thread to logical CPU n (Linux, Windows; no-op on macOS)
 *   DO_NOT_OPTIMIZE   stop the compiler from deleting / hoisting a value
 *   estimate_ghz()    estimate the *actual* core clock with a 1-cycle dependent add chain
 *
 * Supported compilers: GCC / Clang (including MinGW on Windows). MSVC is not supported.
 */
#ifndef CPUD_TIMER_H
#define CPUD_TIMER_H

/* On Linux, CPU_SET / sched_setaffinity need _GNU_SOURCE defined BEFORE any system header.
 * The Makefile passes -D_GNU_SOURCE; if you compile by hand, add that flag too. */
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif

#include <stdint.h>
#include <stdio.h>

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
#else
  #include <time.h>
  static inline double now_ns(void) {
      struct timespec ts;
      clock_gettime(CLOCK_MONOTONIC, &ts);
      return (double)ts.tv_sec * 1e9 + (double)ts.tv_nsec;
  }
  #if defined(__linux__)
    #include <sched.h>
    static inline int pin_to_cpu(int cpu) {
        cpu_set_t set;
        CPU_ZERO(&set);
        CPU_SET(cpu, &set);
        return sched_setaffinity(0, sizeof(set), &set);
    }
  #else
    /* macOS has no public thread-affinity API. Results are still usable; note it in machines/<name>.md */
    static inline int pin_to_cpu(int cpu) { (void)cpu; return -1; }
  #endif
#endif

/* Force the compiler to treat v as used and modified (empty asm with a register constraint). */
#define DO_NOT_OPTIMIZE(v) __asm__ volatile("" : "+r"(v) : : "memory")

/*
 * Estimate the real core frequency in GHz.
 * A chain of dependent 1-cycle adds runs at exactly one add per cycle on modern x86 / ARM cores,
 * so (adds / elapsed ns) = cycles per ns = GHz. Needed because turbo / power saving means the
 * advertised frequency is not what the core ran at. Returns 0.0 on unsupported architectures.
 */
static inline double estimate_ghz(void) {
#if defined(__x86_64__) || defined(__aarch64__)
    const long n = 200L * 1000 * 1000;
    uint64_t x = 0;
    double best = 0.0;
    for (int rep = 0; rep < 3; rep++) {
        double t0 = now_ns();
        for (long i = 0; i < n; i++) {
  #if defined(__x86_64__)
            __asm__ volatile("add $1, %0" : "+r"(x));
  #else
            __asm__ volatile("add %0, %0, #1" : "+r"(x));
  #endif
        }
        double t1 = now_ns();
        double ghz = (double)n / (t1 - t0);
        if (ghz > best) best = ghz;   /* fastest run = least interference */
    }
    return best;
#else
    return 0.0;
#endif
}

/*
 * rdtscp-based timing (x86 only), as described in the proposal.
 *
 *   t0 = tsc_begin();   ...code under test...   DO_NOT_OPTIMIZE(result);   t1 = tsc_end();
 *
 * lfence keeps earlier instructions from drifting into the timed region and later ones from
 * starting early; rdtscp waits for the timed instructions to finish before it reads the counter.
 * The TSC ticks at a CONSTANT rate that is not the core clock, so convert with tsc_ghz() to get ns,
 * and with estimate_ghz() (real core clock) to get core cycles. Call tsc_ghz() after pinning.
 */
#if defined(__x86_64__)
  #define CPUD_HAVE_TSC 1
  #include <x86intrin.h>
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
#else
  #define CPUD_HAVE_TSC 0
#endif

#endif /* CPUD_TIMER_H */
