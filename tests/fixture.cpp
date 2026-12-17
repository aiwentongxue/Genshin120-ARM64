// Self-contained x64 test application. No game assets, network or process access.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <cstdio>
#include <cstring>

struct Record {
    volatile int before;
    volatile int cap;
    volatile int after;
};
static_assert(sizeof(Record) == 12);
extern "C" {
__declspec(dllexport) Record fixtureSentinels = { 111222, -1, 333444 };
}

// Two ordinary conversions of this test program's own cap. Present only in the
// x64 fixture, never compiled into the ARM64 program. A second build omits them.
static void sample() {
#ifdef SAMPLE_LAYOUT
    __asm__ volatile ("movd %0, %%xmm1\n\t"
                      "xorps %%xmm0, %%xmm0\n\t"
                      "cvtdq2ps %%xmm1, %%xmm1"
                      : : "m"(fixtureSentinels.cap) : "xmm0","xmm1");
#endif
}
static bool marker(const wchar_t* f) { return GetFileAttributesW(f) != INVALID_FILE_ATTRIBUTES; }
static void report(const char* event) {
    if (auto f = std::fopen("result.txt","a")) {
        std::fprintf(f, "%s cap=%d guards=%d,%d priority=%lu\n", event, fixtureSentinels.cap,
            fixtureSentinels.before, fixtureSentinels.after, GetPriorityClass(GetCurrentProcess()));
        std::fclose(f);
    }
}
static bool waitCap() {
    for (int i = 0; i < 200; ++i) {
        if (fixtureSentinels.cap == 120) return true;
        Sleep(25);
    }
    return false;
}
int WINAPI WinMain(HINSTANCE, HINSTANCE, LPSTR, int) {
    sample();
    if (marker(L"exit-early")) return 67;
    report("begin");
    Sleep(750);
    if (fixtureSentinels.cap != -1) { report("bad-sentinel"); return 2; }
    if (marker(L"reject")) {
        fixtureSentinels.cap = 77;
        Sleep(1500);
        report("invalid-preserved");
        return fixtureSentinels.cap == 77 ? 0 : 3;
    }
    const int steps[] = {60, 45, 30, 60};
    for (int cap : steps) {
        fixtureSentinels.cap = cap;
        if (!waitCap()) { report("timeout"); return 4; }
        report("verified");
        if (fixtureSentinels.before != 111222 || fixtureSentinels.after != 333444 ||
            GetPriorityClass(GetCurrentProcess()) != NORMAL_PRIORITY_CLASS) return 5;
        Sleep(450);
        fixtureSentinels.cap = -1;
        Sleep(400);
        if (fixtureSentinels.cap != -1) { report("bad-sentinel"); return 6; }
    }
    fixtureSentinels.cap = 120;
    sample();
    Sleep(450);
    report("finished");
    return marker(L"exit-nonzero") ? 65 : 0;
}
