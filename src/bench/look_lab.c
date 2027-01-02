/* look_lab.c : runs the picture passes of rsx_look.c on samples written by the engine (g_look_dump), without the game. The same source file, so what is seen here is what the game shows.
 *   look_lab <out dir> [-hlsl file] [-look n] [-lights n] [-modern n] [-p name=v,v,..]... <sample.lkd>...
 * -p sets one of the parameter tables at the chosen level (look, lights, modern, modernq). Writes <sample>.bmp. Build: bench\look_lab.cmd */
#define LOOK_LAB
#include "../../reborn/ps3recomp/libs/video/rsx_look.c"
#include <dxgi1_4.h>
#pragma comment(lib, "d3d12.lib")
#pragma comment(lib, "dxgi.lib")
#pragma comment(lib, "d3dcompiler.lib")
#pragma comment(lib, "dxguid.lib")
#define CK(x) do { HRESULT _h = (x); if (FAILED(_h)) { fprintf(stderr, "failed line %d: 0x%08lX\n", __LINE__, (unsigned long)_h); exit(1); } } while (0)
static ID3D12Device* dev; static ID3D12CommandQueue* q; static ID3D12CommandAllocator* al; static ID3D12GraphicsCommandList* cl; static ID3D12Fence* fe; static UINT64 fv; static HANDLE ev;
static void run(void) { CK(ID3D12GraphicsCommandList_Close(cl)); ID3D12CommandList* l = (ID3D12CommandList*)cl; ID3D12CommandQueue_ExecuteCommandLists(q, 1, &l); ID3D12CommandQueue_Signal(q, fe, ++fv);
    if (ID3D12Fence_GetCompletedValue(fe) < fv) { ID3D12Fence_SetEventOnCompletion(fe, fv, ev); WaitForSingleObject(ev, INFINITE); } CK(ID3D12CommandAllocator_Reset(al)); CK(ID3D12GraphicsCommandList_Reset(cl, al, NULL)); }
static ID3D12Resource* buf(D3D12_HEAP_TYPE t, UINT64 n, D3D12_RESOURCE_STATES st) { D3D12_HEAP_PROPERTIES hp; memset(&hp, 0, sizeof hp); hp.Type = t; D3D12_RESOURCE_DESC b; memset(&b, 0, sizeof b); b.Dimension = D3D12_RESOURCE_DIMENSION_BUFFER; b.Width = n; b.Height = 1;
    b.DepthOrArraySize = 1; b.MipLevels = 1; b.SampleDesc.Count = 1; b.Layout = D3D12_TEXTURE_LAYOUT_ROW_MAJOR; ID3D12Resource* r = NULL; CK(ID3D12Device_CreateCommittedResource(dev, &hp, D3D12_HEAP_FLAG_NONE, &b, st, NULL, &IID_ID3D12Resource, (void**)&r)); return r; }
static void copy(ID3D12Resource* t, ID3D12Resource* b, unsigned w, unsigned h, DXGI_FORMAT f, unsigned pitch, int up)
{ D3D12_TEXTURE_COPY_LOCATION x, y; memset(&x, 0, sizeof x); memset(&y, 0, sizeof y); x.pResource = t; x.Type = D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX; y.pResource = b; y.Type = D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT;
  y.PlacedFootprint.Footprint.Format = f; y.PlacedFootprint.Footprint.Width = w; y.PlacedFootprint.Footprint.Height = h; y.PlacedFootprint.Footprint.Depth = 1; y.PlacedFootprint.Footprint.RowPitch = pitch; ID3D12GraphicsCommandList_CopyTextureRegion(cl, up ? &x : &y, 0, 0, 0, up ? &y : &x, NULL); }
static void bmp(const char* f, const unsigned char* m, unsigned w, unsigned h, unsigned pitch)
{ FILE* o = fopen(f, "wb"); if (!o) return; const unsigned row = (w * 3 + 3) & ~3u; unsigned char hd[54] = { 'B', 'M' }; *(unsigned*)(hd + 2) = 54 + row * h; *(unsigned*)(hd + 10) = 54; *(unsigned*)(hd + 14) = 40; *(int*)(hd + 18) = (int)w; *(int*)(hd + 22) = -(int)h; hd[26] = 1; hd[28] = 24;
  fwrite(hd, 54, 1, o); unsigned char* l = (unsigned char*)calloc(row, 1); for (unsigned y = 0; y < h; y++) { const unsigned char* p = m + (size_t)y * pitch; for (unsigned x = 0; x < w; x++) { l[3 * x] = p[4 * x + 2]; l[3 * x + 1] = p[4 * x + 1]; l[3 * x + 2] = p[4 * x]; } fwrite(l, row, 1, o); } free(l); fclose(o); }
int main(int n, char** a)
{
    const char* out = n > 1 ? a[1] : "."; int look = 6, li = 2, mo = 3, i = 2; const char* hl = NULL; struct { const char* n; float* p; int c; } T[16]; int nt = 0; const char* P[32]; int np = 0;
    for (; i < n && a[i][0] == '-'; i += 2) { if (!strcmp(a[i], "-hlsl")) hl = a[i + 1]; else if (!strcmp(a[i], "-look")) look = atoi(a[i + 1]); else if (!strcmp(a[i], "-lights")) li = atoi(a[i + 1]); else if (!strcmp(a[i], "-modern")) mo = atoi(a[i + 1]); else if (!strcmp(a[i], "-p") && np < 32) P[np++] = a[i + 1]; }
    T[nt].n = "look"; T[nt].p = g_look_p[look]; T[nt++].c = 16; T[nt].n = "lights"; T[nt].p = g_lights_p[li]; T[nt++].c = 4; T[nt].n = "modern"; T[nt].p = g_modern_p[mo]; T[nt++].c = 8; T[nt].n = "modernq"; T[nt].p = g_modern_q[mo]; T[nt++].c = 4;
    static const char* const kn[8] = { "kA", "kG", "kF", "kR", "kW", "kB", "kT", "kC" }; for (int t = 0; t < 8; t++) { T[nt].n = kn[t]; T[nt].p = g_look2[t]; T[nt++].c = 4; }
    for (int k = 0; k < np; k++) for (int t = 0; t < nt; t++) { const size_t z = strlen(T[t].n); if (!strncmp(P[k], T[t].n, z) && P[k][z] == '=') { const char* s = P[k] + z + 1; for (int j = 0; j < T[t].c && *s; j++) { char* e; const double v = strtod(s, &e); if (e != s) T[t].p[j] = (float)v; s = *e ? e + 1 : e; } } }
    g_look = look; g_lights = li; g_modern = mo; g_mat = 2; g_bloom = g_far_blur = 2; g_haze = 1; if (hl) _putenv_s("LOOK_HLSL", hl);
    CK(D3D12CreateDevice(NULL, D3D_FEATURE_LEVEL_11_0, &IID_ID3D12Device, (void**)&dev)); D3D12_COMMAND_QUEUE_DESC qd; memset(&qd, 0, sizeof qd); CK(ID3D12Device_CreateCommandQueue(dev, &qd, &IID_ID3D12CommandQueue, (void**)&q));
    CK(ID3D12Device_CreateCommandAllocator(dev, D3D12_COMMAND_LIST_TYPE_DIRECT, &IID_ID3D12CommandAllocator, (void**)&al)); CK(ID3D12Device_CreateCommandList(dev, 0, D3D12_COMMAND_LIST_TYPE_DIRECT, al, NULL, &IID_ID3D12GraphicsCommandList, (void**)&cl));
    CK(ID3D12Device_CreateFence(dev, 0, D3D12_FENCE_FLAG_NONE, &IID_ID3D12Fence, (void**)&fe)); ev = CreateEventA(NULL, 0, 0, NULL);
    D3D12_DESCRIPTOR_HEAP_DESC hd; memset(&hd, 0, sizeof hd); hd.Type = D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV; hd.NumDescriptors = LOOK_SRV_N; hd.Flags = D3D12_DESCRIPTOR_HEAP_FLAG_SHADER_VISIBLE; ID3D12DescriptorHeap* hp; CK(ID3D12Device_CreateDescriptorHeap(dev, &hd, &IID_ID3D12DescriptorHeap, (void**)&hp));
    D3D12_CPU_DESCRIPTOR_HANDLE ch; D3D12_GPU_DESCRIPTOR_HANDLE gh; RSX_D3D12_CPU_HEAP_START(hp)(hp, &ch); RSX_D3D12_GPU_HEAP_START(hp)(hp, &gh); const unsigned inc = ID3D12Device_GetDescriptorHandleIncrementSize(dev, D3D12_DESCRIPTOR_HEAP_TYPE_CBV_SRV_UAV);
    ID3D12Resource *t[4] = { 0 }, *up[4] = { 0 }, *rb = NULL; unsigned W = 0, H2 = 0, pitch = 0;
    if (hl && mo == 4) { FILE* f = fopen(hl, "rb"); static char src[131072]; const size_t z = f ? fread(src, 1, sizeof src, f) : 0; if (f) fclose(f); s2_state = l2_build(dev) ? 1 : -1; if (FAILED(l2_shaders(dev, src, z))) return 1; hl = NULL; }
    for (; i < n; i++) {
        struct { unsigned magic, w, h, ok; float cam[16], delta[4]; } d; FILE* f = fopen(a[i], "rb"); if (!f || fread(&d, sizeof d, 1, f) != 1 || d.magic != 0x31444B4Cu) { fprintf(stderr, "%s: not a sample\n", a[i]); continue; }
        if (!W) { W = d.w; H2 = d.h; pitch = (W * 4 + 255) & ~255u; for (int k = 0; k < 4; k++) { t[k] = tex(dev, W, H2, k == 1 ? DXGI_FORMAT_R32_FLOAT : DXGI_FORMAT_R8G8B8A8_UNORM); up[k] = buf(D3D12_HEAP_TYPE_UPLOAD, (UINT64)pitch * H2, D3D12_RESOURCE_STATE_GENERIC_READ); } rb = buf(D3D12_HEAP_TYPE_READBACK, (UINT64)pitch * H2, D3D12_RESOURCE_STATE_COPY_DEST);
            s_mat_out[1] = t[2]; s_mat_out[0] = t[3]; s_mat_w = W; s_mat_h = H2; }
        if (d.w != W || d.h != H2) { fclose(f); continue; }
        for (int k = 0; k < 4; k++) { unsigned char* m; CK(ID3D12Resource_Map(up[k], 0, NULL, (void**)&m)); for (unsigned y = 0; y < H2; y++) { fread(m + (size_t)y * pitch, 4, W, f); if (k == 1) { unsigned* z = (unsigned*)(m + (size_t)y * pitch); for (unsigned x = 0; x < W; x++) { const float v = (float)((double)(z[x] & 0xFFFFFFu) / 16777215.0); memcpy(&z[x], &v, 4); } } } ID3D12Resource_Unmap(up[k], 0, NULL); }
        fclose(f); static D3D12_RESOURCE_STATES st[4] = { UAV_ST, UAV_ST, UAV_ST, UAV_ST }; if (s2_t[T_SK0]) s2_state = s2_state;   /* a new place: everything that is followed over time starts again */
        for (int k = 1; k < 4; k++) { to(cl, t[k], &st[k], D3D12_RESOURCE_STATE_COPY_DEST); copy(t[k], up[k], W, H2, k == 1 ? DXGI_FORMAT_R32_FLOAT : DXGI_FORMAT_R8G8B8A8_UNORM, pitch, 1); to(cl, t[k], &st[k], k == 1 ? SRV_ST : D3D12_RESOURCE_STATE_COPY_SOURCE); }
        s_mat_st[0] = s_mat_st[1] = D3D12_RESOURCE_STATE_COPY_SOURCE; float del[3] = { 0 };
        LARGE_INTEGER q0, q1, qf; QueryPerformanceFrequency(&qf); QueryPerformanceCounter(&q0);
        for (int r = 0; r < 60; r++) { if (r == 1 && hl) g_look_reload = 0; if (r == 0 && hl) g_look_reload = 1; s_play = 1; s_mat_f++;
            to(cl, t[0], &st[0], D3D12_RESOURCE_STATE_COPY_DEST); copy(t[0], up[0], W, H2, DXGI_FORMAT_R8G8B8A8_UNORM, pitch, 1); to(cl, t[0], &st[0], SRV_ST); ID3D12GraphicsCommandList_SetDescriptorHeaps(cl, 1, &hp);
            if (rsx_look_run(dev, cl, t[0], W, H2, ch, gh, inc, t[1], d.ok ? d.cam : NULL, d.ok ? del : NULL)) st[0] = D3D12_RESOURCE_STATE_COPY_DEST; run(); }
        QueryPerformanceCounter(&q1); fprintf(stderr, "%.2f ms a picture (with its copies)\n", (q1.QuadPart - q0.QuadPart) * 1000.0 / qf.QuadPart / 60);
        to(cl, t[0], &st[0], D3D12_RESOURCE_STATE_COPY_SOURCE); copy(t[0], rb, W, H2, DXGI_FORMAT_R8G8B8A8_UNORM, pitch, 0); run(); st[2] = s_mat_st[1]; st[3] = s_mat_st[0];
        char o[512]; const char* b = strrchr(a[i], '\\'); if (!b) b = strrchr(a[i], '/'); snprintf(o, sizeof o, "%s/%s", out, b ? b + 1 : a[i]); strcpy(strrchr(o, '.'), ".bmp"); unsigned char* m; CK(ID3D12Resource_Map(rb, 0, NULL, (void**)&m)); bmp(o, m, W, H2, pitch); ID3D12Resource_Unmap(rb, 0, NULL); printf("%s\n", o);
    }
    return 0;
}
#undef CK
