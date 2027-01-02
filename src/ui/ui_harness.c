/* Draws the port's overlay (reborn/ps3recomp/libs/video/rsx_ui_overlay.c) without the game: a WARP (or real) D3D12 device,
 * an off-screen target of any size, scripted input and clock, frames saved as BMP.  Built and run by run_harness.cmd.
 *
 *   ui_harness.exe <out dir> <width> <height> <scene> [<scene> ...]      (UIH_GPU=1: the default adapter instead of WARP)
 *
 * A scene is name=steps; the frame after the last step is saved as <out dir>\<name>.bmp.  Steps, separated by commas:
 *   open quit close       what the game's pause-menu entries ask for / Esc
 *   up down left right ok back l1 r1, or up*4            one press each
 *   mouse:X:Y             pointer at layout position (1280 x 720), moved;  click:X:Y  and left button;  rclick:X:Y
 *   yesno:<text> okbox:<text>  open a system dialog (_ = space);  answer  prints its result
 *   f10                   the trainer page (a stand-in for the title's table)
 *   loadtime              first step only: times the loading of the art
 *   ps xbox nintendo      the controller used last
 *   kbm pad               which device the prompts are for;  fade:N  save N ms after opening instead of settled
 * The whole session shares one overlay state, as in the game, so scenes run in order. */
#ifndef WIN32_LEAN_AND_MEAN
#define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <xinput.h>
#include <dxgi1_4.h>
#include <stdio.h>

static ULONGLONG h_now = 100000; static POINT h_pt = { -1, -1 }; static int h_lb, h_rb, h_f10; static unsigned h_w, h_h;
#define H_WND ((HWND)(INT_PTR)0x1234)
static ULONGLONG h_tick(void) { return h_now; }
static HWND h_fg(void) { return H_WND; }
static BOOL h_cursor(POINT* p) { *p = h_pt; return TRUE; }
static BOOL h_s2c(HWND w, POINT* p) { (void)w; (void)p; return TRUE; }
static BOOL h_rect(HWND w, RECT* r) { (void)w; r->left = r->top = 0; r->right = (LONG)h_w; r->bottom = (LONG)h_h; return TRUE; }
static SHORT h_key(int vk) { return (SHORT)(((vk == VK_LBUTTON && h_lb) || (vk == VK_RBUTTON && h_rb) || (vk == VK_F10 && h_f10)) ? 0x8000 : 0); }
static DWORD h_xi(DWORD i, XINPUT_STATE* s) { (void)i; (void)s; return ERROR_DEVICE_NOT_CONNECTED; }
static BOOL h_post(HWND w, UINT m, WPARAM a, LPARAM b) { (void)w; (void)b; printf("  PostMessage %s %u\n", m == WM_CLOSE ? "WM_CLOSE" : "msg", (unsigned)a); return TRUE; }
#define GetTickCount64 h_tick
#define GetForegroundWindow h_fg
#define GetCursorPos h_cursor
#define ScreenToClient h_s2c
#define GetClientRect h_rect
#define GetAsyncKeyState h_key
#define XInputGetState h_xi
#undef PostMessageA
#define PostMessageA h_post
#include "../../reborn/ps3recomp/libs/video/rsx_ui_overlay.c"

volatile int g_win_fullscreen = 0, g_fs_cutscene_open = 0, g_input_kbm = 0, g_pad_family = 0; volatile unsigned g_pad_file_held = 0;
/* what the menu changes in the rest of the engine */
volatile int g_look = 0, g_lights = 0, g_modern = 0, g_mat = 0, g_shadow_hd = 0, g_bloom = 0, g_haze = 0, g_far_blur = 0, g_texhd = 0, g_look_pause = 0, g_lod_light = 0, g_crowd = 0, g_scene = 0, g_skip = 0, g_scene_fast = 0;
volatile int g_pad_model = 0, g_set_city_blocks = 8, g_set_map_icons = 1, g_set_hud_native = 0; volatile int g_shadow_dist = 100;
int rsx_nv_reflex_there(void) { return 1; }
volatile unsigned g_pad_title_digital = 0;
int infamous_scene_poll(void) { return 0; }
void infamous_skip(void) {}
void spu_dma_lean_gate(void) {}
int rsx_texhd_here(void) { return 3; }   /* both HD packs */
#ifdef PS3RECOMP_SDL3
int pad_sdl3_get(PadSdlPad* out, int max) { (void)out; (void)max; return 0; }
#endif

/* ---- a trainer table like the title's */
static int tr_v = 1;
static int t_count(void) { return 14; }
static int t_row(int i, uiov_trainer_row* o)
{
    static const struct { int k, on; const char* l; const char* v; } r[14] = {
        { 2, 0, "Player", "" }, { 0, 1, "God Mode", "On" }, { 1, 0, "Refill Health", "done" }, { 0, 0, "Max Health", "Normal" }, { 0, 0, "Infinite Energy", "Off" },
        { 2, 0, "Movement", "" }, { 3, 0, "Super Jump", "not mapped yet" }, { 0, 1, "Super Speed", "2x" }, { 2, 0, "Progression", "" }, { 1, 0, "Add 1000 XP", "" },
        { 1, 0, "Karma +100 (Good)", "" }, { 1, 0, "Karma -100 (Evil)", "" }, { 2, 0, "World", "" }, { 1, 0, "Kill Enemies", "killed 4" } };
    o->kind = r[i].k; o->on = r[i].on; strcpy(o->label, r[i].l); strcpy(o->value, i == 1 && !tr_v ? "Off" : r[i].v); return 1;
}
static void t_change(int i, int d) { printf("  trainer change row %d dir %d\n", i, d); if (i == 1) tr_v ^= 1; }
static int t_status(char* t, size_t n) { snprintf(t, n, "Health  100 / 100     Energy  80 / 100     XP  584"); return 1; }
static const uiov_trainer_api h_tr = { "TRAINER", t_count, t_row, t_change, t_status, NULL };

/* ---- D3D12 */
#define CHK(x) do { HRESULT hr_ = (x); if (FAILED(hr_)) { printf("FAILED 0x%08lX line %d\n", hr_, __LINE__); exit(1); } } while (0)
static ID3D12Device* dev; static ID3D12CommandQueue* q; static ID3D12CommandAllocator* al; static ID3D12GraphicsCommandList* cl;
static ID3D12Fence* fe; static UINT64 fv; static HANDLE ev; static ID3D12Resource *rt, *rb; static ID3D12DescriptorHeap* rh;
static D3D12_CPU_DESCRIPTOR_HANDLE rtv; static UINT pitch; static ID3D12InfoQueue* iq; static unsigned dbg_msgs;

static void gfx_start(void)
{
    ID3D12Debug* d = NULL; int dbg = SUCCEEDED(D3D12GetDebugInterface(&IID_ID3D12Debug, (void**)&d)) && d;
    if (dbg) d->lpVtbl->EnableDebugLayer(d);
    IDXGIFactory4* f; CHK(CreateDXGIFactory1(&IID_IDXGIFactory4, (void**)&f));
    IDXGIAdapter* a = NULL; const char* g = getenv("UIH_GPU");
    if (!(g && *g == '1')) CHK(f->lpVtbl->EnumWarpAdapter(f, &IID_IDXGIAdapter, (void**)&a));
    CHK(D3D12CreateDevice((IUnknown*)a, D3D_FEATURE_LEVEL_11_0, &IID_ID3D12Device, (void**)&dev));
    if (dbg) dev->lpVtbl->QueryInterface(dev, &IID_ID3D12InfoQueue, (void**)&iq);
    printf("device: %s, debug layer: %s\n", a ? "WARP" : "default adapter", iq ? "on" : "not installed");
    D3D12_COMMAND_QUEUE_DESC qd = {0}; CHK(dev->lpVtbl->CreateCommandQueue(dev, &qd, &IID_ID3D12CommandQueue, (void**)&q));
    CHK(dev->lpVtbl->CreateCommandAllocator(dev, D3D12_COMMAND_LIST_TYPE_DIRECT, &IID_ID3D12CommandAllocator, (void**)&al));
    CHK(dev->lpVtbl->CreateCommandList(dev, 0, D3D12_COMMAND_LIST_TYPE_DIRECT, al, NULL, &IID_ID3D12GraphicsCommandList, (void**)&cl));
    CHK(cl->lpVtbl->Close(cl));
    CHK(dev->lpVtbl->CreateFence(dev, 0, D3D12_FENCE_FLAG_NONE, &IID_ID3D12Fence, (void**)&fe)); ev = CreateEventA(NULL, FALSE, FALSE, NULL);
    D3D12_HEAP_PROPERTIES hp = {0}; hp.Type = D3D12_HEAP_TYPE_DEFAULT;
    D3D12_RESOURCE_DESC rd = {0}; rd.Dimension = D3D12_RESOURCE_DIMENSION_TEXTURE2D; rd.Width = h_w; rd.Height = h_h; rd.DepthOrArraySize = 1; rd.MipLevels = 1;
    rd.Format = DXGI_FORMAT_R8G8B8A8_UNORM; rd.SampleDesc.Count = 1; rd.Flags = D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET;
    CHK(dev->lpVtbl->CreateCommittedResource(dev, &hp, 0, &rd, D3D12_RESOURCE_STATE_RENDER_TARGET, NULL, &IID_ID3D12Resource, (void**)&rt));
    pitch = (h_w * 4 + 255) & ~255u; hp.Type = D3D12_HEAP_TYPE_READBACK;
    D3D12_RESOURCE_DESC bd = {0}; bd.Dimension = D3D12_RESOURCE_DIMENSION_BUFFER; bd.Width = (UINT64)pitch * h_h; bd.Height = 1; bd.DepthOrArraySize = 1; bd.MipLevels = 1;
    bd.SampleDesc.Count = 1; bd.Layout = D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
    CHK(dev->lpVtbl->CreateCommittedResource(dev, &hp, 0, &bd, D3D12_RESOURCE_STATE_COPY_DEST, NULL, &IID_ID3D12Resource, (void**)&rb));
    D3D12_DESCRIPTOR_HEAP_DESC hd = {0}; hd.Type = D3D12_DESCRIPTOR_HEAP_TYPE_RTV; hd.NumDescriptors = 1;
    CHK(dev->lpVtbl->CreateDescriptorHeap(dev, &hd, &IID_ID3D12DescriptorHeap, (void**)&rh));
    RSX_D3D12_CPU_HEAP_START(rh)(rh, &rtv); dev->lpVtbl->CreateRenderTargetView(dev, rt, NULL, rtv);
}
static void frame(const char* save)
{
    CHK(al->lpVtbl->Reset(al)); CHK(cl->lpVtbl->Reset(cl, al, NULL));
    /* a stand-in for the game's picture: two bands of colour, so that anything not covered shows */
    const float c0[4] = { 0.30f, 0.42f, 0.50f, 1 }, c1[4] = { 0.42f, 0.36f, 0.28f, 1 }; const D3D12_RECT low = { 0, (LONG)h_h / 2, (LONG)h_w, (LONG)h_h };
    cl->lpVtbl->ClearRenderTargetView(cl, rtv, c0, 0, NULL); cl->lpVtbl->ClearRenderTargetView(cl, rtv, c1, 1, &low);
    uiov_render(dev, cl, rtv, h_w, h_h, DXGI_FORMAT_R8G8B8A8_UNORM, H_WND);
    if (save) {
        D3D12_RESOURCE_BARRIER b = {0}; b.Type = D3D12_RESOURCE_BARRIER_TYPE_TRANSITION; b.Transition.pResource = rt; b.Transition.Subresource = D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES;
        b.Transition.StateBefore = D3D12_RESOURCE_STATE_RENDER_TARGET; b.Transition.StateAfter = D3D12_RESOURCE_STATE_COPY_SOURCE; cl->lpVtbl->ResourceBarrier(cl, 1, &b);
        D3D12_TEXTURE_COPY_LOCATION s = {0}, d = {0}; s.pResource = rt; s.Type = D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX;
        d.pResource = rb; d.Type = D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT; d.PlacedFootprint.Footprint.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
        d.PlacedFootprint.Footprint.Width = h_w; d.PlacedFootprint.Footprint.Height = h_h; d.PlacedFootprint.Footprint.Depth = 1; d.PlacedFootprint.Footprint.RowPitch = pitch;
        cl->lpVtbl->CopyTextureRegion(cl, &d, 0, 0, 0, &s, NULL);
        b.Transition.StateBefore = D3D12_RESOURCE_STATE_COPY_SOURCE; b.Transition.StateAfter = D3D12_RESOURCE_STATE_RENDER_TARGET; cl->lpVtbl->ResourceBarrier(cl, 1, &b);
    }
    CHK(cl->lpVtbl->Close(cl)); ID3D12CommandList* l = (ID3D12CommandList*)cl; q->lpVtbl->ExecuteCommandLists(q, 1, &l);
    CHK(q->lpVtbl->Signal(q, fe, ++fv)); CHK(fe->lpVtbl->SetEventOnCompletion(fe, fv, ev)); WaitForSingleObject(ev, INFINITE);
    if (iq) { const UINT64 n = iq->lpVtbl->GetNumStoredMessages(iq);
        for (UINT64 i = 0; i < n; i++) { SIZE_T sz = 0; iq->lpVtbl->GetMessage(iq, i, NULL, &sz); D3D12_MESSAGE* m = malloc(sz);
            if (SUCCEEDED(iq->lpVtbl->GetMessage(iq, i, m, &sz)) && m->Severity <= D3D12_MESSAGE_SEVERITY_WARNING) { dbg_msgs++; printf("  D3D12: %s\n", m->pDescription); } free(m); }
        iq->lpVtbl->ClearStoredMessages(iq); }
    if (save) {
        void* p; CHK(rb->lpVtbl->Map(rb, 0, NULL, &p)); FILE* f = fopen(save, "wb"); if (!f) { printf("cannot write %s\n", save); exit(1); }
        BITMAPFILEHEADER bf = { 0x4D42, 54 + h_w * h_h * 4, 0, 0, 54 }; BITMAPINFOHEADER bi = { 40, (LONG)h_w, -(LONG)h_h, 1, 32, 0, 0, 0, 0, 0, 0 };
        fwrite(&bf, sizeof bf, 1, f); fwrite(&bi, sizeof bi, 1, f); unsigned* row = malloc(h_w * 4);
        for (unsigned y = 0; y < h_h; y++) { const unsigned* s = (const unsigned*)((char*)p + (size_t)y * pitch);
            for (unsigned x = 0; x < h_w; x++) row[x] = 0xFF000000u | (s[x] & 0xFF) << 16 | (s[x] & 0xFF00) | (s[x] >> 16 & 0xFF); fwrite(row, 4, h_w, f); }
        free(row); fclose(f); rb->lpVtbl->Unmap(rb, 0, NULL); printf("saved %s\n", save);
    }
}
static void run(int ms) { for (int t = 0; t < ms; t += 50) { h_now += 50; frame(NULL); } }
static void press(unsigned m) { g_pad_file_held = m; run(100); g_pad_file_held = 0; run(100); }

int main(int c, char** v)
{
    setvbuf(stdout, NULL, _IONBF, 0);
    if (c < 5) { printf("usage: see the top of ui_harness.c\n"); return 2; }
    h_w = (unsigned)atoi(v[2]); h_h = (unsigned)atoi(v[3]); g_uiov_trainer = &h_tr;
    gfx_start(); run(100);
    for (int i = 4; i < c; i++) {
        char s[4096]; snprintf(s, sizeof s, "%s", v[i]); char* e = strchr(s, '='); if (!e) { printf("bad scene %s\n", s); return 2; } *e++ = 0;
        int settle = 400;
        for (char* t = strtok(e, ","); t; t = strtok(NULL, ",")) {
            int n = 1; char* st = strchr(t, '*'); if (st && !strchr(t, ':')) { n = atoi(st + 1); *st = 0; }
            float x = 0, y = 0; char* co = strchr(t, ':'); if (co) sscanf(co + 1, "%f:%f", &x, &y);
            const float k = h_h / 720.0f, ox = (h_w / k - 1280.0f) * 0.5f; const POINT at = { (LONG)((x + ox) * k), (LONG)(y * k) };
            static const struct { const char* n; unsigned m; } key[] = { { "up", 0x10 }, { "down", 0x40 }, { "left", 0x80 }, { "right", 0x20 }, { "ok", 0x4000 }, { "back", 0x2000 }, { "l1", 0x400 }, { "r1", 0x800 } };
            int done = 0;
            for (int j = 0; j < 8; j++) if (!strcmp(t, key[j].n)) { while (n--) press(key[j].m); done = 1; }
            if (done) continue;
            if (!strcmp(t, "open") || !strcmp(t, "quit")) { g_uiov_request = *t == 'o' ? 1 : 2; run(300); }
            else if (!strncmp(t, "fade:", 5)) { g_uiov_request = 1; frame(NULL); h_now += atoi(co + 1); settle = 0; }
            else if (!strcmp(t, "close")) press(0x2000);
            else if (!strncmp(t, "mouse:", 6)) { h_pt = at; run(100); }
            else if (!strncmp(t, "click:", 6)) { h_pt = at; run(100); h_lb = 1; run(100); h_lb = 0; run(100); }
            else if (!strncmp(t, "rclick:", 7)) { h_pt = at; run(100); h_rb = 1; run(100); h_rb = 0; run(100); }
            else if (!strncmp(t, "yesno:", 6) || !strncmp(t, "okbox:", 6)) { for (char* p = co; *p; p++) if (*p == '_') *p = ' '; uiov_dialog_open(co + 1, *t == 'y' ? 2 : 1, 0); run(500); }
            else if (!strcmp(t, "answer")) { printf("  dialog result %d\n", uiov_dialog_result()); uiov_dialog_close(); run(400); }
            else if (!strcmp(t, "f10")) { h_f10 = 1; run(100); h_f10 = 0; run(300); }
            else if (!strcmp(t, "loadtime")) {   /* the one-off cost of the first menu (before any other step) */
                LARGE_INTEGER q0, q1, qf; QueryPerformanceFrequency(&qf); font_load(); gfx_init(dev, DXGI_FORMAT_R8G8B8A8_UNORM);
                QueryPerformanceCounter(&q0); const int ok = art_init(dev); QueryPerformanceCounter(&q1);
                printf("  art_init %d: %.1f ms\n", ok, (double)(q1.QuadPart - q0.QuadPart) * 1000.0 / (double)qf.QuadPart); }
            else if (!strcmp(t, "kbm")) g_input_kbm = 1; else if (!strcmp(t, "pad")) g_input_kbm = 0;
            else if (!strcmp(t, "ps")) g_pad_family = 0; else if (!strcmp(t, "xbox")) g_pad_family = 1; else if (!strcmp(t, "nintendo")) g_pad_family = 2;
            else { printf("bad step %s\n", t); return 2; }
        }
        if (settle) run(settle);
        printf("%s: menu %d sel %d confirm %d, verts %u\n", s, s_menu_open, s_menu_sel, s_menu_confirm, s_nv);
        char out[MAX_PATH]; snprintf(out, sizeof out, "%s\\%s.bmp", v[1], s); frame(out);
    }
    if (iq) printf("debug layer messages: %u\n", dbg_msgs);
    return 0;
}
