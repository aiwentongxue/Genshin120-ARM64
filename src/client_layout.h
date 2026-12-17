#pragma once
// Offline recognition of the CN x64 player only. Never take a version, RVA, PID
// or pattern from the registry, package manifest, user options, or the network.
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace gi::cn {
inline constexpr wchar_t name[] = L"YuanShen.exe";
enum class Result { badImage, missing, unsafe, ambiguous, ready };

struct Layout {
    Result result = Result::badImage;
    uint32_t imageSize = 0;
    uint32_t frameLimit = 0;
    uint32_t integerRefs = 0;
    uint32_t floatRefs = 0;
};

namespace detail {
using Byte = unsigned char;
inline uint16_t u16(const Byte* p) {
    return static_cast<uint16_t>(p[0] | (uint16_t(p[1]) << 8));
}
inline uint32_t u32(const Byte* p) {
    return u16(p) | (uint32_t(u16(p+2)) << 16);
}
inline bool fits(size_t pos, size_t len, size_t end) {
    return pos <= end && len <= end-pos;
}
struct Section {
    uint32_t base, size, offset, raw;
    size_t initialized() const { return std::min(size,raw); }
    size_t mapped() const { return std::max(size,raw); }
    bool overlaps(const Section& other) const {
        const bool disk = raw && other.raw && size_t(offset) < size_t(other.offset)+other.raw
                           && size_t(other.offset) < size_t(offset)+raw;
        const bool memory = base < other.base+other.mapped() && other.base < base+mapped();
        return disk || memory;
    }
};
} // namespace detail

// Both known instruction forms reference the frame cap via a signed, relative
// displacement. Multiple sites are expected if they refer to the very same int.
// Reject the entire file on a conflicting reference, even across the two forms.
inline Layout inspect(const unsigned char* bytes, size_t length) noexcept {
    using namespace detail;
    Layout out;
    if (!bytes || length < 64 || length > UINT32_MAX || u16(bytes) != 0x5a4d) return out;
    const size_t h = u32(bytes+60);
    if (h < 64 || !fits(h,24,length)) return out;
    const auto nt = bytes+h;
    const auto count = u16(nt+6), optional = u16(nt+20);
    if (u32(nt) != 0x4550 || u16(nt+4) != 0x8664 || (u16(nt+22)&0x2002) != 2 ||
        count < 2 || count > 96 || optional < 112 || !fits(h+24,optional,length)) return out;
    const auto opt = nt+24;
    if (u16(opt) != 0x20b || u16(opt+68) != 2) return out; // PE32+ GUI
    const uint32_t span = u32(opt+56), headers = u32(opt+60), entry = u32(opt+16);
    const size_t table = h+24+optional;
    if (!span || headers > length || headers > span || !fits(table,count*40u,headers)) return out;
    Section sections[96]{};
    const Section *code = nullptr, *data = nullptr;
    for (unsigned i = 0; i < count; ++i) {
        const auto s = bytes+table+i*40u;
        const auto flags = u32(s+36);
        auto& part = sections[i];
        part = {u32(s+12),u32(s+8),u32(s+20),u32(s+16)};
        if (part.base < headers || !fits(part.base,part.mapped(),span) ||
            (part.raw && (part.offset < headers || !fits(part.offset,part.raw,length)))) return out;
        for (unsigned j = 0; j < i; ++j) if (part.overlaps(sections[j])) return out;
        if (std::memcmp(s,".text\0\0",8) == 0) {
            if (code || (flags & 0xe0000020u) != 0x60000020u) return out;
            code = &part;
        } else if (std::memcmp(s,".data\0\0",8) == 0) {
            if (data || (flags & 0xe0000060u) != 0xc0000040u) return out;
            data = &part;
        }
    }
    if (!code || !data || data->initialized() < 4 || entry < code->base ||
        entry-code->base >= code->initialized()) return out;
    out.imageSize = span;
    out.result = Result::missing;
    const auto text = bytes+code->offset;
    const size_t n = code->initialized();
    uint32_t unique = 0;
    for (size_t i = 0; i+10 <= n; ++i) {
        const auto p = text+i;
        unsigned next;
        // xiaonian233/genshin-fps-unlock dbdd2a1 and PR #61 (2bc468a).
        if (p[0]==0x8b && p[1]==0x0d && p[6]==0xeb && p[8]==0x33 && p[9]==0xc0) {
            next = 6;
            ++out.integerRefs;
        } else if (p[0]==0x66 && i+14 <= n && p[1]==0x0f && p[2]==0x6e && p[3]==0x0d &&
                   std::memcmp(p+8,"\x0f\x57\xc0\x0f\x5b\xc9",6)==0) {
            next = 8;
            ++out.floatRefs;
        } else continue;
        const uint32_t rel = u32(p+next-4);
        const int64_t delta = rel < 0x80000000u ? int64_t(rel) : int64_t(rel)-0x100000000LL;
        const int64_t field = int64_t(code->base)+int64_t(i)+next+delta;
        if (field < data->base || field % 4 != 0 ||
            !fits(size_t(field-data->base),4,data->initialized()) ||
            u32(bytes+data->offset+size_t(field-data->base)) != UINT32_MAX) {
            out.result = Result::unsafe;
            return out;
        }
        if (unique && unique != field) {
            out.result = Result::ambiguous;
            return out;
        }
        unique = static_cast<uint32_t>(field);
    }
    if (unique) {
        out.frameLimit = unique;
        out.result = Result::ready;
    }
    return out;
}
} // namespace gi::cn
