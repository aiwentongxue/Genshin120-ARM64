// Adapted from xiaonian233/genshin-fps-unlock, revision dbdd2a1. See LICENSE.
// Release target: a native Windows ARM64 GUI program. No injected code or DLLs.
#include "discovery.h"
#include "limit.h"

#if !defined(_M_ARM64) && !defined(__aarch64__)
#error The launcher must be compiled for Windows ARM64.
#endif

namespace gi {
static_assert(sizeof(void*) == 8 && sizeof(int) == 4);

class Launcher {
    const Options options;
    Log log;
    Handle cnLock, globalLock;
    Client client;
    Handle child;
    DWORD pid = 0;
    uintptr_t image = 0;

    int fail(int code, const wchar_t* message, DWORD error = 0) {
        log.line("STOP code=%d win32=%lu", code, error);
        if (options.mode != Mode::verify) {
            Path text(message);
            text += L"\n返回代码 " + std::to_wstring(code);
            if (error) text += L"\n系统错误码 " + std::to_wstring(error);
            if (!log.path().empty()) text += L"\n\n日志\n" + log.path();
            MessageBoxW(nullptr, text.c_str(), title, MB_OK | MB_ICONWARNING | MB_SETFOREGROUND);
        }
        return code;
    }
    int cancel() {
        log.line("Selection cancelled. No game started.");
        return 10;
    }
    int selectFile(Region region) {
        const Path manual = filePicker(region);
        if (manual.empty()) {
            const auto error = CommDlgExtendedError();
            return error ? fail(13, L"无法打开文件选择窗口。", error) : cancel();
        }
        const auto* profile = identify(manual);
        if (!profile || (region != Region::any && region != profile->region))
            return fail(41, L"所选文件不符合启动选项，请检查客户端文件名和所属服务器。");
        const auto state = client.verify(manual, *profile);
        log.line("%s source=picker result=%d", profile->tag, static_cast<int>(state));
        if (state != Verify::good) return fail(static_cast<int>(state), reason(state));
        return 0;
    }
    int findClient() {
        if (options.manual()) return selectFile(options.region);
        Discovery found;
        found.scan(options, log);
        if (options.mode == Mode::verify) {
            if (found.valid.empty()) return fail(static_cast<int>(found.failure), reason(found.failure));
            return 0;
        }
        if (found.valid.empty()) {
            if (found.failure != Verify::missing && found.failure != Verify::alias) {
                Path warning = reason(found.failure);
                warning += L"\n\n点击“确定”手动选择其他安装目录，或点击“取消”退出。";
                if (MessageBoxW(nullptr, warning.c_str(), title,
                                MB_OKCANCEL | MB_ICONWARNING | MB_SETFOREGROUND) != IDOK) return cancel();
            }
            return selectFile(options.region);
        }
        Region region = found.valid.front().profile->region;
        if (found.count(Region::cn) && found.count(Region::global)) {
            const auto choice = chooseRegion();
            if (choice == -1) return fail(13, L"无法打开选服窗口，请使用 --cn 或 --global。", GetLastError());
            if (choice != IDC_CN && choice != IDC_GLOBAL) return cancel();
            region = choice == IDC_CN ? Region::cn : Region::global;
        }
        // If more than one installation of this edition is valid, don't guess.
        if (found.count(region) != 1) return selectFile(region);
        for (auto& item : found.valid) {
            if (item.profile->region != region) continue;
            client = std::move(item);
            return 0;
        }
        return fail(11, reason(Verify::missing));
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
            if (module.th32ProcessID != pid || !eq(module.szModule, client.profile->exe)) continue;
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
        if (client.layout.result != player::Result::ready || !image || image > UINTPTR_MAX - client.layout.imageSize) return false;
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

    int acquire(Handle& lock, const wchar_t* name) {
        SetLastError(0);
        lock.reset(CreateMutexW(nullptr, FALSE, name));
        const auto error = GetLastError();
        if (!lock) return fail(17, L"无法确认解锁器运行状态。", error);
        if (error == ERROR_ALREADY_EXISTS) return fail(18, L"解锁器已经在运行，无需重复启动。");
        return 0;
    }

public:
    explicit Launcher(Options opt) : options(opt) {}
    int run() {
        if (!options.checking()) {
            // Also interoperate with both single-edition launchers in the same bottle.
            if (int code = acquire(cnLock, L"Local\\Genshin120ARM64_CN_v1")) return code;
            if (int code = acquire(globalLock, L"Local\\Genshin120ARM64_Global_v1")) return code;
        }
        log.open(options.checking());
        log.line("Genshin120 ARM64 1.2.0-rc.1 check=%d", options.checking());
        const int verify = findClient();
        if (verify || options.mode == Mode::verify) return verify;
        log.line("Selected %s", client.profile->tag);
        if (options.mode == Mode::inspect) {
            Path text = client.profile->label;
            text += L"\n本地文件检查通过。未启动游戏，未修改帧率。\n\n";
            text += client.path;
            text += L"\n\n实际帧率和运行兼容性仍需进入游戏验证。";
            MessageBoxW(nullptr, text.c_str(), title, MB_OK | MB_ICONINFORMATION | MB_SETFOREGROUND);
            return 0;
        }
        const int started = launch();
        return started ? started : watch();
    }
};
} // namespace gi

int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR, int) {
    gi::Options options;
    bool silent = false;
    try {
        int count = 0;
        auto argv = CommandLineToArgvW(GetCommandLineW(), &count);
        if (!argv || count < 1) return 2;
        bool valid = true;
        for (int i = 1; i < count; ++i) {
            CharLowerBuffW(argv[i], static_cast<DWORD>(std::wcslen(argv[i])));
            if (gi::eq(argv[i], L"--verify-client")) silent = true;
            if (!options.add(argv[i])) valid = false;
        }
        LocalFree(argv);
        if (!valid) {
            if (!silent) MessageBoxW(nullptr,
                L"参数留空即可自动识别。帧率上限固定为 120。\n\n"
                L"--cn  国服       --global  国际服\n"
                L"--pick  手选并启动\n--inspect  手选并仅检查\n--verify-client  静默检查安装记录\n\n"
                L"可指定一个服务器和一种运行方式。", gi::title, MB_OK | MB_ICONINFORMATION);
            return 2;
        }
        return gi::Launcher(options).run();
    } catch (...) {
        if (!silent) MessageBoxW(nullptr, L"解锁器遇到异常，已停止控制。", gi::title, MB_OK | MB_ICONERROR);
        return 99;
    }
}
