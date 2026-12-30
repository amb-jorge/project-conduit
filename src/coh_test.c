/* Ronda 14 COH_BUCKET: several "SPU" threads reserve random lines (the GETLLAR sequence of spu_channels.c), some consume the reservation, some register /
 * unregister, while "PPU" threads store into the same lines. After every notify, still under the line's lock, nobody may hold a valid reservation on that
 * line. Few lines, chosen so that many share a bucket. Build: clang -O2 -std=gnu17 -w -I include -I runtime/spu -o coh_test.exe coh_test.c  (in ps3recomp) */
#include "spu_coherency.c"
#include <string.h>
static uint8_t g_mem[1u << 20]; uint8_t* vm_base = g_mem; volatile int g_abx = 0;
static volatile LONG wakes; void spu_ch_wake(spu_context* c) { (void)c; InterlockedIncrement(&wakes); }
int g_vm_fast_inline; uint64_t g_ppu_ld_lim, g_ppu_st_lim2, g_ppu_vst_lim2, g_ppu_ld32_lim, g_ppu_st32_lim2; uint32_t ppu_vm_size, ppu_hle_inject_base;
#define NC 24
static spu_context* C_[NC]; static volatile struct { int v; char pad[60]; } busy[NC];   /* in the middle of a GETLLAR: its previous reservation is being replaced, a store may miss that one */
static uint32_t line_[64]; static int nl; static volatile LONG stop, bad, notes, got, lost; static __thread uint64_t rs;
static uint32_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 7; rs ^= rs << 17; return (uint32_t)(rs >> 20); }
static DWORD WINAPI spu_t(LPVOID p)
{
    int me = (int)(intptr_t)p; rs = 88172645463325252ull + me * 7919; spu_context* c = C_[me]; uint32_t n = 0;
    while (!stop) {
        const uint32_t ea = line_[rnd() % nl];
        busy[me].v = 1; MemoryBarrier(); spu_lockline_lock_ea(ea); spu_coh_reserve(c, ea); c->resv_ea = ea; c->resv_valid = 1; busy[me].v = 0; spu_lockline_unlock_ea(ea); InterlockedIncrement(&got);
        for (int k = rnd() % 200; k--; ) _mm_pause();
        const uint32_t r = rnd() % 16;
        if (r < 6) { spu_lockline_lock_ea(ea); if (c->resv_valid) { c->resv_valid = 0; spu_coh_notify_write(ea); } else InterlockedIncrement(&lost); spu_coh_release(c); spu_lockline_unlock_ea(ea); }
        else if (r == 6 && (++n % 50) == 0) { c->resv_valid = 0; spu_coh_unregister(c); }
    }
    return 0;
}
static DWORD WINAPI ppu_t(LPVOID p)
{
    rs = 362436069362436069ull + (intptr_t)p * 104729;
    while (!stop) {
        const uint32_t ea = line_[rnd() % nl] + (rnd() & 124); if (!spu_coh_is_reserved(ea)) continue;
        spu_lockline_lock_ea(ea & ~127u); (*(volatile uint32_t*)(g_mem + ea))++; spu_coh_notify_write(ea);
        for (int i = 0; i < NC; i++) if (*(volatile __typeof__(C_[i]->resv_valid)*)&C_[i]->resv_valid && (*(volatile uint32_t*)&C_[i]->resv_ea & ~127u) == (ea & ~127u) && !busy[i].v && *(volatile uint32_t*)&C_[i]->resv_ea - (ea & ~127u) < 128u && *(volatile __typeof__(C_[i]->resv_valid)*)&C_[i]->resv_valid) InterlockedIncrement(&bad);
        spu_lockline_unlock_ea(ea & ~127u); InterlockedIncrement(&notes);
    }
    return 0;
}
int main(int ac, char** av)
{
    const char* mode = ac > 1 ? av[1] : "1"; _putenv_s("COH_BUCKET", mode); if (ac > 2) _putenv_s("COH_AB", av[2]);
    for (int i = 0; i < NC; i++) C_[i] = (spu_context*)_aligned_malloc(sizeof(spu_context), 128), memset(C_[i], 0, sizeof(spu_context));
    /* lines that fall into few buckets (of the 8192 in the 1 MB): the first 8 lines and every other line of their buckets */
    for (uint32_t l = 0; l < 8192 && nl < 48; l++) { int in = l < 8; for (uint32_t q = 0; q < 8 && !in; q++) in = coh_bk(l) == coh_bk(q); if (in) line_[nl++] = l << 7; }
    HANDLE h[NC + 4]; for (int i = 0; i < NC; i++) h[i] = CreateThread(0, 0, spu_t, (LPVOID)(intptr_t)i, 0, 0); for (int i = 0; i < 4; i++) h[NC + i] = CreateThread(0, 0, ppu_t, (LPVOID)(intptr_t)i, 0, 0);
    Sleep(ac > 3 ? atoi(av[3]) : 8000); stop = 1; WaitForMultipleObjects(NC + 4, h, TRUE, 5000);
    int left = 0; for (int i = 0; i < NC; i++) if (g_coh_bkt > 0) { spu_coh_release(C_[i]); spu_coh_unregister(C_[i]); } for (unsigned b = 0; b < COH_BKTS; b++) for (int w = 0; w < 4; w++) left += __builtin_popcountll(s_coh_bk[b].m[w]);
    printf("mode %s: %d lines, %ld reservations, %ld stores, %ld wakes, %ld consumed too late, %ld reservations that survived a store, %d bits left\n", mode, nl, got, notes, wakes, lost, bad, left); return bad || (g_coh_bkt > 0 && left);
}
