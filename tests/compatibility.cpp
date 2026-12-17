// Synthetic, non-runnable byte arrays only. No game or Windows installation needed.
#include "client_layout.h"
#include "package_record.h"
#include "limit.h"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

using namespace gi::player;
using namespace gi;
using Buffer = std::vector<unsigned char>;
static int passed=0;
static void expect(bool truth, const char* why) {
    if (!truth) { std::fprintf(stderr,"FAIL %s\n",why); std::exit(1); }
    ++passed;
    std::printf("PASS %s\n",why);
}

constexpr uint32_t nt=0x80, opt=nt+24, code=opt+240, data=code+40;
static void w(Buffer& b, size_t at, uint32_t n, int count=4) {
    for(int i=0; i<count; ++i) b.at(at+i)=static_cast<unsigned char>(n>>(8*i));
}
static Buffer sample(uint32_t text=0x1000, uint32_t fields=0x3000) {
    Buffer b(0x600);
    w(b,0,0x5a4d,2); w(b,60,nt); w(b,nt,0x4550);
    w(b,nt+4,0x8664,2); w(b,nt+6,2,2); w(b,nt+20,240,2); w(b,nt+22,0x22,2);
    w(b,opt,0x20b,2); w(b,opt+16,text); w(b,opt+56,std::max(text,fields)+4096);
    w(b,opt+60,0x200); w(b,opt+68,2,2);
    std::memcpy(b.data()+code,".text",5); std::memcpy(b.data()+data,".data",5);
    for (auto s : {code,data}) {
        w(b,s+8,512); w(b,s+12,s==code?text:fields); w(b,s+16,512);
        w(b,s+20,s==code?0x200:0x400); w(b,s+36,s==code?0x60000020:0xc0000040);
    }
    w(b,0x410,UINT32_MAX); w(b,0x414,UINT32_MAX);
    return b;
}
static void reference(Buffer& b, bool newer, uint32_t pos=0, uint32_t offset=16) {
    static constexpr unsigned char integer[]={0x8b,0x0d,0,0,0,0,0xeb,0x0a,0x33,0xc0};
    static constexpr unsigned char fp[]={0x66,0x0f,0x6e,0x0d,0,0,0,0,0x0f,0x57,0xc0,0x0f,0x5b,0xc9};
    const uint32_t next=newer?8:6;
    const auto loc=detail::u32(b.data()+code+12)+pos;
    const auto target=detail::u32(b.data()+data+12)+offset;
    std::memcpy(b.data()+0x200+pos,newer?fp:integer,newer?sizeof(fp):sizeof(integer));
    w(b,0x200+pos+next-4,target-loc-next);
}
static Layout analyze(const Buffer& b) { return inspect(b.data(),b.size()); }
static bool rejected(const Buffer& b, Result result) {
    const auto layout=analyze(b);
    return layout.result==result && !layout.frameLimit;
}
static void executable() {
    auto b=sample();
    expect(rejected(b,Result::missing),"no match, no default");
    reference(b,false);
    expect(analyze(b).frameLimit==0x3010 && analyze(b).integerRefs==1,"legacy reference alone");
    reference(b,true,47);
    expect(analyze(b).frameLimit==0x3010 && analyze(b).floatRefs==1,"both forms agree");
    reference(b,true,91,20);
    expect(rejected(b,Result::ambiguous),"distinct valid targets rejected");
    b=sample(0x9000,0x2000);
    reference(b,true,8); reference(b,true,498);
    expect(analyze(b).frameLimit==0x2010 && analyze(b).floatRefs==2,"negative displacement, last byte, same target");
    reference(b,false,200,20);
    expect(rejected(b,Result::ambiguous),"cross-form disagreement rejected");
    b=sample(); reference(b,true,56,17);
    expect(rejected(b,Result::unsafe),"misaligned field");
    reference(b,true,56,512);
    expect(rejected(b,Result::unsafe),"field beyond data");
    reference(b,true,56,16); w(b,0x410,60);
    expect(rejected(b,Result::unsafe),"wrong initialization sentinel");
    w(b,0x410,UINT32_MAX); w(b,data+16,16);
    expect(rejected(b,Result::unsafe),"virtual tail outside file-backed data");
    b=sample(); reference(b,true); w(b,0x204,0x80000000u);
    expect(rejected(b,Result::unsafe),"negative target outside image");
    w(b,0x204,0x7fffffffu);
    expect(rejected(b,Result::unsafe),"positive target outside image");
    b=sample(); reference(b,true,0,508); w(b,0x5fc,UINT32_MAX);
    expect(analyze(b).frameLimit==0x31fc,"last complete field");
    w(b,code+8,13);
    expect(rejected(b,Result::missing),"ignore pattern across end of code section");
    for (unsigned pos=0;pos<14;++pos) {
        if (pos>=4 && pos<8) continue;
        b=sample(); reference(b,true); b[0x200+pos]^=1;
        if (!rejected(b,Result::missing)) std::abort();
    }
    expect(true,"every fixed byte of new reference checked");
    const auto bad=[](unsigned off, uint32_t value) {
        auto v=sample(); reference(v,true); w(v,off,value);
        return rejected(v,Result::badImage);
    };
    expect(bad(60,UINT32_MAX) && bad(0,42) && bad(nt,0),"invalid DOS or PE header");
    expect(bad(nt+4,0x2aa64) && bad(nt+22,0x020b2022) && bad(opt+68,3),"non-x64, DLL or console");
    expect(bad(nt+6,97) && bad(opt+60,128),"invalid section table");
    expect(bad(opt+56,0x3001) && bad(data+12,0xfffffff0),"image bounds and overflow");
    expect(bad(data+20,0x300) && bad(data+12,0x1100),"overlapping file or image sections");
    expect(bad(data+36,0xe0000040) && bad(data+36,0x40000040) && bad(code+36,0xe0000020),
           "executable data, read-only data or writable code");
    b=sample(); reference(b,false,502);
    for (size_t len=0;len<b.size();++len)
        if (inspect(b.data(),len).result==Result::ready) std::abort();
    expect(analyze(b).frameLimit==0x3010,"all truncations refused, exact end accepted");
    for (uint32_t i=0;i<256;++i) {
        const auto offset=(i%128)*4;
        const auto fields=0x2000+i*4096;
        auto v=sample(0x1000,fields);
        w(v,0x400+offset,UINT32_MAX);
        reference(v,i%2, (i*47)%498,offset);
        if (analyze(v).frameLimit!=fields+offset) std::abort();
    }
    expect(true,"256 varied field and code positions without fixed offsets");
}

static void manifests(const Profile& profile, const Profile& other) {
    std::printf("Testing %s\n",profile.tag);
    const std::string hash="0123456789abcdefABCDEF0123456789";
    const auto rowFor=[&](std::string name) {
        return R"({"fileSize":12345,"remoteName":")"+name+R"(","md5":")"+hash+R"(","hash":"ignored"})";
    };
    const std::string name(profile.manifestName);
    const std::string alt(other.manifestName);
    const auto row=rowFor(name);
    std::string upper=name;
    for (auto& c: upper) if (c>='a' && c<='z') c=c-'a'+'A';
    Package pkg;
    const auto check=[&](const std::string& x){return manifest::parse(x,pkg,profile);};
    expect(check("\xef\xbb\xbf"+row+"\r\n") && pkg.size==12345 && pkg.md5[0]==1 && pkg.md5[8]==0xab,
           "BOM, CRLF, reordered fields, mixed-case digest");
    expect(check(R"({ "remoteName" : ")"+upper+R"(" , "md5" : ")"+hash+R"(", "fileSize" : 8 })"),
           "case and whitespace");
    expect(!check("") && !check(row+'\n'+row) && !check(row+" trailing"),"missing, duplicate or malformed record");
    expect(!check(rowFor("dir/"+name)) && check(rowFor("dir/"+name)+'\n'+row),"nested executable excluded");
    expect(!check(std::string(row).replace(row.find(hash),1,"Z")) &&
           !check(std::string(row).erase(row.find(hash),1)),"invalid or truncated digest");
    expect(!check(std::string(row).replace(row.find("12345"),5,"4294967296")) &&
           !check(std::string(row).replace(row.find("12345"),5,"-1")),"out of range file size");
    expect(!check("{\"fileSize\":3,"+row.substr(1)) && !check("{\"md5\":\"\","+row.substr(1)),
           "duplicate record keys");
    expect(!check(rowFor(alt)), "other edition alone rejected");
    expect(!check(rowFor(name+".bak")) && !check(rowFor(name.substr(0,name.size()-1))),
           "partial and extended filename rejected");
    expect(!check(row+'\n'+rowFor(upper)),"duplicate with different case rejected");
    expect(check("{\"remoteName\":\"assets/texture.dat\"}\n"+row),"unrelated assets ignored");
    const std::string title(profile.product);
    expect(matchesInfo("miHoYo\n"+title,profile) &&
           matchesInfo("\xef\xbb\xbfmiHoYo\r\n"+title+"\r\n",profile),"metadata LF, BOM and CRLF");
    expect(!matchesInfo("miHoYo\n"+std::string(other.product),profile) &&
           !matchesInfo("miHoYo\n"+title+"\nextra",profile) && !matchesInfo("miHoYo\nunknown",profile) &&
           !matchesInfo("miHoYoX\n"+title,profile), "wrong edition, company or extra metadata rejected");
    std::wstring wide(profile.exe);
    for(auto& c: wide) if(c>=L'A' && c<=L'Z') c=c-L'A'+L'a';
    expect(wide==std::wstring(name.begin(),name.end()),"registry file agrees with manifest name");
}

static void options() {
    Options base;
    expect(base.accepts(profiles[0]) && base.accepts(profiles[1]) && !base.manual() && !base.checking(),
           "automatic selection by default");
    Options cn;
    expect(cn.add(L"--cn") && cn.accepts(profiles[0]) && !cn.accepts(profiles[1])
           && !cn.add(L"--global") && !cn.add(L"--cn"),"exclusive CN shortcut");
    Options global;
    expect(global.add(L"--global") && !global.accepts(profiles[0]) && global.accepts(profiles[1])
           && !global.add(L"--cn"),"exclusive Global shortcut");
    expect(cn.add(L"--inspect") && cn.manual() && cn.checking() && !cn.add(L"--pick"),
           "manual file inspection without launch");
    expect(global.add(L"--pick") && global.manual() && !global.checking() &&
           !global.add(L"--verify-client"), "explicit launch with picker");
    Options check;
    expect(check.add(L"--verify-client") && check.add(L"--global") && !check.manual() &&
           check.checking() && !check.add(L"--inspect"), "silent region-filtered check");
    expect(!base.add(L"--fps=144") && !base.add(L"--") && !base.add(L"YuanShen.exe"),
           "unsupported arguments rejected");
}
int main() {
    executable();
    manifests(profiles[0],profiles[1]);
    manifests(profiles[1],profiles[0]);
    options();
    using namespace limiter;
    expect(target==120 && decide(-1)==Action::wait && decide(120)==Action::hold &&
           decide(30)==Action::set && decide(45)==Action::set && decide(60)==Action::set &&
           decide(77)==Action::reject && decide(0)==Action::reject,"only requested cap states");
    std::printf("%d compatibility checks passed.\n",passed);
}
