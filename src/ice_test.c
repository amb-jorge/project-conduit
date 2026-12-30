/* ice_kernels.h against the calls written by ICE_CAP=<n>:  ice_test <ice_cap folder>   (exit code 1 = something differs) */
#include <windows.h>
#include <intrin.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdio.h>
typedef union { uint32_t _u32[4]; int32_t _s32[4]; float _f32[4]; uint8_t _u8[16]; } u128;
#include "ice_kernels.h"
int main(int argc, char** argv)
{
    _mm_setcsr(argc > 2 ? (unsigned)strtoul(argv[2], 0, 16) : 0xFFC0u | 0x8000u);   /* as the SPU threads: towards zero, no denormals */
    uint8_t *ls0 = _aligned_malloc(0x40000, 64), *ls = _aligned_malloc(0x40000, 64), *ref = _aligned_malloc(0x40000, 64); int bad = 0;
    for (int w = 0; w < 2; w++) {
        char p[300]; snprintf(p, sizeof p, "%s\\%s_*.bin", argv[1], w ? "xform" : "cull"); WIN32_FIND_DATAA fd; HANDLE h = FindFirstFileA(p, &fd); int n = 0, no = 0, diff = 0; double cyc = 0, items = 0;
        if (h != INVALID_HANDLE_VALUE) do {
            snprintf(p, sizeof p, "%s\\%s", argv[1], fd.cFileName); FILE* f = fopen(p, "rb"); __declspec(align(32)) u128 g[128], g2[128];
            fread(g, 1, 2048, f); fread(ls0, 1, 0x40000, f); fread(g2, 1, 2048, f); fread(ref, 1, 0x40000, f); fclose(f); n++;
            u128 end = { 0 }; int ok = 0; unsigned long long best = ~0ull;
            for (int r = 0; r < 9; r++) { memcpy(ls, ls0, 0x40000); const unsigned long long t = __rdtsc(); ok = w ? ice_xform_run(g, ls) : ice_cull_run(g, ls, &end); const unsigned long long d = __rdtsc() - t; if (d < best) best = d; }
            if (!ok) { no++; continue; }
            cyc += (double)best; items += w ? (0u - g[39]._u32[0]) / 16 : g[12]._u32[0];
            const char* why = w ? ice_xform_diff(g, ls, ref) : ice_cull_diff(g, ls, &end, ref, &g2[24]);
            if (why && diff++ < 8) printf("%s: %s\n", fd.cFileName, why);
        } while (FindNextFileA(h, &fd));
        printf("%s: %d calls, %d left to the lifted code, %d differ, %.1f cycles per %s\n", w ? "transform" : "culling", n, no, diff, items ? cyc / items : 0, w ? "vertex" : "triangle"); bad |= diff || !n;
    }
    printf("largest relative difference of a coordinate: %.2g\n", g_ice_worst); return bad;
}
