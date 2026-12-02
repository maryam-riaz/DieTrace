/*
 * cpu_info.c - print the CPU's own description of its caches and TLBs (CPUID), for ground_truth.txt.
 *
 *   leaf 4    deterministic cache parameters: level, type, size, line size, ways, sets
 *   leaf 2    descriptor bytes; the TLB ones are decoded from the Intel SDM Vol. 2A, Table 3-12
 *             (the descriptors that Skylake-family CPUs report; any other byte is printed raw)
 *   leaf 0x18 deterministic address translation parameters, on CPUs that have it
 *
 * Usage: build/cpu_info      (the run scripts call it; no options)
 */
#include <stdio.h>
#include <cpuid.h>

#if !defined(__x86_64__)
  #error "CPU Detective supports x86-64 only (see docs/decisions.md D8)"
#endif

static const struct { unsigned char code; const char *text; } DESCRIPTORS[] = {
    {0x03, "data TLB, 4 KB pages, 4-way, 64 entries"},
    {0x63, "data TLB, 2 MB/4 MB pages, 4-way, 32 entries; plus 1 GB pages, 4-way, 4 entries"},
    {0x76, "instruction TLB, 2 MB/4 MB pages, fully associative, 8 entries"},
    {0xB5, "instruction TLB, 4 KB pages, 8-way, 64 entries"},
    {0xC3, "shared second-level TLB (STLB), 4 KB/2 MB pages, 6-way, 1536 entries; plus 1 GB pages, 4-way, 16 entries"},
    {0xF0, "64-byte prefetching"},
    {0xFF, "no cache descriptors here: see leaf 4"},
};

int main(void) {
    unsigned a, b, c, d;
    __cpuid(0, a, b, c, d);
    unsigned max_leaf = a;

    printf("## CPUID leaf 4 (caches)\n");
    for (unsigned i = 0; max_leaf >= 4; i++) {
        __cpuid_count(4, i, a, b, c, d);
        unsigned type = a & 0x1f;
        if (!type) break;
        unsigned ways = ((b >> 22) & 0x3ff) + 1, parts = ((b >> 12) & 0x3ff) + 1, line = (b & 0xfff) + 1, sets = c + 1;
        const char *tn = type == 1 ? "data" : type == 2 ? "instruction" : "unified";
        printf("L%u %s: %u KB, line %u B, %u ways, %u sets\n", (a >> 5) & 7, tn,
               ways * parts * line * sets / 1024, line, ways, sets);
    }

    printf("\n## CPUID leaf 2 (descriptors; TLBs decoded from Intel SDM Vol. 2A Table 3-12)\n");
    __cpuid(2, a, b, c, d);
    unsigned regs[4] = {a, b, c, d};
    for (int r = 0; r < 4; r++) {
        if (regs[r] >> 31) continue;                      /* bit 31 set: register holds no descriptors */
        for (int k = (r == 0); k < 4; k++) {              /* low byte of eax is a count, not a descriptor */
            unsigned char code = (regs[r] >> (8 * k)) & 0xff;
            if (!code) continue;
            const char *text = "not decoded here (see the SDM table)";
            for (size_t j = 0; j < sizeof DESCRIPTORS / sizeof DESCRIPTORS[0]; j++)
                if (DESCRIPTORS[j].code == code) text = DESCRIPTORS[j].text;
            printf("0x%02X: %s\n", code, text);
        }
    }

    if (max_leaf >= 0x18) {
        printf("\n## CPUID leaf 0x18 (address translation)\n");
        __cpuid_count(0x18, 0, a, b, c, d);
        unsigned subleaves = a;
        for (unsigned s = 0; s <= subleaves; s++) {
            __cpuid_count(0x18, s, a, b, c, d);
            unsigned type = d & 0x1f;
            if (!type) continue;
            const char *tn = type == 1 ? "data" : type == 2 ? "instruction" : type == 3 ? "unified" :
                             type == 4 ? "load-only" : "store-only";
            printf("level %u %s TLB, pages%s%s%s%s: %u ways x %u sets%s\n", (d >> 5) & 7, tn,
                   (b & 1) ? " 4K" : "", (b & 2) ? " 2M" : "", (b & 4) ? " 4M" : "", (b & 8) ? " 1G" : "",
                   (b >> 16) & 0xffff, c, ((d >> 8) & 1) ? " (fully associative)" : "");
        }
    }
    return 0;
}
