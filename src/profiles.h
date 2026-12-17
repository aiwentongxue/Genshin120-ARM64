#pragma once
#include <string_view>

namespace gi {
enum class Region { any, cn, global };

// Only these two PC distributions are supported. Registry values contribute a
// directory, never an executable name, arbitrary command, or a validation rule.
struct Profile {
    Region region;
    const char* tag;
    const wchar_t* label;
    const wchar_t* exe;
    std::string_view manifestName;
    const wchar_t* data;
    std::string_view product;
    const wchar_t* keys[2];
};

inline constexpr Profile profiles[] = {
    {Region::cn, "CN", L"原神国服", L"YuanShen.exe", "yuanshen.exe", L"YuanShen_Data", "原神",
     {LR"(Software\miHoYo\HYP\1_1\hk4e_cn)", nullptr}},
    {Region::global, "Global", L"Genshin Impact（国际服）", L"GenshinImpact.exe",
     "genshinimpact.exe", L"GenshinImpact_Data", "Genshin Impact",
     {LR"(Software\Cognosphere\HYP\1_0\hk4e_global)", LR"(Software\Cognosphere\HYP\1_1\hk4e_global)"}}
};

enum class Mode { launch, pick, inspect, verify };
struct Options {
    Region region = Region::any;
    Mode mode = Mode::launch;
    bool checking() const { return mode == Mode::verify || mode == Mode::inspect; }
    bool manual() const { return mode == Mode::pick || mode == Mode::inspect; }
    bool accepts(const Profile& p) const { return region == Region::any || region == p.region; }

    // Arguments are already split by the Windows command-line parser.
    bool add(std::wstring_view token) {
        if (token == L"--cn" || token == L"--global") {
            if (region != Region::any) return false;
            region = token == L"--cn" ? Region::cn : Region::global;
        } else if (mode != Mode::launch) {
            return false;
        } else if (token == L"--pick") {
            mode = Mode::pick;
        } else if (token == L"--inspect") {
            mode = Mode::inspect;
        } else if (token == L"--verify-client") {
            mode = Mode::verify;
        } else {
            return false;
        }
        return true;
    }
};
} // namespace gi
