#include "ui/italian_text.hpp"
#include "platform/bindings.hpp"
#include "assets/flash.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <cctype>
#include <iostream>
#include <set>
#include <SDL3/SDL_stdinc.h>
#include <map>
#include <sstream>
#include <unordered_map>

namespace lifeline {
namespace {
constexpr std::array<const char*,3> text_files{"italian/texts.tsv","italian/menu.tsv","italian/parole_chiave.tsv"};
// Outside the Shift-JIS lead-byte ranges, so the text service reads one byte.
struct Accent {unsigned code;char base;bool grave;const char* utf8;};
constexpr std::array<Accent,12> accents{{
    {0xa1,'a',true,"\xc3\xa0"},{0xa2,'e',true,"\xc3\xa8"},{0xa3,'e',false,"\xc3\xa9"},{0xa4,'i',true,"\xc3\xac"},
    {0xa5,'o',true,"\xc3\xb2"},{0xa6,'u',true,"\xc3\xb9"},{0xa7,'A',true,"\xc3\x80"},{0xa8,'E',true,"\xc3\x88"},
    {0xa9,'E',false,"\xc3\x89"},{0xaa,'I',true,"\xc3\x8c"},{0xab,'O',true,"\xc3\x92"},{0xac,'U',true,"\xc3\x99"}}};
std::unordered_map<std::string,std::string> table;
std::map<std::string,std::string,std::greater<>> ordered; // Reverse order: longer texts precede their prefixes.
bool enabled=false,loaded=false;
std::unordered_map<std::uint64_t,AssetImage> art;
void load_art(const AssetDirectory& assets){
    constexpr const char* path="italian/art.bin";
    if(!assets.file_exists(path))return;
    const auto bytes=assets.read(path);std::size_t at=12;
    if(bytes.size()<12||std::string(bytes.begin(),bytes.begin()+5)!="LLART"){std::cout<<"Italian pictures ignored: unknown format\n";return;}
    for(auto count=le32(bytes.data()+8);count;--count){
        if(bytes.size()-at<12)break;
        const auto key=std::uint64_t(le32(bytes.data()+at))|std::uint64_t(le32(bytes.data()+at+4))<<32;
        const unsigned width=le16(bytes.data()+at+8),height=le16(bytes.data()+at+10);at+=12;
        const auto size=std::size_t(width)*height*4;if(bytes.size()-at<size)break;
        art.emplace(key,AssetImage{"Italian picture",width,height,Bytes(bytes.begin()+at,bytes.begin()+at+size)});at+=size;
    }
}
std::string unescaped(std::string_view text){
    std::string result;
    for(std::size_t i=0;i<text.size();++i){
        if(text[i]=='\\'&&i+1<text.size()){
            const char next=text[++i];
            if(next=='n')result+='\n';else if(next=='t')result+='\t';else result+=next;
        }else result+=text[i];
    }
    return result;
}
// Keep whole characters and "@" style directives when a text is cut short.
std::size_t whole(std::string_view text,std::size_t bytes){
    std::size_t end=0;
    while(end<bytes&&end<text.size()){
        std::size_t width=1;
        if(text[end]=='@'){
            const auto rest=text.substr(end);
            width=rest.starts_with("@c")?10:rest.starts_with("@ph")||rest.starts_with("@pv")?5:4;
        }
        if(width>bytes-end)break;
        end+=width;
    }
    return std::min(end,text.size());
}
}
std::string plain(std::string_view text);
void load_italian_texts(const AssetDirectory& assets){
    if(loaded)return;loaded=true;load_art(assets);
    for(const auto* text_file:text_files){
    if(!assets.file_exists(text_file)){std::cout<<"Italian texts not installed: "<<text_file<<'\n';continue;}
    const auto bytes=assets.read(text_file);std::istringstream input(std::string(bytes.begin(),bytes.end()));std::string row;
    while(std::getline(input,row)){
        if(!row.empty()&&row.back()=='\r')row.pop_back();
        if(row.starts_with("\xef\xbb\xbf"))row.erase(0,3);
        if(row.empty()||row.front()=='#')continue;
        const auto tab=row.find('\t');if(tab==std::string::npos)continue;
        auto english=unescaped(std::string_view(row).substr(0,tab));auto italian=italian_encoding(unescaped(std::string_view(row).substr(tab+1)));
        if(english.empty()||italian.empty())continue;
        if(std::string_view(text_file).ends_with("parole_chiave.tsv"))english="nome:"+plain(english);
        ordered.insert_or_assign(english,italian);table.insert_or_assign(std::move(english),std::move(italian));
    }
    }
    std::cout<<"Italian texts: "<<table.size()<<'\n';
}
void italian_texts(bool value){enabled=value;italian_input_names(value&&!table.empty());}
bool italian_texts_enabled(){return enabled&&!table.empty();}
std::string italian_table_text(std::string_view english){
    const auto found=table.find(std::string(english));return found==table.end()?std::string{}:found->second;
}
// Battle target names are padded with spaces inside a fixed box. Translate the
// name alone and centre it again, keeping the style and the crossed-out mark.
std::string target_name(std::string_view english){
    if(english.starts_with("Enemy ")&&english.size()==7)return "@ph26Nemico "+std::string(english.substr(6));
    if(!english.starts_with("@ph32@pv16"))return {};
    std::size_t first=10;if(english.substr(first).starts_with("@c"))first+=10;
    const auto style=english.substr(10,first-10);
    while(first<english.size()&&english[first]==' ')++first;
    auto last=english.find('@',first);if(last==std::string_view::npos)last=english.size();
    auto end=last;while(end>first&&english[end-1]==' ')--end;
    const auto found=table.find("parte:"+std::string(english.substr(first,end-first)));if(found==table.end())return {};
    // Average letter width 0.31 of the nominal size; the box is 134 wide.
    const float letters=float(found->second.size())*.31f;const int size=std::min(32,int(124/letters));
    const int spaces=std::max(0,int((134-letters*float(size))*.5f/(float(size)*.25f)));
    return "@ph"+std::to_string(size)+"@pv16"+std::string(style)+std::string(std::size_t(spaces),' ')+found->second+std::string(english.substr(last));
}
// Text without style directives and line breaks, single spaces.
std::string plain(std::string_view text){
    std::string result;
    for(std::size_t i=0;i<text.size();){
        if(text[i]=='@'){const auto rest=text.substr(i);i+=rest.starts_with("@c")?10:rest.starts_with("@ph")||rest.starts_with("@pv")?5:4;continue;}
        const char c=text[i]=='\n'?' ':text[i];++i;
        if(c==' '&&(result.empty()||result.back()==' '))continue;
        result+=c;
    }
    while(!result.empty()&&result.back()==' ')result.pop_back();
    return result;
}
std::string italian_list_name(const std::string& label){
    if(!italian_texts_enabled())return label;
    const auto found=table.find("nome:"+plain(label));
    if(found==table.end()){auto exact=italian_table_text(label);return exact.empty()?label:exact;}
    const auto& name=found->second;
    if(label.find("@v22@h28")!=std::string::npos)return "@v10\n@v22@h28"+name+"@h40@v40";
    if(name.size()<=15)return "@v10\n@v26"+std::string(name.size()>11?"@h34":"")+name+"@h40@v40";
    // Two smaller lines, divided where they are most even.
    std::size_t cut=std::string::npos,longest=name.size();
    for(auto at=name.find(' ');at!=std::string::npos;at=name.find(' ',at+1))
        if(const auto size=std::max(at,name.size()-at-1);size<longest){longest=size;cut=at;}
    if(cut==std::string::npos)return "@v10\n@v26@h26"+name+"@h40@v40";
    return "@v02\n@v20@h"+std::string(longest<=15?"30":longest<=18?"26":"22")+name.substr(0,cut)+'\n'+name.substr(cut+1)+"@h40@v28";
}
std::string italian_text(std::string_view english){
    if(!italian_texts_enabled())return {};
    auto result=italian_table_text(english);
    if(result.empty())result=target_name(english);
    if(result.empty()&&english.starts_with("DATA "))result="DATI "+std::string(english.substr(5));
    if(result.empty()&&english.find("@p06In battle")!=std::string_view::npos){
        // Keyword help: four fixed captions after coloured lamps.
        result=english;
        for(const auto& [key,value]:table)if(key.starts_with("pezzo:")){
            const auto piece=key.substr(6);if(const auto at=result.find(piece);at!=std::string::npos)result.replace(at,piece.size(),value);
        }
    }
    // Development aid: list the drawn texts that still have no Italian row.
    static const bool report=SDL_getenv("LIFELINE_TESTI_MANCANTI")!=nullptr;
    if(report&&result.empty()&&std::any_of(english.begin(),english.end(),[](unsigned char c){return std::isalpha(c)!=0;})){
        static std::set<std::string,std::less<>> seen;
        if(seen.emplace(english).second){
            std::string row;for(const char c:english){if(c=='\n')row+="\\n";else if(c=='\t')row+="\\t";else row+=c;}
            std::cout<<"TESTO MANCANTE\t"<<row<<'\n';
        }
    }
    return result;
}
std::string italian_typed_text(const std::string& english){
    if(!italian_texts_enabled()||english.empty())return {};
    static std::string last,result;if(last==english)return result;
    last=english;result.clear();bool translated=false;
    for(std::size_t at=0;at<english.size();){
        const auto rest=std::string_view(english).substr(at);
        const std::pair<const std::string,std::string>* complete=nullptr;const std::pair<const std::string,std::string>* partial=nullptr;
        for(const auto& entry:ordered){
            if(entry.first.front()!=rest.front())continue;
            if(rest.starts_with(entry.first)){if(!complete||entry.first.size()>complete->first.size())complete=&entry;}
            // One letter after the style code is enough to tell the lines apart.
            else if(entry.first.size()>rest.size()&&std::string_view(entry.first).starts_with(rest)&&!partial)partial=&entry;
        }
        if(partial&&(!complete||rest.size()>complete->first.size())){
            const auto length=whole(partial->second,partial->second.size()*rest.size()/partial->first.size());
            result+=partial->second.substr(0,length);translated=true;break;
        }
        if(complete){result+=complete->second;at+=complete->first.size();translated=true;continue;}
        result+=english[at++];
    }
    if(!translated)result.clear();
    return result;
}
std::string italian_encoding(std::string_view utf8){
    std::string result;
    for(std::size_t i=0;i<utf8.size();){
        const auto c=static_cast<unsigned char>(utf8[i]);
        if(c<0x80){result+=utf8[i++];continue;}
        const auto rest=utf8.substr(i);bool found=false;
        for(const auto& accent:accents)if(rest.starts_with(accent.utf8)){result+=char(accent.code);i+=2;found=true;break;}
        if(found)continue;
        if(rest.starts_with("\xe2\x80\x99")||rest.starts_with("\xe2\x80\x98")){result+='\'';i+=3;}
        else if(rest.starts_with("\xe2\x80\x9c")||rest.starts_with("\xe2\x80\x9d")){result+='"';i+=3;}
        else if(rest.starts_with("\xe2\x80\xa6")){result+="...";i+=3;}
        else i+=c>=0xf0?4:c>=0xe0?3:2; // Not available in the game fonts.
    }
    return result;
}
const AssetImage* italian_art(std::span<const unsigned char> record){
    if(art.empty())return nullptr;
    std::uint64_t hash=0xcbf29ce484222325ull;for(const auto byte:record){hash^=byte;hash*=0x100000001b3ull;}
    const auto found=art.find(hash);return found==art.end()?nullptr:&found->second;
}
void add_italian_glyphs(FlashMovie& movie){
    for(auto& [id,font]:movie.fonts){
        if(font.wide_ascii||!font.columns||font.characters.empty()||font.u_step<=0||font.v_step<=0)continue;
        const auto find=[&](unsigned code){const auto at=std::find(font.characters.begin(),font.characters.end(),code);return at==font.characters.end()?-1:int(at-font.characters.begin());};
        if(find('e')<0||find(accents.front().code)>=0)continue;
        auto& image=movie.textures.at(id);
        const int width=int(std::lround(image.width*font.u_step)),height=int(std::lround(image.height*font.v_step));
        const unsigned columns=font.columns;
        if(width<6||height<6||std::size_t(columns)*width>image.width)continue;
        const unsigned first_row=image.height/unsigned(height),rows=unsigned((accents.size()+columns-1)/columns);
        const unsigned old_height=image.height,new_height=(first_row+rows)*unsigned(height);
        if(new_height>4096||font.characters.size()>std::size_t(first_row)*columns)continue;
        image.rgba.resize(std::size_t(image.width)*new_height*4);image.height=new_height;
        font.v_step=float(height)/new_height;
        // Static texts and existing glyphs address the atlas through v_step.
        font.characters.resize(std::size_t(first_row)*columns,0);font.advances.resize(font.characters.size(),1.f);
        (void)old_height;
        for(const auto& accent:accents){
            const int source=find(unsigned(static_cast<unsigned char>(accent.base)));
            const auto target=unsigned(font.characters.size());
            font.characters.push_back(source<0?0:accent.code);font.advances.push_back(source<0?1.f:font.advances[source]);
            if(source<0)continue;
            const int sx=int(source%columns)*width,sy=int(source/columns)*height,tx=int(target%columns)*width,ty=int(target/columns)*height;
            const auto alpha=[&](int x,int y)->unsigned char{return image.rgba[(std::size_t(sy+y)*image.width+sx+x)*4+3];};
            const auto inked=[&](int y){for(int x=0;x<width;++x)if(alpha(x,y)>40)return true;return false;};
            int top=0;while(top<height&&!inked(top))++top;if(top>=height)continue;
            if(accent.base=='i'){ // Drop the dot: resume below the first blank gap.
                int gap=top;while(gap<height&&inked(gap))++gap;int stem=gap;while(stem<height&&!inked(stem))++stem;
                if(stem<height&&gap-top<height/3)top=stem;
            }
            int bottom=height;while(bottom>top&&!inked(bottom-1))--bottom;
            int left=width,right=0,light=-1;unsigned char brightest=0;std::array<unsigned char,3> color{255,255,255};
            for(int y=top;y<bottom;++y)for(int x=0;x<width;++x)if(const auto a=alpha(x,y);a>40){
                left=std::min(left,x);right=std::max(right,x+1);
                brightest=std::max(brightest,a);const auto* pixel=image.rgba.data()+(std::size_t(sy+y)*image.width+sx+x)*4;
                // Some atlases shade the strokes in RGB too: use the full tone.
                if(const int tone=pixel[0]+pixel[1]+pixel[2];tone>light){light=tone;std::copy_n(pixel,3,color.begin());}
            }
            // Capitals fill the cell: make room by lowering their top edge.
            const float mark=std::max(3.f,height*.2f);const float new_top=std::max(float(top),mark+.5f);
            const float squeeze=float(bottom-top)/std::max(1.f,bottom-new_top);
            for(int y=0;y<height;++y)for(int x=0;x<width;++x){
                auto* out=image.rgba.data()+(std::size_t(ty+y)*image.width+tx+x)*4;std::copy(color.begin(),color.end(),out);out[3]=0;
                if(y+.5f<new_top||y>=bottom)continue;
                const float from=top+(y+.5f-new_top)*squeeze-.5f;const int y0=std::clamp(int(std::floor(from)),top,bottom-1),y1=std::min(y0+1,bottom-1);
                const float mix=std::clamp(from-y0,0.f,1.f);
                out[3]=static_cast<unsigned char>(std::lround(alpha(x,y0)*(1-mix)+alpha(x,y1)*mix));
            }
            const float center=(left+right)*.5f,reach=std::max(1.4f,width*.1f),radius=std::max(.75f,width*.055f);
            const float low=new_top-radius-.6f,high=std::max(radius,low-mark*.62f);
            const float ax=accent.grave?center-reach:center+reach,bx=accent.grave?center+reach*.6f:center-reach*.6f;
            for(int y=0;y<std::min(height,int(new_top)+1);++y)for(int x=0;x<width;++x){
                const float px=x+.5f,py=y+.5f,dx=bx-ax,dy=low-high,t=std::clamp(((px-ax)*dx+(py-high)*dy)/(dx*dx+dy*dy),0.f,1.f);
                const float distance=std::hypot(px-ax-dx*t,py-high-dy*t),cover=std::clamp(radius+.5f-distance,0.f,1.f);
                auto* out=image.rgba.data()+(std::size_t(ty+y)*image.width+tx+x)*4;
                out[3]=std::max(out[3],static_cast<unsigned char>(std::lround(cover*brightest)));
            }
        }
        while(font.characters.size()<std::size_t(first_row+rows)*columns){font.characters.push_back(0);font.advances.push_back(1.f);}
    }
}
}
