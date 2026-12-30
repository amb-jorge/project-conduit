// texhd: the steps around the AI upscaler for the high-resolution texture pack (rsx_texhd.c).
//   texhd preparar <raw> <list of sha1> <png out>       decode level 0; <sha>.png = colour, <sha>_a.png = alpha when it says something
//   texhd pacote <raw> <list> <png 4x> <out.pak> [strength]   back to the game's format; levels 2.. are the game's own bytes
//   texhd ver <raw> <list> <png 4x> <out folder>        side by side pictures: plain enlargement | result
// Bit by bit, for the launcher (TexMaker.cs), which stops and goes on whenever it likes:
//   texhd grupos <raw> <list> .                         "<sha> <group>" for each: the pictures of one material (colour, relief, shine) need each other
//   texhd acrescenta <raw> <list> <png 4x> <pack in the making> <index> <most entries it will ever have>     like "remaster", but adds to what is there. The data is safe on the disk before
//                                                       the index says so: killed at any moment, the next run cuts off what the index does not know and goes on
//   texhd fecha <pack in the making> <index>            writes the table at its head: now it is a pack
// Files with 1 level (menus, HUD) become 2x, the others 4x.
#include <windows.h>
#include <wincodec.h>
#include <io.h>
#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <mutex>
#include <string>
#include <thread>
#include <vector>
#define XXH_INLINE_ALL
#include "../../reborn/ps3recomp/libs/video/xxhash.h"
using namespace std; typedef uint8_t u8; typedef uint32_t u32; typedef uint64_t u64;
struct Img { int w = 0, h = 0; vector<float> p; float* at(int x, int y) { return &p[(size_t)(y * w + x) * 4]; } void size(int a, int b) { w = a; h = b; p.assign((size_t)a * b * 4, 0.f); } };
struct Tex { string sha, name; int w, h, fmt, lv; vector<u8> raw; };
static const int PAD = 16;
static vector<u8> slurp(const string& f) { vector<u8> v; if (FILE* h = fopen(f.c_str(), "rb")) { _fseeki64(h, 0, SEEK_END); v.resize((size_t)_ftelli64(h)); _fseeki64(h, 0, SEEK_SET); if (fread(v.data(), 1, v.size(), h) != v.size()) v.clear(); fclose(h); } return v; }
static vector<Tex> load(const string& raw, const string& list) {
    map<string, Tex> all; vector<Tex> r; vector<u8> t = slurp(raw + "/lista.tsv"); string s(t.begin(), t.end());
    for (size_t a = 0; a < s.size();) { size_t b = s.find('\n', a); if (b == string::npos) b = s.size(); string l = s.substr(a, b - a); a = b + 1; vector<string> c; size_t q = 0; for (;;) { size_t e = l.find('\t', q); c.push_back(l.substr(q, e == string::npos ? e : e - q)); if (e == string::npos) break; q = e + 1; }
        if (c.size() > 5) all[c[0]] = Tex{ c[0], c[1], atoi(c[2].c_str()), atoi(c[3].c_str()), (int)strtol(c[4].c_str(), 0, 16), atoi(c[5].c_str()), {} }; }
    t = slurp(list); s.assign(t.begin(), t.end()); for (size_t a = 0; a < s.size();) { size_t b = s.find_first_of("\r\n", a); if (b == string::npos) b = s.size(); string k = s.substr(a, b - a); a = b + 1; if (all.count(k)) r.push_back(all[k]); }
    return r; }
template <class F> static void par(size_t n, F f) { atomic<size_t> i{0}; vector<thread> t; const unsigned c = max(2u, thread::hardware_concurrency() * 2 / 3); for (unsigned k = 0; k < c; k++) t.emplace_back([&] { CoInitializeEx(0, COINIT_MULTITHREADED); SetThreadPriority(GetCurrentThread(), THREAD_PRIORITY_BELOW_NORMAL); for (size_t j; (j = i++) < n;) f(j); }); for (auto& x : t) x.join(); }

// ---- block formats
static void col565(int c, float* o) { int r = c >> 11, g = c >> 5 & 63, b = c & 31; o[0] = (float)(r << 3 | r >> 2); o[1] = (float)(g << 2 | g >> 4); o[2] = (float)(b << 3 | b >> 2); }
static void dec_block(const u8* s, int f, float o[16][4]) {
    float al[16]; for (float& a : al) a = 255; const u8* c = s;
    if (f == 0x88) { float a[8]; a[0] = s[0]; a[1] = s[1]; if (s[0] > s[1]) for (int i = 1; i < 7; i++) a[i + 1] = (a[0] * (7 - i) + a[1] * i) / 7; else { for (int i = 1; i < 5; i++) a[i + 1] = (a[0] * (5 - i) + a[1] * i) / 5; a[6] = 0; a[7] = 255; }
        u64 b = 0; memcpy(&b, s + 2, 6); for (int i = 0; i < 16; i++) al[i] = a[b >> (3 * i) & 7]; c = s + 8; }
    else if (f == 0x87) { for (int i = 0; i < 16; i++) al[i] = (float)((s[i / 2] >> (4 * (i & 1)) & 15) * 17); c = s + 8; }
    const int c0 = c[0] | c[1] << 8, c1 = c[2] | c[3] << 8; float p[4][4]; col565(c0, p[0]); col565(c1, p[1]); for (auto& x : p) x[3] = 255;
    if (c0 > c1 || f != 0x86) for (int k = 0; k < 3; k++) { p[2][k] = (2 * p[0][k] + p[1][k]) / 3; p[3][k] = (p[0][k] + 2 * p[1][k]) / 3; } else { for (int k = 0; k < 3; k++) { p[2][k] = (p[0][k] + p[1][k]) / 2; p[3][k] = 0; } p[3][3] = 0; }
    u32 b; memcpy(&b, c + 4, 4); for (int i = 0; i < 16; i++) { const float* q = p[b >> (2 * i) & 3]; for (int k = 0; k < 3; k++) o[i][k] = q[k]; o[i][3] = f == 0x86 ? q[3] : al[i]; } }
static Img decode(const Tex& t) { const int f = t.fmt & 0x9F, bb = f == 0x86 ? 8 : 16, bw = max(1, (t.w + 3) / 4); Img m; m.size(t.w, t.h);
    for (int y = 0; y < t.h; y += 4) for (int x = 0; x < t.w; x += 4) { float b[16][4]; dec_block(&t.raw[(size_t)(y / 4 * bw + x / 4) * bb], f, b); for (int j = 0; j < 4 && y + j < t.h; j++) for (int i = 0; i < 4 && x + i < t.w; i++) memcpy(m.at(x + i, y + j), b[j * 4 + i], 16); } return m; }
static inline int q565(const float* c) { int r = (int)(min(max(c[0], 0.f), 255.f) * 31 / 255 + .5f), g = (int)(min(max(c[1], 0.f), 255.f) * 63 / 255 + .5f), b = (int)(min(max(c[2], 0.f), 255.f) * 31 / 255 + .5f); return r << 11 | g << 5 | b; }
static float try_cols(const float (*p)[4], const bool* clear, int c0, int c1, bool three, u32& idx) {
    float q[4][3]; col565(c0, q[0]); col565(c1, q[1]); int n = three ? 3 : 4; for (int k = 0; k < 3; k++) { if (three) q[2][k] = (q[0][k] + q[1][k]) / 2; else { q[2][k] = (2 * q[0][k] + q[1][k]) / 3; q[3][k] = (q[0][k] + 2 * q[1][k]) / 3; } }
    float e = 0; idx = 0; for (int i = 0; i < 16; i++) { if (clear[i]) { idx |= 3u << (2 * i); continue; } float b = 1e30f; int bi = 0; for (int j = 0; j < n; j++) { float d0 = p[i][0] - q[j][0], d1 = p[i][1] - q[j][1], d2 = p[i][2] - q[j][2], d = d0 * d0 * .3f + d1 * d1 * .59f + d2 * d2 * .11f; if (d < b) { b = d; bi = j; } } e += b; idx |= (u32)bi << (2 * i); } return e; }
static void enc_color(const float (*p)[4], u8* o, bool allow_clear) {
    bool cl[16]; int nc = 0; for (int i = 0; i < 16; i++) nc += cl[i] = allow_clear && p[i][3] < 128; if (nc == 16) { memset(o, 0, 4); memset(o + 4, 0xFF, 4); return; }
    const bool three = nc > 0; float m[3] = { 0, 0, 0 }; for (int i = 0; i < 16; i++) if (!cl[i]) for (int k = 0; k < 3; k++) m[k] += p[i][k]; for (float& x : m) x /= 16 - nc;
    float c[6] = { 0 }; for (int i = 0; i < 16; i++) if (!cl[i]) { float a = p[i][0] - m[0], b = p[i][1] - m[1], d = p[i][2] - m[2]; c[0] += a * a; c[1] += a * b; c[2] += a * d; c[3] += b * b; c[4] += b * d; c[5] += d * d; }
    float v[3] = { .58f, .58f, .58f }; for (int k = 0; k < 8; k++) { float a = c[0] * v[0] + c[1] * v[1] + c[2] * v[2], b = c[1] * v[0] + c[3] * v[1] + c[4] * v[2], d = c[2] * v[0] + c[4] * v[1] + c[5] * v[2], l = sqrtf(a * a + b * b + d * d); if (l < 1e-6f) break; v[0] = a / l; v[1] = b / l; v[2] = d / l; }
    float lo = 1e30f, hi = -1e30f; for (int i = 0; i < 16; i++) if (!cl[i]) { float t = (p[i][0] - m[0]) * v[0] + (p[i][1] - m[1]) * v[1] + (p[i][2] - m[2]) * v[2]; lo = min(lo, t); hi = max(hi, t); }
    float A[3], B[3]; for (int k = 0; k < 3; k++) { A[k] = m[k] + v[k] * (hi - (hi - lo) / 32); B[k] = m[k] + v[k] * (lo + (hi - lo) / 32); }
    float best = 1e30f; int b0 = 0, b1 = 0; u32 bi = 0;
    for (int it = 0; it < 5; it++) { int c0 = q565(A), c1 = q565(B); if (three ? c0 > c1 : c0 < c1) swap(c0, c1);
        u32 ix; bool t3 = three || c0 == c1; float e = try_cols(p, cl, c0, c1, t3, ix); if (e < best) { best = e; b0 = c0; b1 = c1; bi = ix; } else if (it) break; if (c0 == c1) break;
        float aa = 0, ab = 0, bb = 0, x[3] = { 0 }, y[3] = { 0 }; static const float w4[4] = { 1, 0, 2.f / 3, 1.f / 3 }, w3[4] = { 1, 0, .5f, 0 };   // least squares for these indices
        for (int i = 0; i < 16; i++) if (!cl[i]) { float w = (t3 ? w3 : w4)[ix >> (2 * i) & 3], z = 1 - w; aa += w * w; ab += w * z; bb += z * z; for (int k = 0; k < 3; k++) { x[k] += w * p[i][k]; y[k] += z * p[i][k]; } }
        float d = aa * bb - ab * ab; if (fabsf(d) < 1e-6f) break; for (int k = 0; k < 3; k++) { A[k] = (x[k] * bb - y[k] * ab) / d; B[k] = (y[k] * aa - x[k] * ab) / d; } }
    o[0] = (u8)b0; o[1] = (u8)(b0 >> 8); o[2] = (u8)b1; o[3] = (u8)(b1 >> 8); memcpy(o + 4, &bi, 4); }
static void enc_alpha(const float (*p)[4], u8* o) { float lo = 255, hi = 0; for (int i = 0; i < 16; i++) { lo = min(lo, p[i][3]); hi = max(hi, p[i][3]); } int a = (int)(hi + .5f), b = (int)(lo + .5f); o[0] = (u8)a; o[1] = (u8)b; u64 x = 0;
    if (a > b) for (int i = 0; i < 16; i++) { int j = (int)((a - p[i][3]) * 7 / (a - b) + .5f); j = min(max(j, 0), 7); u64 c = j == 0 ? 0 : j == 7 ? 1 : (u64)j + 1; x |= c << (3 * i); } memcpy(o + 2, &x, 6); }
static void encode(Img& m, int f, vector<u8>& out) { for (int y = 0; y < m.h; y += 4) for (int x = 0; x < m.w; x += 4) { float b[16][4]; for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) memcpy(b[j * 4 + i], m.at(min(x + i, m.w - 1), min(y + j, m.h - 1)), 16);
        u8 o[16]; if (f == 0x86) enc_color(b, o, true); else { if (f == 0x88) enc_alpha(b, o); else { u64 v = 0; for (int i = 0; i < 16; i++) v |= (u64)(int)(min(max(b[i][3], 0.f), 255.f) / 17 + .5f) << (4 * i); memcpy(o, &v, 8); } enc_color(b, o + 8, false); } out.insert(out.end(), o, o + (f == 0x86 ? 8 : 16)); } }

// ---- PNG by Windows
static bool png_write(const string& f, const vector<u8>& rgb, int w, int h) { IWICImagingFactory* k = 0; IWICStream* s = 0; IWICBitmapEncoder* e = 0; IWICBitmapFrameEncode* r = 0; WCHAR p[1024]; MultiByteToWideChar(CP_UTF8, 0, f.c_str(), -1, p, 1024); GUID g = GUID_WICPixelFormat24bppBGR;
    bool ok = SUCCEEDED(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&k))) && SUCCEEDED(k->CreateStream(&s)) && SUCCEEDED(s->InitializeFromFilename(p, GENERIC_WRITE)) && SUCCEEDED(k->CreateEncoder(GUID_ContainerFormatPng, 0, &e)) && SUCCEEDED(e->Initialize(s, WICBitmapEncoderNoCache)) && SUCCEEDED(e->CreateNewFrame(&r, 0)) && SUCCEEDED(r->Initialize(0)) && SUCCEEDED(r->SetSize(w, h)) && SUCCEEDED(r->SetPixelFormat(&g)) && SUCCEEDED(r->WritePixels(h, w * 3, (UINT)rgb.size(), (BYTE*)rgb.data())) && SUCCEEDED(r->Commit()) && SUCCEEDED(e->Commit());
    if (r) r->Release(); if (e) e->Release(); if (s) s->Release(); if (k) k->Release(); return ok; }
static bool png_read(const string& f, vector<u8>& rgb, int& w, int& h) { IWICImagingFactory* k = 0; IWICBitmapDecoder* d = 0; IWICBitmapFrameDecode* r = 0; IWICFormatConverter* c = 0; UINT a = 0, b = 0; WCHAR p[1024]; MultiByteToWideChar(CP_UTF8, 0, f.c_str(), -1, p, 1024);
    bool ok = SUCCEEDED(CoCreateInstance(CLSID_WICImagingFactory, 0, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(&k))) && SUCCEEDED(k->CreateDecoderFromFilename(p, 0, GENERIC_READ, WICDecodeMetadataCacheOnDemand, &d)) && SUCCEEDED(d->GetFrame(0, &r)) && SUCCEEDED(k->CreateFormatConverter(&c)) && SUCCEEDED(c->Initialize(r, GUID_WICPixelFormat24bppBGR, WICBitmapDitherTypeNone, 0, 0, WICBitmapPaletteTypeCustom)) && SUCCEEDED(c->GetSize(&a, &b));
    if (ok) { w = a; h = b; rgb.resize((size_t)a * b * 3); ok = SUCCEEDED(c->CopyPixels(0, a * 3, (UINT)rgb.size(), rgb.data())); } if (c) c->Release(); if (r) r->Release(); if (d) d->Release(); if (k) k->Release(); return ok; }

// ---- pictures
static bool tiles(Img& m, bool x) { double e = 0, n = 0; const int L = x ? m.h : m.w, W = x ? m.w : m.h; for (int i = 0; i < L; i++) for (int k = 0; k < 3; k++) { auto P = [&](int q) { return x ? m.at(q, i)[k] : m.at(i, q)[k]; }; e += fabs(P(0) - P(W - 1)); n += (fabs(P(0) - P(1)) + fabs(P(W - 2) - P(W - 1)) + fabs(P(W / 2) - P(W / 2 - 1))) / 3; } return e < 2.5 * n + 2.0 * L; }
static inline int idx(int i, int n, bool wrap) { if (wrap) return ((i % n) + n) % n; return i < 0 ? 0 : i >= n ? n - 1 : i; }
static bool normal_map(const Tex& t, Img& m) { double s[3] = { 0 }; for (size_t i = 0; i < m.p.size(); i += 4) for (int k = 0; k < 3; k++) s[k] += m.p[i + k]; const double n = m.p.size() / 4.0; string l = t.name; for (char& c : l) c = (char)tolower(c); return l.find("_n.") != string::npos && s[2] / n > 190 && fabs(s[0] / n - 128) < 30 && fabs(s[1] / n - 128) < 30; }
static float cub(float x) { x = fabsf(x); return x < 1 ? 1.5f * x * x * x - 2.5f * x * x + 1 : x < 2 ? -.5f * x * x * x + 2.5f * x * x - 4 * x + 2 : 0; }
static Img enlarge(Img& m, int s, bool wx, bool wy) { Img a, o; a.size(m.w * s, m.h); o.size(m.w * s, m.h * s); vector<float> W(s * 5); for (int i = 0; i < s; i++) { float f = (i + .5f) / s - .5f; for (int k = 0; k < 5; k++) W[i * 5 + k] = cub(f - (k - 2)); }
    for (int y = 0; y < m.h; y++) for (int x = 0; x < a.w; x++) { float* d = a.at(x, y); const int b = x / s; const float* w = &W[x % s * 5]; for (int k = 0; k < 5; k++) { const float* q = m.at(idx(b + k - 2, m.w, wx), y); for (int c = 0; c < 4; c++) d[c] += q[c] * w[k]; } }
    for (int y = 0; y < o.h; y++) { const int b = y / s; const float* w = &W[y % s * 5]; for (int k = 0; k < 5; k++) { const float* q = a.at(0, idx(b + k - 2, m.h, wy)); float* d = o.at(0, y); for (int i = 0; i < o.w * 4; i++) d[i] += q[i] * w[k]; } } return o; }
static Img half(Img& m) { Img o; o.size(max(1, m.w / 2), max(1, m.h / 2)); for (int y = 0; y < o.h; y++) for (int x = 0; x < o.w; x++) { float* d = o.at(x, y); const int X = min(2 * x + 1, m.w - 1), Y = min(2 * y + 1, m.h - 1); for (int c = 0; c < 4; c++) d[c] = (m.at(2 * x, 2 * y)[c] + m.at(X, 2 * y)[c] + m.at(2 * x, Y)[c] + m.at(X, Y)[c]) / 4; } return o; }
static void renorm(Img& m, Img& r) { for (size_t i = 0; i < m.p.size(); i += 4) { float x = m.p[i] / 127.5f - 1, y = m.p[i + 1] / 127.5f - 1, z = m.p[i + 2] / 127.5f - 1, l = sqrtf(x * x + y * y + z * z); if (l < .05f) continue; const float a = r.p[i] / 127.5f - 1, b = r.p[i + 1] / 127.5f - 1, c = r.p[i + 2] / 127.5f - 1; l /= sqrtf(a * a + b * b + c * c); m.p[i] = (x / l + 1) * 127.5f; m.p[i + 1] = (y / l + 1) * 127.5f; m.p[i + 2] = (z / l + 1) * 127.5f; } }
static void bleed(Img& m) {   // colour under clear texels comes from their neighbours: no dark rims after enlarging
    vector<u8> k((size_t)m.w * m.h); size_t n = 0; for (size_t i = 0; i < k.size(); i++) n += k[i] = m.p[i * 4 + 3] >= 8; if (!n || n == k.size()) return;
    for (int it = 0; it < 24; it++) { vector<u8> z = k; bool any = false; for (int y = 0; y < m.h; y++) for (int x = 0; x < m.w; x++) if (!k[(size_t)y * m.w + x]) { float s[3] = { 0 }; int c = 0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { int a = idx(x + i, m.w, true), b = idx(y + j, m.h, true); if (k[(size_t)b * m.w + a]) { for (int q = 0; q < 3; q++) s[q] += m.at(a, b)[q]; c++; } } if (c) { for (int q = 0; q < 3; q++) m.at(x, y)[q] = s[q] / c; z[(size_t)y * m.w + x] = 1; any = true; } } k = z; if (!any) break; } }
static bool alpha_says(Img& m) { float lo = 255, hi = 0; for (size_t i = 3; i < m.p.size(); i += 4) { lo = min(lo, m.p[i]); hi = max(hi, m.p[i]); } return hi - lo > 8; }
static u8 b8(float x) { return (u8)(min(max(x, 0.f), 255.f) + .5f); }

#include "remaster.h"
static float det() { static const float v = getenv("DETALHE") ? (float)atof(getenv("DETALHE")) : .5f; return v; }
// dir may be several folders, "a;b": the first that has the picture. <sha>.jpg comes from the diffusion upscaler
static bool pic_read(const string& dirs, const string& sha, int alpha, vector<u8>& c, int& w, int& h, bool* dif = nullptr) { for (size_t a = 0; a <= dirs.size();) { size_t e = dirs.find(';', a); if (e == string::npos) e = dirs.size(); const string d = dirs.substr(a, e - a); a = e + 1; for (int j = alpha ? 1 : 0; j < 2; j++) { const string f = d + "/" + sha + (alpha ? "_a.png" : j ? ".png" : ".jpg"); if (GetFileAttributesA(f.c_str()) != INVALID_FILE_ATTRIBUTES && png_read(f, c, w, h)) { if (dif) *dif = !j; return true; } } } return false; }
// the upscaler's picture, cut to size, with the broad colours of the original put back; g = how much of it (the rest is the plain enlargement)
static bool build(const Tex& t, const string& dir, Img& out, float g, Img* plain, bool* diffused = nullptr) { bool dif = false;
    Img src = decode(t); const bool wx = tiles(src, true), wy = tiles(src, false), nm = normal_map(t, src), al = alpha_says(src); Img a = src; if (al) bleed(a);
    Img base = enlarge(a, 4, wx, wy); for (int pass = 0; pass < (al ? 2 : 1); pass++) { vector<u8> c; int w, h; if (!pic_read(dir, t.sha, pass, c, w, h, pass ? nullptr : &dif) || w != (t.w + 2 * PAD) * 4 || h != (t.h + 2 * PAD) * 4) return false;
        if (!pass) out.size(t.w * 4, t.h * 4); for (int y = 0; y < out.h; y++) for (int x = 0; x < out.w; x++) { const u8* q = &c[((size_t)(y + PAD * 4) * w + x + PAD * 4) * 3]; float* d = out.at(x, y); if (pass) d[3] = (q[0] + q[1] + q[2]) / 3.f; else { d[0] = q[2]; d[1] = q[1]; d[2] = q[0]; d[3] = 255; } }
        // what the picture shows past its right and lower edges is what must follow them: fade it in at the left and at the top, so that no seam is left
        const int B = PAD * 4 - 8; auto Q = [&](int x, int y, float* o) { const u8* q = &c[((size_t)(y + PAD * 4) * w + x + PAD * 4) * 3]; if (pass) o[3] = (q[0] + q[1] + q[2]) / 3.f; else { o[0] = q[2]; o[1] = q[1]; o[2] = q[0]; } };
        for (int ax = 0; ax < 2; ax++) if (ax ? wy : wx) for (int y = 0; y < (ax ? B : out.h); y++) for (int x = 0; x < (ax ? out.w : B); x++) { float o[4] = { 0, 0, 0, 255 }; const float u = ((ax ? y : x) + .5f) / B, k = u * u * (3 - 2 * u); Q(ax ? x : x + out.w, ax ? y + out.h : y, o); float* d = out.at(x, y); for (int i = pass ? 3 : 0; i < (pass ? 4 : 3); i++) d[i] = o[i] * (1 - k) + d[i] * k; } }
    if (diffused) *diffused = dif;
    Img lo = half(out); lo = half(lo); Img df; df.size(t.w, t.h); for (size_t i = 0; i < lo.p.size(); i++) lo.p[i] = a.p[i] - lo.p[i];   // what enlarging changed, blurred
    for (int y = 0; y < t.h; y++) for (int x = 0; x < t.w; x++) { float* d = df.at(x, y); for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) { static const float K[5] = { 1 / 16.f, 4 / 16.f, 6 / 16.f, 4 / 16.f, 1 / 16.f }; const float* q = lo.at(idx(x + i, t.w, wx), idx(y + j, t.h, wy)); const float w = K[i + 2] * K[j + 2]; for (int c = 0; c < 4; c++) d[c] += q[c] * w; } }
    const float kd = dif ? 0.f : det(); if (!nm) for (size_t i = 0; i < df.p.size(); i++) if ((i & 3) != 3) df.p[i] += (lo.p[i] - df.p[i]) * kd;
    Img ud = enlarge(df, 4, wx, wy); for (size_t i = 0; i < out.p.size(); i++) { const int c = i & 3; if (c == 3 && !al) { out.p[i] = 255; continue; } out.p[i] = min(max((out.p[i] + ud.p[i]) * g + base.p[i] * (1 - g), 0.f), 255.f); }
    if (nm) renorm(out, base); if (plain) { *plain = base; } return true; }

#pragma pack(push, 1)
struct Rec { u64 key, off; u32 bytes; uint16_t w, h, gw, gh; u8 fmt, levels; uint16_t z0; u32 z1; };
#pragma pack(pop)
// the entries whose data is all there
static vector<Rec> index_read(const char* index, const char* pack, u64& end) { vector<u8> b = slurp(index); vector<Rec> r(b.size() / sizeof(Rec)); if (!r.empty()) memcpy(r.data(), b.data(), r.size() * sizeof(Rec)); WIN32_FILE_ATTRIBUTE_DATA a = {}; const u64 have = GetFileAttributesExA(pack, GetFileExInfoStandard, &a) ? (u64)a.nFileSizeHigh << 32 | a.nFileSizeLow : 0;
    vector<Rec> k; for (Rec& x : r) if (x.bytes && x.off >= 16 && x.off + x.bytes <= have) { k.push_back(x); end = max(end, x.off + x.bytes); } return k; }
static bool safe(FILE* f) { return !ferror(f) && !fflush(f) && !_commit(_fileno(f)); }

int main(int n, char** v) {
    if (n == 4 && !strcmp(v[1], "fecha")) { u64 end = 0; map<u64, Rec> E; for (Rec& x : index_read(v[3], v[2], end)) E[x.key] = x; FILE* f = fopen(v[2], "r+b"); if (!f || E.empty()) return printf("nothing to close\n"), 1; u64 first = ~0ull; for (auto& x : E) first = min(first, x.second.off);
        const u32 c = (u32)E.size(), z = 0; if (16 + (u64)c * sizeof(Rec) > first) return printf("the table does not fit\n"), 1; fwrite("IFTEXHD1", 1, 8, f); fwrite(&c, 4, 1, f); fwrite(&z, 4, 1, f); for (auto& x : E) fwrite(&x.second, sizeof(Rec), 1, f);
        const bool ok = safe(f); fclose(f); printf("%u textures, %.0f MB\n", c, end / 1e6); return !ok; }
    if (n < 5) return printf("see the head of texhd.cpp\n"), 1; const string cmd = v[1], raw = v[2]; vector<Tex> T = load(raw, v[3]); atomic<int> bad{0}, done{0}; mutex mu; CoInitializeEx(0, COINIT_MULTITHREADED); if (cmd == "grupos") { for (Tex& t : T) { const Kind k = kind_of(t.name); printf("%s %u\n", t.sha.c_str(), k.m == M_FAR ? 0u : k.seed); } return 0; } if (cmd != "pacote" && cmd != "remaster" && cmd != "acrescenta") CreateDirectoryA(v[n > 5 ? 5 : 4], 0);
    if (cmd == "preparar") { par(T.size(), [&](size_t i) { Tex& t = T[i]; t.raw = slurp(raw + "/" + t.sha + ".tex"); Img m = decode(t); const bool wx = tiles(m, true), wy = tiles(m, false), al = alpha_says(m); if (al) bleed(m); const int W = t.w + 2 * PAD, H = t.h + 2 * PAD;
            for (int a = 0; a < (al ? 2 : 1); a++) { vector<u8> o((size_t)W * H * 3); for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { const float* q = m.at(idx(x - PAD, t.w, wx), idx(y - PAD, t.h, wy)); u8* d = &o[((size_t)y * W + x) * 3]; for (int k = 0; k < 3; k++) d[k] = b8(a ? q[3] : q[2 - k]); } if (!png_write(string(v[4]) + "/" + t.sha + (a ? "_a.png" : ".png"), o, W, H)) bad++; } done++; }); printf("%d prepared, %d failed\n", (int)done, (int)bad); return bad != 0; }
    if (cmd == "ver") { par(T.size(), [&](size_t i) { Tex& t = T[i]; t.raw = slurp(raw + "/" + t.sha + ".tex"); Img o, p; if (!build(t, v[4], o, n > 6 ? (float)atof(v[6]) : 1.f, &p)) { bad++; return; } vector<u8> e; encode(o, t.fmt & 0x9F, e); Tex z = t; z.w *= 4; z.h *= 4; z.raw = e; Img r = decode(z); const int w = min(o.w, 1024), h = min(o.h, 1024); vector<u8> b((size_t)w * 2 * h * 3);
            for (int y = 0; y < h; y++) for (int x = 0; x < 2 * w; x++) { const float* q = x < w ? p.at(x, y) : r.at(x - w, y); static const bool A = getenv("VER_ALFA"); for (int k = 0; k < 3; k++) b[((size_t)y * 2 * w + x) * 3 + k] = b8(A ? q[3] : q[2 - k]); } png_write(string(v[5]) + "/" + t.name + "_" + t.sha.substr(0, 6) + ".png", b, 2 * w, h); }); printf("%zu, %d failed\n", T.size(), (int)bad); return 0; }
    const bool more = cmd == "acrescenta" && n > 7; if (cmd == "remaster" || cmd == "verr" || more) {   // texhd remaster <raw> <list> <folders of pictures a;b> <out.pak> <list of colour only>      texhd verr <raw> <list> <folders> <out folder>
        lin_init(); struct Grp { int w = 0, h = 0; Tex col{}; }; map<u32, Grp> G; for (Tex& t : T) { const Kind k = kind_of(t.name); if (k.k == 'x') continue; Grp& g = G[k.seed]; g.w = max(g.w, t.w * 4); g.h = max(g.h, t.h * 4); if (k.k == 'c' && t.w * t.h > g.col.w * g.col.h) g.col = t; }
        const string dirs = v[4];
        auto make = [&](Tex& t, Img& o, bool& nm, bool& al, Img* plain) { t.raw = slurp(raw + "/" + t.sha + ".tex"); if (t.raw.empty()) return false; const Kind k = kind_of(t.name); Img src = decode(t); nm = normal_map(t, src); al = alpha_says(src); bool dif = false; if (!build(t, dirs, o, 1.f, plain, &dif)) return false; const Grp g = G[k.seed]; Fld d; bool has = false;
            if ((k.k == 'n' && nm) || k.k == 's') if (g.col.w) { Tex c = g.col; c.raw = slurp(raw + "/" + c.sha + ".tex"); Img ci; bool cd = false; if (!c.raw.empty() && (long long)c.w * t.h == (long long)c.h * t.w && build(c, dirs, ci, 1.f, nullptr, &cd)) { Img cs = decode(c); d = drawing(ci, o.w, o.h, tiles(cs, true), tiles(cs, false)); has = true; } }
            remaster(o, k, g.w, g.h, nm, 4, has ? &d : nullptr, dif); return true; };
        if (cmd == "verr") { par(T.size(), [&](size_t i) { Tex& t = T[i]; Img o, p; bool nm, al; if (!make(t, o, nm, al, &p)) { bad++; return; } vector<u8> e; encode(o, t.fmt & 0x9F, e); Tex z = t; z.w *= 4; z.h *= 4; z.raw = e; Img r = decode(z); const int w = min(o.w, 1024), h = min(o.h, 1024); vector<u8> b((size_t)w * 2 * h * 3);
                for (int y = 0; y < h; y++) for (int x = 0; x < 2 * w; x++) { const float* q = x < w ? p.at(x, y) : r.at(x - w, y); for (int k = 0; k < 3; k++) b[((size_t)y * 2 * w + x) * 3 + k] = b8(q[2 - k]); } png_write(string(v[5]) + "/" + t.name + "_" + t.sha.substr(0, 6) + ".png", b, 2 * w, h); }); printf("%zu, %d failed\n", T.size(), (int)bad); return 0; }
#pragma pack(push, 1)
        typedef Rec Ent;
#pragma pack(pop)
        const float SH = s_env("NITIDEZ", .3f); map<u64, Ent> E; const string tmp = string(v[5]) + ".dados"; FILE* f; u64 at = 0; atomic<bool> full{false}; vector<Ent> fresh;
        if (more) { at = 16 + (u64)atoi(v[7]) * sizeof(Ent); const vector<Ent> had = index_read(v[6], v[5], at); for (const Ent& x : had) E[x.key] = x;
            if (had.size() * sizeof(Ent) != slurp(v[6]).size()) { const string t = string(v[6]) + ".tmp"; FILE* g = fopen(t.c_str(), "wb"); if (!g || fwrite(had.data(), sizeof(Ent), had.size(), g) != had.size() || !safe(g)) return printf("disk full\n"), 1; fclose(g); MoveFileExA(t.c_str(), v[6], MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH); }   // a line cut in half by a power cut
            f = fopen(v[5], "r+b"); if (!f) f = fopen(v[5], "w+b"); if (!f || _chsize_s(_fileno(f), at) || _fseeki64(f, at, SEEK_SET)) return printf("disk full\n"), 1; }
        else f = fopen(tmp.c_str(), "wb"); if (!f) return 1; const size_t n1 = T.size(); if (n > 6 && !more) { vector<Tex> C = load(raw, v[6]); T.insert(T.end(), C.begin(), C.end()); }
        par(T.size(), [&](size_t i) { Tex& t = T[i]; Img o; bool nm = false, al = false; const int F = t.fmt & 0x9F, sc = i < n1 ? 4 : 1; if (full) return;
            if (more) { t.raw = slurp(raw + "/" + t.sha + ".tex"); const u64 key = XXH3_64bits(t.raw.data(), min(t.raw.size(), (size_t)max(1, (t.w + 3) / 4) * max(1, (t.h + 3) / 4) * (F == 0x86 ? 8 : 16))); lock_guard<mutex> k(mu); if (E.count(key)) { done++; return; } }
            if (sc == 4) { if (!make(t, o, nm, al, nullptr)) { bad++; return; } } else { t.raw = slurp(raw + "/" + t.sha + ".tex"); if (t.raw.empty()) { bad++; return; } o = decode(t); nm = normal_map(t, o); al = alpha_says(o); const Kind k = kind_of(t.name); if (nm || k.k != 'c') return; remaster(o, k, o.w, o.h, false, 1, nullptr, false); }
            const bool two = t.lv == 1 && sc == 4; const int lv = sc == 1 ? t.lv : t.lv + (two ? 1 : 2), first = sc == 1 ? 0 : two ? 1 : 2; if (two) o = smaller(o, nm, SH); vector<u8> d; Ent e = {}; e.w = (uint16_t)o.w; e.h = (uint16_t)o.h; size_t ro = 0; Tex g = t;
            for (int l = 0; l < lv; l++) { if (l) o = smaller(o, nm, l == 1 ? SH * .6f : SH); if (l >= first && al) { g.w = max(1, t.w >> (l - first)); g.h = max(1, t.h >> (l - first)); const size_t nb = (size_t)max(1, (g.w + 3) / 4) * max(1, (g.h + 3) / 4) * (F == 0x86 ? 8 : 16); if (ro + nb <= t.raw.size()) { g.raw.assign(t.raw.begin() + ro, t.raw.begin() + ro + nb); Img a = decode(g); if (a.w == o.w && a.h == o.h) for (size_t q = 3; q < a.p.size(); q += 4) o.p[q] = a.p[q]; } ro += nb; } encode(o, F, d); }
            const size_t l0 = (size_t)max(1, (t.w + 3) / 4) * max(1, (t.h + 3) / 4) * (F == 0x86 ? 8 : 16); e.key = XXH3_64bits(t.raw.data(), l0); e.bytes = (u32)d.size(); e.gw = (uint16_t)t.w; e.gh = (uint16_t)t.h; e.fmt = (u8)F; e.levels = (u8)lv;
            lock_guard<mutex> k(mu); if (E.count(e.key)) return; e.off = at; at += d.size(); if (fwrite(d.data(), 1, d.size(), f) != d.size()) { full = true; return; } E[e.key] = e; fresh.push_back(e); vector<u8>().swap(t.raw); if (++done % 200 == 0) printf("%d\n", (int)done), fflush(stdout); });
        if (more) { if (full || !safe(f)) return printf("disk full\n"), 1; fclose(f); if (!fresh.empty()) { f = fopen(v[6], "ab"); if (!f || fwrite(fresh.data(), sizeof(Ent), fresh.size(), f) != fresh.size() || !safe(f)) return printf("disk full\n"), 1; fclose(f); } printf("%zu new, %d failed\n", fresh.size(), (int)bad); return 0; }
        if (full) return printf("disk full\n"), 1; fclose(f); f = fopen(v[5], "wb"); FILE* r = fopen(tmp.c_str(), "rb"); if (!f || !r) return 1; const u32 c = (u32)E.size(), z = 0; fwrite("IFTEXHD1", 1, 8, f); fwrite(&c, 4, 1, f); fwrite(&z, 4, 1, f); const u64 b0 = 16 + (u64)c * sizeof(Ent); for (auto& x : E) { x.second.off += b0; fwrite(&x.second, sizeof(Ent), 1, f); }
        vector<u8> b(8 << 20); for (size_t k; (k = fread(b.data(), 1, b.size(), r)) > 0;) if (fwrite(b.data(), 1, k, f) != k) return printf("disk full\n"), 1; fclose(r); const bool ok = !fclose(f); remove(tmp.c_str()); printf("%u textures, %.0f MB, %d failed\n", c, (at + b0) / 1e6, (int)bad); return !ok; }
    if (cmd == "pacote") { const float g = n > 6 ? (float)atof(v[6]) : 1.f;
#pragma pack(push, 1)
        struct Ent { u64 key, off; u32 bytes; uint16_t w, h, gw, gh; u8 fmt, levels; uint16_t z0; u32 z1; };
#pragma pack(pop)
        struct Row { Ent e; }; map<u64, Ent> E; string tmp = string(v[5]) + ".dados"; FILE* f = fopen(tmp.c_str(), "wb"); if (!f) return 1; u64 at = 0;
        par(T.size(), [&](size_t i) { Tex& t = T[i]; t.raw = slurp(raw + "/" + t.sha + ".tex"); Img o; if (t.raw.empty() || !build(t, v[4], o, g, nullptr)) { bad++; return; } const int F = t.fmt & 0x9F; const size_t l0 = (size_t)max(1, (t.w + 3) / 4) * max(1, (t.h + 3) / 4) * (F == 0x86 ? 8 : 16);
            vector<u8> d; Img h = half(o); const bool two = t.lv == 1; if (!two) encode(o, F, d); encode(h, F, d); d.insert(d.end(), t.raw.begin(), t.raw.end());   // the game's own levels follow
            Ent e = {}; e.key = XXH3_64bits(t.raw.data(), l0); e.bytes = (u32)d.size(); e.gw = (uint16_t)t.w; e.gh = (uint16_t)t.h; e.w = (uint16_t)(t.w * (two ? 2 : 4)); e.h = (uint16_t)(t.h * (two ? 2 : 4)); e.fmt = (u8)F; e.levels = (u8)(t.lv + (two ? 1 : 2));
            lock_guard<mutex> k(mu); if (E.count(e.key)) return; e.off = at; at += d.size(); fwrite(d.data(), 1, d.size(), f); E[e.key] = e; vector<u8>().swap(t.raw); done++; });
        fclose(f); f = fopen(v[5], "wb"); FILE* r = fopen(tmp.c_str(), "rb"); if (!f || !r) return 1; const u32 c = (u32)E.size(), z = 0; fwrite("IFTEXHD1", 1, 8, f); fwrite(&c, 4, 1, f); fwrite(&z, 4, 1, f); const u64 b0 = 16 + (u64)c * sizeof(Ent); for (auto& x : E) { x.second.off += b0; fwrite(&x.second, sizeof(Ent), 1, f); }
        vector<u8> b(8 << 20); for (size_t k; (k = fread(b.data(), 1, b.size(), r)) > 0;) if (fwrite(b.data(), 1, k, f) != k) return printf("disk full\n"), 1; fclose(r); const bool ok = !fclose(f); remove(tmp.c_str()); printf("%u textures, %.0f MB, %d failed\n", c, (at + b0) / 1e6, (int)bad); return !ok; }
    return 1;
}
