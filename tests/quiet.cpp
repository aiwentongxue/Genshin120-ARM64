// Compiled only in the private test tree. Replace interaction at the dialog boundary.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <commdlg.h>
static BOOL WINAPI fixturePicker(OPENFILENAMEW* picker) {
    const wchar_t path[] = L"C:\\测试 客户端\\目录 含空格\\YuanShen.exe";
    if (!picker || !picker->lpstrFile || picker->nMaxFile < sizeof(path)/sizeof(wchar_t)) return FALSE;
    if (GetFileAttributesW(L"C:\\cancel-picker") != INVALID_FILE_ATTRIBUTES) return FALSE;
    lstrcpyW(picker->lpstrFile, path);
    return TRUE;
}
#define GetOpenFileNameW fixturePicker
#include "platform.h"
static int WINAPI quietDialog(HWND, LPCWSTR, LPCWSTR, UINT) { return IDOK; }
#define MessageBoxW quietDialog
#include "main.cpp"
