/* ice_skin.h and the other whole functions of the mesh job against recorded calls (g_ice_cap):  ice_fn_test <ice_cap folder>  */
#include <windows.h>
#include <intrin.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdio.h>
#include <malloc.h>
typedef union { uint32_t _u32[4]; int32_t _s32[4]; float _f32[4]; uint8_t _u8[16]; } u128;
#ifdef COUNT
#define SK_COUNT
#endif
#include "ice_skin.h"
#include "ice_more.h"
typedef int (*run_fn)(const u128*, uint8_t*); typedef const char* (*diff_fn)(const u128*, const uint8_t*, const uint8_t*, const uint8_t*);
static int test(const char* dir, const char* name, run_fn run, diff_fn cmp, uint8_t* ls0, uint8_t* ls, uint8_t* ref)
{
    char p[300]; snprintf(p, sizeof p, "%s\\%s_*.bin", dir, name); WIN32_FIND_DATAA fd; HANDLE h = FindFirstFileA(p, &fd); int n = 0, no = 0, diff = 0; double cyc = 0, old = 0;
    if (h == INVALID_HANDLE_VALUE) return 0;
    do {
        snprintf(p, sizeof p, "%s\\%s", dir, fd.cFileName); FILE* f = fopen(p, "rb"); __declspec(align(32)) u128 g[128], g2[128]; unsigned long long c = 0;
        fread(g, 1, 2048, f); fread(ls0, 1, 0x40000, f); fread(g2, 1, 2048, f); fread(ref, 1, 0x40000, f); fread(&c, 1, 8, f); fclose(f); n++;
        int ok = 0; unsigned long long best = ~0ull;
        for (int r = 0; r < 9; r++) { memcpy(ls, ls0, 0x40000); const unsigned long long t = __rdtsc(); ok = run(g, ls); const unsigned long long d = __rdtsc() - t; if (d < best) best = d; }
        if (!ok) { no++; continue; }
        cyc += (double)best; old += (double)c; const char* why = cmp(g, ls0, ls, ref); if (why && diff++ < 6) printf("%s: %s\n", fd.cFileName, why);
    } while (FindNextFileA(h, &fd));
    printf("%s: %d calls, %d left to the lifted code, %d differ, %.0f cycles per call, lifted %.0f\n", name, n, no, diff, cyc / n, old / n); return diff || no;
}
int main(int argc, char** argv)
{
    _mm_setcsr(0xFFC0u); (void)argc; SetThreadAffinityMask(GetCurrentThread(), 1 << 6); SetPriorityClass(GetCurrentProcess(), HIGH_PRIORITY_CLASS);
    uint8_t *ls0 = _aligned_malloc(0x40000, 64), *ls = _aligned_malloc(0x40000, 64), *ref = _aligned_malloc(0x40000, 64); int bad = 0;
    {   char p[300]; snprintf(p, sizeof p, "%s\\skin_*.bin", argv[1]); WIN32_FIND_DATAA fd; HANDLE h = FindFirstFileA(p, &fd); int n = 0, no = 0, diff = 0; double cyc = 0, old = 0, pk = 0; int st[4] = { 0 };
        if (h != INVALID_HANDLE_VALUE) do {
            snprintf(p, sizeof p, "%s\\%s", argv[1], fd.cFileName); FILE* f = fopen(p, "rb"); __declspec(align(32)) u128 g[128], g2[128]; unsigned long long c = 0;
            fread(g, 1, 2048, f); fread(ls0, 1, 0x40000, f); fread(g2, 1, 2048, f); fread(ref, 1, 0x40000, f); fread(&c, 1, 8, f); fclose(f); n++;
            int ok = 0; unsigned long long best = ~0ull;
            for (int r = 0; r < 9; r++) { memcpy(ls, ls0, 0x40000); const unsigned long long t = __rdtsc(); ok = ice_skin_run(g, ls); const unsigned long long d = __rdtsc() - t; if (d < best) best = d; }
            if (!ok) { no++; printf("%s: not done, r33 %08X %08X\n", fd.cFileName, g[33]._u32[0], g[33]._u32[2]); continue; }
            cyc += (double)best; old += (double)c; pk += ok; const uint32_t d = (g[33]._u32[0] | _rotl(g[33]._u32[2], 16)) & 0x3FFFC; st[d == 0xE818 ? 3 : d == 0xE230 ? 2 : 1]++;
            const char* why = ice_skin_diff(g, ls, ref, ok); if (why && diff++ < 12) printf("%s: %s\n", fd.cFileName, why);
        } while (FindNextFileA(h, &fd));
        printf("skin: %d calls (%d/%d/%d by streams), %d left to the lifted code, %d differ, %.0f packets, %.1f cycles per packet, lifted %.1f\n", n, st[1], st[2], st[3], no, diff, pk, cyc / pk, old / pk); bad |= diff || no;
        printf("largest difference: position %.2g (relative), normal %.2g, tangent %.2g\n", g_sk_worst[0], g_sk_worst[1], g_sk_worst[2]);
#ifdef COUNT
        printf("packets: one bone %lld, as before %lld, shared %lld (%lld bones), four %lld (%lld turns), rigid %lld\n", g_sk_n[1]/9, g_sk_n[2]/9, g_sk_n[3]/9, g_sk_n[0]/9, g_sk_n[4]/9, g_sk_n[7]/9, g_sk_n[5]/9);
#endif
    }
    static const struct { const char* n; run_fn r; diff_fn d; } k[] = { { "unpack", ice_unpack_run, ice_unpack_diff }, { "ae80", ice_copy_run, ice_copy_diff }, { "b900", ice_pack_run, ice_pack_diff }, { "remap", ice_remap_run, ice_remap_diff } };
    for (int i = 0; i < 4; i++) bad |= test(argv[1], k[i].n, k[i].r, k[i].d, ls0, ls, ref);
    return bad;
}
