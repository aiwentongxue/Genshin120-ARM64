#pragma once
#include "platform.h"

namespace gi {
inline const wchar_t* reason(Verify state) {
    switch (state) {
        case Verify::missing: return L"未找到所选版本的 PC 客户端。";
        case Verify::alias: return L"选到了替身或无效文件，请选择实际游戏目录中的主程序。";
        case Verify::dataMissing: return L"缺少与客户端配套的游戏资源，请检查安装目录。";
        case Verify::wrongMetadata: return L"游戏标识和客户端版本不匹配，请检查所属服务器和安装目录。";
        case Verify::badImage: return L"请选择原神 Windows x64 版的游戏主程序。";
        case Verify::noManifest: return L"安装清单 pkg_version 缺失或异常，请在启动器中检查游戏完整性。";
        case Verify::inconsistent: return L"主程序与清单不符，请等待更新完成或在启动器中修复游戏。";
        case Verify::noMatch: return L"当前客户端的帧率位置无法识别，请暂时通过官方启动器进入游戏。";
        case Verify::unsafe: return L"帧率数据未通过检查，已停止启动。";
        case Verify::ambiguous: return L"无法确认唯一的帧率位置，已停止启动。";
        case Verify::error: return L"无法检查客户端文件，请确认文件可读取。";
        case Verify::good: return L"检查通过。";
    }
    return L"客户端检查失败。";
}

// Keep the verified executable open until launch. The two registry views and
// multiple HoYoPlay keys can point to one installation or to different copies.
struct Discovery {
    std::vector<Client> valid;
    Verify failure = Verify::missing;

    size_t count(Region region) const {
        return std::count_if(valid.begin(), valid.end(), [region](const Client& item) {
            return item.profile->region == region;
        });
    }

    void scan(const Options& options, Log& log) {
        std::vector<Path> seen;
        for (const auto& profile : profiles) {
            if (!options.accepts(profile)) continue;
            for (const auto key : profile.keys) {
                if (!key) continue;
                for (DWORD view : {RRF_SUBKEY_WOW6464KEY, RRF_SUBKEY_WOW6432KEY}) {
                    const Path path = registeredPath(profile, key, view);
                    if (!localClientPath(path,profile) ||
                        std::find(seen.begin(), seen.end(), path) != seen.end()) continue;
                    seen.push_back(path);
                    if (std::any_of(valid.begin(), valid.end(), [&](const Client& item) {
                        return item.profile == &profile && item.sameFile(path.c_str());
                    })) continue;
                    Client item;
                    const auto state = item.verify(path, profile);
                    log.line("%s source=registry result=%d", profile.tag, static_cast<int>(state));
                    if (state == Verify::good) {
                        log.line("Verified %s PC x64; drive=%c; pkg_version=match; integer_refs=%u float_refs=%u unique=1",
                                 profile.tag, static_cast<char>(path[0]), item.layout.integerRefs, item.layout.floatRefs);
                        valid.push_back(std::move(item));
                    } else if (failure == Verify::missing || failure == Verify::alias) {
                        if (state != Verify::missing) failure = state;
                    }
                }
            }
            log.line("%s valid=%zu", profile.tag, count(profile.region));
        }
    }
};
} // namespace gi
