// Adapted from xiaonian233/genshin-fps-unlock, revision dbdd2a1. See LICENSE.
// Release target: a native Windows ARM64 GUI program. No injected code or DLLs.
#include "platform.h"
#include "limit.h"

#if !defined(_M_ARM64) && !defined(__aarch64__)
#error The launcher must be compiled for Windows ARM64.
#endif

namespace gi {
static_assert(sizeof(void*) == 8 && sizeof(int) == 4);

class Launcher {
    const bool checking;
    Log log;
    Handle singleton;
    Client client;
    Handle child;
    DWORD pid = 0;
    uintptr_t image = 0;

    int fail(int code, const wchar_t* message, DWORD error = 0) {
        log.line("STOP code=%d win32=%lu", code, error);
        if (!checking) {
            Path text(message);
            if (error) text += L"\n系统错误码 " + std::to_wstring(error);
            if (!log.path().empty()) text += L"\n\n日志\n" + log.path();
            MessageBoxW(nullptr, text.c_str(), title, MB_OK | MB_ICONWARNING | MB_SETFOREGROUND);
        }
        return code;
    }
    int findClient() {
        const Path fromRegistry = registeredPath();
        auto state = client.verify(fromRegistry);
        log.line("HYP hk4e_cn source=registry result=%d", static_cast<int>(state));
        if (!checking && (state == Verify::missing || state == Verify::alias ||
                          state == Verify::dataMissing)) {
            const auto manual = filePicker();
            if (manual.empty()) {
                const auto error = CommDlgExtendedError();
                if (error) return fail(13, L"无法打开文件选择窗口。请检查米哈游启动器中的游戏路径。", error);
                log.line("Selection cancelled. No game started.");
                return 10;
            }
            state = client.verify(manual);
            log.line("source=picker result=%d", static_cast<int>(state));
        }
        switch (state) {
            case Verify::missing: return fail(11, L"未找到国服客户端。请选中游戏目录里的 YuanShen.exe。");
            case Verify::alias: return fail(12, L"选到了替身或无效文件。请选择游戏目录里的 YuanShen.exe。");
            case Verify::dataMissing: return fail(14, L"未找到配套的 YuanShen_Data 游戏资源。请检查安装目录。");
            case Verify::badImage: return fail(15, L"客户端文件结构不符。请选择国服 PC 版的 YuanShen.exe。");
            case Verify::noManifest: return fail(35, L"安装清单 pkg_version 缺失或无法识别。请在米哈游启动器中检查游戏完整性。");
            case Verify::inconsistent: return fail(36, L"客户端与安装清单不一致。请等待更新完成，或在米哈游启动器中检查游戏完整性。");
            case Verify::noMatch: return fail(37, L"当前客户端的帧率位置无法识别。请暂时通过米哈游启动器进入游戏。");
            case Verify::unsafe: return fail(38, L"帧率数据未通过检查。为避免误改，已停止启动。");
            case Verify::ambiguous: return fail(39, L"找到了不同的帧率位置，无法确认唯一目标。已停止启动。");
            case Verify::error: return fail(16, L"无法检查客户端文件。请确认该文件可读取。");
            case Verify::good: break;
        }
        log.line("Verified CN PC x64; drive=%c; pkg_version=match; integer_refs=%u float_refs=%u unique=1",
                 static_cast<char>(client.path[0]), client.layout.integerRefs, client.layout.floatRefs);
        return 0;
    }
    int launch() {
        const Running status = running();
        if (status == Running::yes)
            return fail(20, L"原神或其他解锁器正在运行。请正常退出后再启动，已有进程不会被关闭。");
        if (status == Running::unknown)
            return fail(21, L"暂时无法确认原神是否已在运行。为避免重复启动，请稍后重试。");
        STARTUPINFOW startup{};
        startup.cb = sizeof(startup);
        PROCESS_INFORMATION pi{};
        Path cmd = L"\"" + client.path + L"\"";
        Path cwd = directory(client.path);
        if (!CreateProcessW(client.path.c_str(), cmd.data(), nullptr, nullptr, FALSE, 0,
                            nullptr, cwd.c_str(), &startup, &pi))
            return fail(22, L"无法启动原神。请检查是否在 CrossOver Preview 的 ARM64 容器中运行。", GetLastError());
        CloseHandle(pi.hThread);
        child.reset(pi.hProcess);
        pid = pi.dwProcessId;
        log.line("Started own child pid=%lu (Windows)", pid);
        return 0;
    }
    bool confirmImage() {
        // Only the process handle received directly from CreateProcessW is ever used.
        // The launch file is kept open without write sharing until this check finishes.
        std::vector<wchar_t> exe(maxPath, 0);
        DWORD size = static_cast<DWORD>(exe.size());
        if (!QueryFullProcessImageNameW(child.get(), 0, exe.data(), &size) ||
            !client.sameFile(exe.data())) return false;
        Handle snapshot(CreateToolhelp32Snapshot(TH32CS_SNAPMODULE, pid));
        MODULEENTRY32W module{};
        module.dwSize = sizeof(module);
        if (!snapshot || !Module32FirstW(snapshot.get(), &module)) return false;
        do {
            if (module.th32ProcessID != pid || !eq(module.szModule, cn::name)) continue;
            if (!module.modBaseAddr || module.modBaseSize != client.layout.imageSize ||
                !client.sameFile(module.szExePath)) {
                SetLastError(ERROR_BAD_EXE_FORMAT);
                return false;
            }
            image = reinterpret_cast<uintptr_t>(module.modBaseAddr);
            return true;
        } while (Module32NextW(snapshot.get(), &module));
        return false;
    }
    bool permittedData() const {
        if (client.layout.result != cn::Result::ready || !image || image > UINTPTR_MAX - client.layout.imageSize) return false;
        const auto address = image + client.layout.frameLimit;
        MEMORY_BASIC_INFORMATION info{};
        if (!VirtualQueryEx(child.get(), reinterpret_cast<const void*>(address), &info, sizeof(info)))
            return false;
        const auto lo = reinterpret_cast<uintptr_t>(info.BaseAddress);
        return info.State == MEM_COMMIT && info.Type == MEM_IMAGE &&
            reinterpret_cast<uintptr_t>(info.AllocationBase) == image &&
            (info.Protect == PAGE_READWRITE || info.Protect == PAGE_WRITECOPY) &&
            lo <= address && info.RegionSize >= sizeof(int) && address - lo <= info.RegionSize - sizeof(int);
    }
    bool readCap(int& value) const {
        SIZE_T count = 0;
        const auto field = reinterpret_cast<const void*>(image + client.layout.frameLimit);
        return ReadProcessMemory(child.get(), field, &value, sizeof(value), &count) && count == sizeof(value);
    }
    int stopped(int code, const wchar_t* message, DWORD err = 0) {
        if (WaitForSingleObject(child.get(), 0) == WAIT_OBJECT_0) {
            log.line("Game exited while polling.");
            return 0;
        }
        return fail(code, message, err);
    }
    int watch() {
        const ULONGLONG until = GetTickCount64() + 50000;
        DWORD last = 0;
        while (!confirmImage()) {
            last = GetLastError();
            if (WaitForSingleObject(child.get(), 100) != WAIT_TIMEOUT)
                return fail(23, L"原神在初始化时退出，尚未设置帧率上限。");
            if (GetTickCount64() >= until)
                return fail(24, L"无法核对原神主程序，已停止控制。游戏可继续运行。", last);
        }
        client.file.reset();
        log.line("Confirmed child file identity and main module.");
        const auto started = GetTickCount64();
        auto nextReport = started + 30000;
        unsigned changes = 0;
        int previous = -999;
        bool confirmed = false;
        while (true) {
            const DWORD wait = WaitForSingleObject(child.get(), previous == -999 ? 0 : 250);
            if (wait == WAIT_OBJECT_0) {
                DWORD exitCode = 0;
                GetExitCodeProcess(child.get(), &exitCode);
                log.line("Game closed exit=%lu confirmed=%d writes=%u", exitCode, confirmed, changes);
                if (!confirmed) return fail(25, L"原神在帧率上限生效前退出。");
                return 0;
            }
            if (wait != WAIT_TIMEOUT) return fail(26, L"无法确认游戏进程状态，已停止控制。", GetLastError());
            if (!permittedData()) return stopped(30, L"帧率数据区校验失败，已停止控制。游戏可继续运行。");
            int value = 0;
            if (!readCap(value)) return stopped(31, L"无法读取帧率上限，已停止控制。游戏可继续运行。", GetLastError());
            const auto action = limiter::decide(value);
            if (action == limiter::Action::reject) {
                log.line("Unexpected cap=%d", value);
                return stopped(32, L"游戏返回的帧率上限不在已验证范围内，已停止控制。");
            }
            if (action == limiter::Action::set) {
                // Avoid racing initialization/scene switches. No protection changes or retries on denial.
                if (!permittedData()) return stopped(30, L"帧率数据区已变化，已停止控制。");
                int again = 0;
                if (!readCap(again)) return stopped(31, L"无法复核帧率上限，已停止控制。", GetLastError());
                if (again != value) { previous = value; continue; }
                SIZE_T done = 0;
                constexpr int limit = limiter::target;
                if (!WriteProcessMemory(child.get(), reinterpret_cast<void*>(image + client.layout.frameLimit),
                                        &limit, sizeof(limit), &done) || done != sizeof(limit))
                    return stopped(33, L"系统拒绝设置帧率上限，已停止控制。游戏可继续运行。", GetLastError());
                int actual = 0;
                if (!readCap(actual) || actual != limit)
                    return stopped(34, L"帧率上限回读未通过，已停止控制。游戏可继续运行。");
                ++changes;
                if (changes <= 10 || changes % 100 == 0)
                    log.line("Cap %d -> %d verified; writes=%u", value, actual, changes);
                value = actual;
            }
            if (value != previous) {
                if (value == -1) log.line("Waiting: cap not initialized (-1).");
                if (value == limiter::target) {
                    confirmed = true;
                    log.line("Active: cap=120. Not a measurement of rendered FPS.");
                }
            }
            const auto now = GetTickCount64();
            if (now >= nextReport) {
                log.line("Sample cap=%d writes=%u elapsed_s=%llu", value, changes, (now - started) / 1000);
                nextReport = now + 30000;
            }
            previous = value;
        }
    }

public:
    explicit Launcher(bool check) : checking(check) {}
    int run() {
        if (!checking) {
            SetLastError(0);
            singleton.reset(CreateMutexW(nullptr, FALSE, L"Local\\Genshin120ARM64_CN_v1"));
            const auto error = GetLastError();
            if (!singleton) return fail(17, L"无法确认解锁器运行状态。", error);
            if (error == ERROR_ALREADY_EXISTS) return fail(18, L"原神 120 帧解锁器已经在运行，无需重复启动。");
        }
        log.open(checking);
        log.line("Genshin120 ARM64 1.1.0 check=%d", checking);
        const int verify = findClient();
        if (verify || checking) return verify;
        const int started = launch();
        return started ? started : watch();
    }
};
} // namespace gi

int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR args, int) {
    // CrossOver's own wine wrapper consumes "--check". Use an unambiguous switch.
    const bool check = args && gi::eq(args, L"--verify-client");
    if (args && *args && !check) {
        MessageBoxW(nullptr, L"请直接运行程序，无需填写启动参数。帧率上限固定为 120。", gi::title,
                    MB_OK | MB_ICONINFORMATION);
        return 2;
    }
    try {
        return gi::Launcher(check).run();
    } catch (...) {
        if (!check) MessageBoxW(nullptr, L"解锁器遇到异常，已停止控制。", gi::title, MB_OK | MB_ICONERROR);
        return 99;
    }
}
