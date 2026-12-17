#pragma once
#include <array>
#include <cstdint>
#include <string_view>
#include "profiles.h"

namespace gi::player {
// pkg_version is maintained by the local installer. Its MD5/size pair checks
// consistency with this installation, not the authenticity of a publisher.
struct Package {
    uint32_t size = 0;
    std::array<unsigned char,16> md5{};
};

namespace manifest {
using View = std::string_view;
inline void space(View& s) {
    while (!s.empty() && (s.front()==' ' || s.front()=='\t' || s.front()=='\r')) s.remove_prefix(1);
}
inline bool take(View& s, char c) {
    space(s);
    if (s.empty() || s.front()!=c) return false;
    s.remove_prefix(1);
    return true;
}
inline bool quoted(View& s, View& token) {
    if (!take(s,'"')) return false;
    size_t i = 0;
    for (; i<s.size() && s[i]!='"'; ++i) {
        if (static_cast<unsigned char>(s[i])<0x20) return false;
        if (s[i]=='\\' && ++i==s.size()) return false;
    }
    if (i==s.size()) return false;
    token = s.substr(0,i);
    s.remove_prefix(i+1);
    return true;
}
inline int nibble(char c) {
    if (c>='0' && c<='9') return c-'0';
    if (c>='a' && c<='f') return c-'a'+10;
    if (c>='A' && c<='F') return c-'A'+10;
    return -1;
}
inline bool decimal(View s, uint32_t& result) {
    if (s.empty() || s.front()=='0') return false;
    uint32_t value=0;
    for (char c : s) {
        if (c<'0' || c>'9' || value>(UINT32_MAX-uint32_t(c-'0'))/10u) return false;
        value = value*10u+uint32_t(c-'0');
    }
    result = value;
    return true;
}
inline bool sameName(View v, View name) {
    if (v.size()!=name.size()) return false;
    for (size_t i=0; i<v.size(); ++i) {
        const char c=v[i];
        if ((c>='A' && c<='Z' ? c-'A'+'a' : c)!=name[i]) return false;
    }
    return true;
}
// Only parse the flat, line-delimited record for the selected root executable.
// No manifest paths are opened, and no other fields can specify a target.
inline bool record(View line, Package& pkg, bool& found, View expected) {
    if (!take(line,'{')) return false;
    View name, hash, size;
    bool hasName=false, hasHash=false, hasSize=false;
    do {
        View key, value;
        if (!quoted(line,key) || !take(line,':')) return false;
        space(line);
        const bool string = !line.empty() && line.front()=='"';
        if (string) {
            if (!quoted(line,value)) return false;
        } else {
            const auto n=line.find_first_of(",} \t\r");
            if (n==View::npos || !n) return false;
            value=line.substr(0,n);
            line.remove_prefix(n);
        }
        if (key=="remoteName") {
            if (hasName || !string) return false;
            hasName=true; name=value;
        } else if (key=="md5") {
            if (hasHash || !string) return false;
            hasHash=true; hash=value;
        } else if (key=="fileSize") {
            if (hasSize || string) return false;
            hasSize=true; size=value;
        }
    } while (take(line,','));
    if (!take(line,'}')) return false;
    space(line);
    if (!line.empty() || !hasName) return false;
    if (!sameName(name,expected)) return true;
    if (found || !hasHash || !hasSize || hash.size()!=32 || !decimal(size,pkg.size)) return false;
    for (size_t i=0;i<pkg.md5.size();++i) {
        const int hi=nibble(hash[i*2]), lo=nibble(hash[i*2+1]);
        if (hi<0 || lo<0) return false;
        pkg.md5[i]=static_cast<unsigned char>((hi<<4)|lo);
    }
    found=true;
    return true;
}

inline bool parse(View text, Package& pkg, const Profile& profile) {
    const auto name = profile.manifestName;
    const char initial[] = {name.front(), static_cast<char>(name.front()-'a'+'A')};
    Package candidate;
    bool found=false;
    if (text.substr(0,3)=="\xef\xbb\xbf") text.remove_prefix(3);
    while (!text.empty()) {
        const auto n=text.find('\n');
        const auto line=text.substr(0,n);
        text.remove_prefix(n==View::npos ? text.size() : n+1);
        // Avoid imposing our schema on unrelated asset entries.
        size_t i=0;
        while ((i=line.find_first_of(View(initial,2),i))!=View::npos) {
            if (sameName(line.substr(i,name.size()),name)) {
                if (!record(line,candidate,found,name)) return false;
                break;
            }
            ++i;
        }
    }
    if (!found) return false;
    pkg=candidate;
    return true;
}
} // namespace manifest

inline bool matchesInfo(std::string_view info, const Profile& profile) {
    if (info.substr(0,3)=="\xef\xbb\xbf") info.remove_prefix(3);
    while (!info.empty() && (info.back()=='\n' || info.back()=='\r')) info.remove_suffix(1);
    if (info.substr(0,7)=="miHoYo\n") info.remove_prefix(7);
    else if (info.substr(0,8)=="miHoYo\r\n") info.remove_prefix(8);
    else return false;
    return info==profile.product;
}
} // namespace gi::player
