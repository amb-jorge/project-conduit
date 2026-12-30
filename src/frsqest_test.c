/* spu_frsqest: the four-lane version against the loop, all 2^32 inputs. clang-cl /O2 /clang:-mavx2 -I ps3recomp/runtime/spu -I ps3recomp/include */
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include "spu_context.h"
#include "spu_helpers.h"
int main(void)
{
    uint64_t bad = 0;
    for (uint64_t v = 0; v < (1ull << 32); v += 4) {
        u128 a; for (int k = 0; k < 4; k++) a._u32[k] = (uint32_t)(v + k);
        const u128 x = spu_frsqest(a), y = spu_frsqest_ref(a);
        if (memcmp(&x, &y, 16)) { if (bad++ < 5) printf("differs at %08llX\n", (unsigned long long)v); }
    }
    for (uint64_t v = 0; v < (1ull << 32); v += 1021) for (int k = 0; k < 4; k++) {   /* each lane on its own neighbour values */
        u128 a; for (int j = 0; j < 4; j++) a._u32[j] = (uint32_t)(v * (j == k ? 1 : 2654435761u) + j * 12345u);
        const u128 x = spu_frsqest(a), y = spu_frsqest_ref(a); if (memcmp(&x, &y, 16)) bad++;
    }
    printf("%llu differences\n", (unsigned long long)bad); return bad != 0;
}
