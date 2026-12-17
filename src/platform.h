#pragma once
#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define _WIN32_WINNT 0x0A00
#include <windows.h>
#include <bcrypt.h>
#include <commdlg.h>
#include <shlobj.h>
#include <tlhelp32.h>
#include <array>
#include <cstdio>
#include <cstdarg>
#include <cstring>
#include <cwchar>
#include <string>
#include <vector>
#include <utility>
#include <shellapi.h>
#include "resource.h"
#include "client_layout.h"
#include "package_record.h"

namespace gi {
using Path = std::wstring;

class Handle {
    HANDLE h_ = nullptr;
public:
    explicit Handle(HANDLE h = nullptr) noexcept : h_(h) {}
    Handle(const Handle&) = delete;
    Handle& operator=(const Handle&) = delete;
    Handle(Handle&& other) noexcept : h_(std::exchange(other.h_, nullptr)) {}
    Handle& operator=(Handle&& other) noexcept {
        if (this != &other) reset(std::exchange(other.h_, nullptr));
        return *this;
    }
    ~Handle() { reset(); }
    explicit operator bool() const noexcept { return h_ && h_ != INVALID_HANDLE_VALUE; }
    HANDLE get() const noexcept { return h_; }
    void reset(HANDLE h = nullptr) noexcept {
        if (*this) CloseHandle(h_);
        h_ = h;
    }
};

constexpr wchar_t title[] = L"原神 120 帧 · ARM64";
constexpr wchar_t folder[] = L"Genshin120-ARM64";
constexpr size_t maxPath = 32768;

inline Path join(const Path& dir, const wchar_t* name) {
    return dir + (dir.empty() || dir.back() == L'\\' ? L"" : L"\\") + name;
}
inline Path directory(const Path& file) {
    const auto p = file.find_last_of(L'\\');
    if (p == Path::npos) return {};
    return file.substr(0, p == 2 ? 3 : p);
}
inline bool eq(const wchar_t* a, const wchar_t* b) {
    return CompareStringOrdinal(a, -1, b, -1, TRUE) == CSTR_EQUAL;
}

class Log {
    Handle h;
    Path file;
    bool openAt(const wchar_t* base, bool check) {
        if (!base || !*base) return false;
        const Path dir = join(base, folder);
        if (!CreateDirectoryW(dir.c_str(), nullptr) && GetLastError() != ERROR_ALREADY_EXISTS)
            return false;
        const DWORD attr = GetFileAttributesW(dir.c_str());
        if (attr == INVALID_FILE_ATTRIBUTES || !(attr & FILE_ATTRIBUTE_DIRECTORY)
            || (attr & FILE_ATTRIBUTE_REPARSE_POINT)) return false;
        const Path dest = join(dir, check ? L"check.log" : L"latest.log");
        const DWORD previous = GetFileAttributesW(dest.c_str());
        if (previous != INVALID_FILE_ATTRIBUTES && (previous & FILE_ATTRIBUTE_REPARSE_POINT))
            return false;
        h.reset(CreateFileW(dest.c_str(), GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_DELETE,
                            nullptr, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr));
        if (h) file = dest;
        return static_cast<bool>(h);
    }
public:
    void open(bool check) {
        wchar_t root[MAX_PATH + 1]{};
        if (SUCCEEDED(SHGetFolderPathW(nullptr, CSIDL_LOCAL_APPDATA, nullptr, SHGFP_TYPE_CURRENT, root))
            && openAt(root, check)) return;
        const DWORD n = GetTempPathW(MAX_PATH, root);
        if (n && n < MAX_PATH) openAt(root, check);
    }
    const Path& path() const { return file; }
    void line(const char* fmt, ...) {
        if (!h) return;
        SYSTEMTIME time{};
        GetLocalTime(&time);
        char buf[1024]{};
        const int n = std::snprintf(buf, sizeof(buf), "%04u-%02u-%02u %02u:%02u:%02u.%03u ",
            static_cast<unsigned>(time.wYear), static_cast<unsigned>(time.wMonth),
            static_cast<unsigned>(time.wDay), static_cast<unsigned>(time.wHour),
            static_cast<unsigned>(time.wMinute), static_cast<unsigned>(time.wSecond),
            static_cast<unsigned>(time.wMilliseconds));
        if (n < 0 || static_cast<size_t>(n) >= sizeof(buf) - 4) return;
        va_list args;
        va_start(args, fmt);
        std::vsnprintf(buf+n, sizeof(buf)-static_cast<size_t>(n)-2, fmt, args);
        va_end(args);
        auto len = std::strlen(buf);
        buf[len++] = '\r';
        buf[len++] = '\n';
        DWORD done = 0;
        WriteFile(h.get(), buf, static_cast<DWORD>(len), &done, nullptr);
    }
};

inline Path registeredPath(const Profile& profile, const wchar_t* key, DWORD view) {
    std::vector<wchar_t> path(maxPath, 0);
    DWORD bytes = static_cast<DWORD>(path.size() * sizeof(wchar_t));
    if (RegGetValueW(HKEY_CURRENT_USER, key, L"GameInstallPath", RRF_RT_REG_SZ | view,
                     nullptr, path.data(), &bytes) != ERROR_SUCCESS || !path[0]) return {};
    path.back() = 0;
    Path dir(path.data());
    for (auto& ch : dir) if (ch == L'/') ch = L'\\';
    return join(dir, profile.exe);
}

inline INT_PTR CALLBACK regionDialog(HWND window, UINT msg, WPARAM arg, LPARAM) {
    if (msg == WM_INITDIALOG) return TRUE;
    if (msg == WM_CLOSE) return EndDialog(window, IDCANCEL);
    if (msg != WM_COMMAND || HIWORD(arg) != BN_CLICKED) return FALSE;
    switch (LOWORD(arg)) {
        case IDC_CN: case IDC_GLOBAL: case IDCANCEL:
            return EndDialog(window, LOWORD(arg));
    }
    return FALSE;
}

inline INT_PTR chooseRegion() {
    return DialogBoxParamW(GetModuleHandleW(nullptr), MAKEINTRESOURCEW(IDD_REGION),
                           nullptr, regionDialog, 0);
}

inline const Profile* identify(const Path& path) {
    const auto last = path.find_last_of(L'\\');
    if (last != Path::npos) {
        for (const auto& p : profiles)
            if (eq(path.c_str()+last+1, p.exe)) return &p;
    }
    return nullptr;
}

inline Path filePicker(Region region) {
    std::vector<wchar_t> path(maxPath, 0);
    OPENFILENAMEW ofn{};
    ofn.lStructSize = sizeof(ofn);
    if (region == Region::cn) {
        ofn.lpstrFilter = L"原神国服 (YuanShen.exe)\0YuanShen.exe\0";
        ofn.lpstrTitle = L"请选择国服游戏目录中的 YuanShen.exe";
    } else if (region == Region::global) {
        ofn.lpstrFilter = L"Genshin Impact (GenshinImpact.exe)\0GenshinImpact.exe\0";
        ofn.lpstrTitle = L"请选择国际服游戏目录中的 GenshinImpact.exe";
    } else {
        ofn.lpstrFilter = L"原神 PC 客户端\0YuanShen.exe;GenshinImpact.exe\0"
                          L"原神国服\0YuanShen.exe\0Genshin Impact\0GenshinImpact.exe\0";
        ofn.lpstrTitle = L"请选择国服 YuanShen.exe 或国际服 GenshinImpact.exe";
    }
    ofn.lpstrFile = path.data();
    ofn.nMaxFile = static_cast<DWORD>(path.size());
    ofn.Flags = OFN_FILEMUSTEXIST | OFN_PATHMUSTEXIST | OFN_NOCHANGEDIR | OFN_EXPLORER |
                OFN_HIDEREADONLY | OFN_DONTADDTORECENT;
    return GetOpenFileNameW(&ofn) ? Path(path.data()) : Path();
}

inline bool localClientPath(const Path& path, const Profile& profile) {
    if (path.size() < 4 || path.size() >= maxPath || path[1] != L':' || path[2] != L'\\' ||
        path.find_first_of(L"\"*?", 0) != Path::npos || path.find(L':', 2) != Path::npos)
        return false;
    if (identify(path) != &profile) return false;
    const UINT drive = GetDriveTypeW(path.substr(0, 3).c_str());
    return drive == DRIVE_FIXED || drive == DRIVE_REMOVABLE || drive == DRIVE_RAMDISK;
}

inline bool readMetadata(const Path& path, DWORD limit, std::string& result) {
    Handle f(CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr,
                         OPEN_EXISTING, FILE_FLAG_SEQUENTIAL_SCAN, nullptr));
    LARGE_INTEGER size{};
    if (!f || !GetFileSizeEx(f.get(), &size) || size.QuadPart<=0 || size.QuadPart>limit) return false;
    result.resize(size.LowPart);
    DWORD read=0;
    return ReadFile(f.get(),result.data(),size.LowPart,&read,nullptr) && read==size.LowPart;
}

struct ReadOnlyImage {
    Handle mapping;
    const BYTE* base = nullptr;
    explicit ReadOnlyImage(HANDLE file, DWORD length)
        : mapping(CreateFileMappingW(file,nullptr,PAGE_READONLY,0,0,nullptr)) {
        if (mapping) base = static_cast<const BYTE*>(MapViewOfFile(mapping.get(),FILE_MAP_READ,0,0,length));
    }
    ~ReadOnlyImage() { if (base) UnmapViewOfFile(base); }
};

struct PackageDigest {
    BCRYPT_ALG_HANDLE algorithm = nullptr;
    BCRYPT_HASH_HANDLE hash = nullptr;
    ~PackageDigest() {
        if (hash) BCryptDestroyHash(hash);
        if (algorithm) BCryptCloseAlgorithmProvider(algorithm, 0);
    }
    bool compute(const BYTE* data, DWORD length, std::array<BYTE,16>& digest) {
        if (BCryptOpenAlgorithmProvider(&algorithm, BCRYPT_MD5_ALGORITHM, nullptr, 0)<0 ||
            BCryptCreateHash(algorithm, &hash, nullptr, 0, nullptr, 0, 0)<0) return false;
        // BCrypt accepts a mutable pointer for its input. The file view is read-only.
        while (length) {
            const DWORD chunk=std::min<DWORD>(length,1024*1024);
            if (BCryptHashData(hash,const_cast<BYTE*>(data),chunk,0)<0) return false;
            data+=chunk;
            length-=chunk;
        }
        return BCryptFinishHash(hash,digest.data(),static_cast<ULONG>(digest.size()),0)>=0;
    }
};

enum class Verify {
    good=0, missing=11, alias=12, dataMissing=14, badImage=15, error=16,
    noManifest=35, inconsistent=36, noMatch=37, unsafe=38, ambiguous=39, wrongMetadata=40
};

struct Client {
    Path path;
    Handle file;
    BY_HANDLE_FILE_INFORMATION info{};
    player::Layout layout{};
    const Profile* profile = nullptr;

    Verify verify(const Path& input, const Profile& expected) {
        file.reset();
        path.clear();
        layout={};
        profile=nullptr;
        if (!localClientPath(input,expected)) return Verify::missing;
        file.reset(CreateFileW(input.c_str(), GENERIC_READ, FILE_SHARE_READ, nullptr, OPEN_EXISTING,
                               FILE_FLAG_SEQUENTIAL_SCAN, nullptr));
        if (!file) return Verify::missing;
        if (!GetFileInformationByHandle(file.get(), &info)) return Verify::error;
        if (!info.nFileSizeHigh && info.nFileSizeLow<4096) return Verify::alias;
        if (info.nFileSizeHigh) return Verify::badImage;
        const Path dir=directory(input);
        const auto resources = join(dir,expected.data);
        const auto data = join(resources,L"globalgamemanagers");
        const DWORD flags = GetFileAttributesW(data.c_str());
        std::string metadata;
        if (flags==INVALID_FILE_ATTRIBUTES || (flags & FILE_ATTRIBUTE_DIRECTORY) ||
            !readMetadata(join(resources,L"app.info"),4096,metadata)) return Verify::dataMissing;
        if (!player::matchesInfo(metadata,expected)) return Verify::wrongMetadata;
        player::Package package;
        if (!readMetadata(join(dir,L"pkg_version"),64u*1024u*1024u,metadata) ||
            !player::manifest::parse(metadata,package,expected)) return Verify::noManifest;
        if (info.nFileSizeLow!=package.size) return Verify::inconsistent;
        ReadOnlyImage image(file.get(),package.size);
        if (!image.base) return Verify::error;
        std::array<BYTE,16> digest{};
        if (!PackageDigest().compute(image.base,package.size,digest)) return Verify::error;
        if (digest!=package.md5) return Verify::inconsistent;
        layout=player::inspect(image.base,package.size);
        switch (layout.result) {
            case player::Result::badImage: return Verify::badImage;
            case player::Result::missing: return Verify::noMatch;
            case player::Result::unsafe: return Verify::unsafe;
            case player::Result::ambiguous: return Verify::ambiguous;
            case player::Result::ready: break;
        }
        profile=&expected;
        path=input;
        return Verify::good;
    }
    bool sameFile(const wchar_t* candidate) const {
        Handle other(CreateFileW(candidate, FILE_READ_ATTRIBUTES, FILE_SHARE_READ | FILE_SHARE_WRITE |
                                 FILE_SHARE_DELETE, nullptr, OPEN_EXISTING, 0, nullptr));
        BY_HANDLE_FILE_INFORMATION rhs{};
        return other && GetFileInformationByHandle(other.get(), &rhs) &&
            (info.nFileIndexHigh || info.nFileIndexLow) &&
            info.dwVolumeSerialNumber == rhs.dwVolumeSerialNumber &&
            info.nFileIndexHigh == rhs.nFileIndexHigh && info.nFileIndexLow == rhs.nFileIndexLow &&
            info.nFileSizeHigh == rhs.nFileSizeHigh && info.nFileSizeLow == rhs.nFileSizeLow;
    }
};

enum class Running { no, yes, unknown };
inline Running running() {
    Handle snap(CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0));
    PROCESSENTRY32W pe{};
    pe.dwSize = sizeof(pe);
    if (!snap || !Process32FirstW(snap.get(), &pe)) return Running::unknown;
    do {
        for (const auto& p : profiles) if (eq(pe.szExeFile, p.exe)) return Running::yes;
        if (eq(pe.szExeFile, L"Unlocker_292_p3.exe") ||
            eq(pe.szExeFile, L"UnlockFPS-ARM64.exe") || eq(pe.szExeFile, L"原神解锁帧率ARM64.exe"))
            return Running::yes;
    } while (Process32NextW(snap.get(), &pe));
    return GetLastError() == ERROR_NO_MORE_FILES ? Running::no : Running::unknown;
}
} // namespace gi
