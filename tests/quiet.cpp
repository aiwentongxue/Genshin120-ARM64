// Test binary only. Supply file choices and click buttons on our own real
// dialog resource. No global input, external window search or real game paths.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <commdlg.h>
#include "resource.h"
#include <cwchar>

static bool marker(const wchar_t* name) {
    return GetFileAttributesW(name) != INVALID_FILE_ATTRIBUTES;
}
static BOOL WINAPI fixturePicker(OPENFILENAMEW* picker) {
    if (!picker || !picker->lpstrFile || marker(L"C:\\cancel-picker")) return FALSE;
    const wchar_t* path = marker(L"C:\\picker-global")
        ? LR"(C:\测试 客户端\国际服 目录\GenshinImpact.exe)"
        : LR"(C:\测试 客户端\目录 含空格\YuanShen.exe)";
    if (picker->nMaxFile <= std::wcslen(path)) return FALSE;
    lstrcpyW(picker->lpstrFile, path);
    return TRUE;
}

static DLGPROC original;
static INT_PTR CALLBACK testDialog(HWND window, UINT message, WPARAM w, LPARAM l) {
    const auto result = original(window, message, w, l);
    if (message == WM_INITDIALOG) {
        wchar_t cn[80]{}, global[80]{};
        GetDlgItemTextW(window, IDC_CN, cn, 80);
        GetDlgItemTextW(window, IDC_GLOBAL, global, 80);
        if (std::wcscmp(cn,L"原神国服") || std::wcscmp(global,L"Genshin Impact（国际服）") ||
            !GetDlgItem(window,IDCANCEL)) {
            EndDialog(window,-1);
            return TRUE;
        }
        const int button = marker(L"C:\\choose-cn") ? IDC_CN :
                           marker(L"C:\\choose-global") ? IDC_GLOBAL : IDCANCEL;
        PostMessageW(GetDlgItem(window,button), BM_CLICK, 0, 0);
    }
    return result;
}
static INT_PTR WINAPI scriptedDialog(HINSTANCE instance, LPCWSTR name, HWND parent,
                                     DLGPROC callback, LPARAM param) {
    original = callback;
    return DialogBoxParamW(instance, name, parent, testDialog, param);
}
#define GetOpenFileNameW fixturePicker
#define DialogBoxParamW scriptedDialog
#include "platform.h"
static int WINAPI quietDialog(HWND, LPCWSTR, LPCWSTR, UINT) { return IDOK; }
#define MessageBoxW quietDialog
#include "main.cpp"
