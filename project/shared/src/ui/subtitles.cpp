#include "ui/subtitles.hpp"
#include "platform/text_raster.hpp"
#include <algorithm>
#include <charconv>
#include <iostream>
#include <numeric>
#include <sstream>
#include <stdexcept>

namespace lifeline {
namespace {
constexpr const char* voice_file="voices.tsv";
constexpr const char* consultation_file="voci_consulto.tsv";
constexpr const char* movie_file="movies.tsv";
constexpr double movie_rate=30;
constexpr float two_lines=54; // Room for Rio, below another voice.
constexpr unsigned around_color=0xbfe0ff;
void check(bool ok){if(!ok)throw std::runtime_error(std::string("Subtitles: ")+SDL_GetError());}
std::vector<std::string> split(const std::string& text,char separator){
    std::vector<std::string> result;std::size_t at=0;
    while(true){const auto next=text.find(separator,at);result.push_back(text.substr(at,next-at));if(next==std::string::npos)return result;at=next+1;}
}
std::string trimmed(std::string text){
    const auto first=text.find_first_not_of(" \t\r"),last=text.find_last_not_of(" \t\r");
    return first==std::string::npos?std::string{}:text.substr(first,last-first+1);
}
std::string lines(std::string text){std::replace(text.begin(),text.end(),'/','\n');return text;}
// Two lines of similar length instead of one full line and a lonely word.
std::string balanced(std::string text){
    if(text.size()<62||text.find('\n')!=std::string::npos)return text;
    std::size_t best=std::string::npos;const auto middle=text.size()/2;const auto away=[&](std::size_t at){return at>middle?at-middle:middle-at;};
    for(auto at=text.find(' ');at!=std::string::npos;at=text.find(' ',at+1))if(best==std::string::npos||away(at)<away(best))best=at;
    if(best!=std::string::npos)text[best]='\n';return text;
}
template<class F> void rows(const AssetDirectory& assets,const std::string& path,F&& use){
    const auto bytes=assets.read(path);std::istringstream input(std::string(bytes.begin(),bytes.end()));std::string row;unsigned number=0;
    while(std::getline(input,row)){
        ++number;if(number==1&&row.starts_with("\xef\xbb\xbf"))row.erase(0,3);
        if(!row.empty()&&row.back()=='\r')row.pop_back();
        if(row.empty()||row.front()=='#')continue;
        // One damaged row must not take the game down: report it and go on.
        try{use(split(row,'\t'));}catch(const std::exception& error){std::cout<<"Subtitle row ignored: "<<path<<':'<<number<<" ("<<error.what()<<")\n";}
    }
}
}
bool Subtitles::installed(const AssetDirectory& assets){return assets.file_exists(std::string("italian/")+voice_file)||assets.file_exists(std::string("italian/")+movie_file);}
Subtitles::Subtitles(const AssetDirectory& assets,std::string language):language_(std::move(language)){
    const std::string folder=language_=="en"?"english/":"italian/",movie_path=folder+movie_file;
    for(const auto& file:{folder+consultation_file,folder+voice_file})if(assets.file_exists(file))rows(assets,file,[&](const std::vector<std::string>& fields){
        if(fields.size()<2)throw std::runtime_error("expected cue and text");
        unsigned id=0;const auto parsed=std::from_chars(fields[0].data(),fields[0].data()+fields[0].size(),id);
        if(parsed.ec!=std::errc{}||parsed.ptr!=fields[0].data()+fields[0].size())throw std::runtime_error("invalid cue");
        std::vector<std::string> parts;for(const auto& part:split(fields[1],'|'))if(auto text=trimmed(part);!text.empty())parts.push_back(lines(text));
        if(!parts.empty())voices_[id]=std::move(parts);
    });
    if(assets.file_exists(movie_path))rows(assets,movie_path,[&](const std::vector<std::string>& fields){
        if(fields.size()<4)throw std::runtime_error("expected movie, start, end and text");
        Timed value;value.first=std::stod(fields[1]);value.last=std::stod(fields[2]);value.line.text=lines(trimmed(fields[3]));
        if(fields.size()>4&&!trimmed(fields[4]).empty())value.line.y=std::stof(fields[4]);
        if(value.last<=value.first||value.line.text.empty())throw std::runtime_error("invalid interval");
        movies_[trimmed(fields[0])].push_back(std::move(value));
    });
}
std::optional<Subtitles::Line> Subtitles::voice(const Cue& cue)const{
    const auto found=voices_.find(cue.id);if(found==voices_.end())return {};
    const auto& parts=found->second;if(parts.size()==1||!cue.duration_ms)return Line{parts.front()};
    // Long replies are divided with '|'; each part lasts in proportion to its
    // length, which follows the pace of the recording closely enough.
    const auto total=std::accumulate(parts.begin(),parts.end(),std::size_t(0),[](std::size_t sum,const auto& part){return sum+part.size();});
    const auto position=double(cue.elapsed_ms)/double(cue.duration_ms)*double(total);
    double end=0;for(const auto& part:parts){end+=double(part.size());if(position<end)return Line{part};}
    return Line{parts.back()};
}
std::vector<Subtitles::Line> Subtitles::movie(const std::string& name,unsigned frame)const{
    return timed(name,frame/movie_rate);
}
std::vector<Subtitles::Line> Subtitles::timed(const std::string& name,double time)const{
    std::vector<Line> result;const auto found=movies_.find(name);if(found==movies_.end())return result;
    for(const auto& entry:found->second)if(time>=entry.first&&time<entry.last)result.push_back(entry.line);
    return result;
}
float Subtitles::draw(SDL_Renderer* renderer,const Line& line,unsigned slot,float authored_bottom,unsigned rgb){
    int width=0,height=0;check(SDL_GetRenderOutputSize(renderer,&width,&height));if(width<=0||height<=0)return 0;
    const float scale=std::min(width/640.f,height/448.f),size=std::max(12.f,19.f*scale);
    const auto maximum=unsigned(std::min(width*.92f,600.f*scale));
    auto& texture=cache_[slot];
    if(!texture.image||texture.text!=line.text||texture.size!=size||texture.max_width!=maximum){
        const auto image=platform::rasterize_text(line.text,size,maximum,rgb);
        texture.image.reset(SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,int(image.width),int(image.height)));check(bool(texture.image));
        check(SDL_UpdateTexture(texture.image.get(),nullptr,image.rgba.data(),int(image.width*4)));
        check(SDL_SetTextureBlendMode(texture.image.get(),SDL_BLENDMODE_BLEND));
        texture.text=line.text;texture.size=size;texture.max_width=maximum;texture.width=int(image.width);texture.height=int(image.height);
    }
    const float picture_top=(height-448*scale)*.5f;
    const float bottom=line.y>0?picture_top+line.y*scale:picture_top+authored_bottom*scale;
    const SDL_FRect target{(width-texture.width)*.5f,std::max(0.f,bottom-texture.height),float(texture.width),float(texture.height)};
    check(SDL_RenderTexture(renderer,texture.image.get(),nullptr,&target));
    return texture.height/scale;
}
void Subtitles::render(SDL_Renderer* renderer,const std::optional<Cue>& cue,const std::string& movie_name,unsigned frame,float bottom,const std::string* spoken,const std::vector<OnAir::Item>& around){
    int old_width=0,old_height=0;SDL_RendererLogicalPresentation old_mode{};
    std::vector<Line> shown;
    if(!movie_name.empty()){held_.reset();shown=movie(movie_name,frame);}
    if(shown.empty()){
        const auto now=SDL_GetTicks();
        if(cue)if(auto line=voice(*cue)){
            // Very short replies stay readable a little beyond their recording.
            const auto readable=std::uint64_t(500+line->text.size()*35);
            held_=*line;held_until_=now+(cue->duration_ms<readable&&cue->duration_ms?readable-cue->duration_ms:200);
        }else held_.reset();
        if(held_&&now<held_until_)shown.push_back(*held_);else held_.reset();
        // Rio's free answers use the same line, when no recording needs it.
        if(shown.empty()&&spoken&&!spoken->empty())shown.push_back(Line{balanced(lines(*spoken))});
    }
    std::vector<Line> others;std::string words;
    for(const auto& item:around)for(auto& line:timed(item.name,item.seconds)){words+=line.text+'\n';others.push_back(std::move(line));}
    if(words!=around_words_){around_words_=std::move(words);around_lift_=0;}
    if(shown.empty()&&others.empty())return;
    check(SDL_GetRenderLogicalPresentation(renderer,&old_width,&old_height,&old_mode));
    check(SDL_SetRenderLogicalPresentation(renderer,0,0,SDL_LOGICAL_PRESENTATION_DISABLED));
    unsigned slot=0;float tall=0;for(const auto& line:shown)tall=std::max(tall,draw(renderer,line,slot++,bottom));
    // Pushed up by Rio, the other voice stays up until its words change.
    if(!shown.empty())around_lift_=std::max({around_lift_,two_lines,tall+4});
    slot=100;float lift=around_lift_;for(const auto& line:others){const auto high=draw(renderer,line,slot++,bottom-lift,around_color);if(line.y<=0)lift+=high;}
    check(SDL_SetRenderLogicalPresentation(renderer,old_width,old_height,old_mode));
}
void Subtitles::render_note(SDL_Renderer* renderer,const std::string& text){
    if(text.empty())return;
    int width=0,height=0,old_width=0,old_height=0;SDL_RendererLogicalPresentation old_mode{};
    check(SDL_GetRenderLogicalPresentation(renderer,&old_width,&old_height,&old_mode));
    check(SDL_SetRenderLogicalPresentation(renderer,0,0,SDL_LOGICAL_PRESENTATION_DISABLED));
    check(SDL_GetRenderOutputSize(renderer,&width,&height));
    if(width>0&&height>0){
        const float scale=std::min(width/640.f,height/448.f),size=std::max(10.f,11.f*scale);
        auto& texture=cache_[~1u];
        if(!texture.image||texture.text!=text||texture.size!=size){
            const auto image=platform::rasterize_text(text,size,unsigned(600*scale),0xa8c8c0);
            texture.image.reset(SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,int(image.width),int(image.height)));check(bool(texture.image));
            check(SDL_UpdateTexture(texture.image.get(),nullptr,image.rgba.data(),int(image.width*4)));check(SDL_SetTextureBlendMode(texture.image.get(),SDL_BLENDMODE_BLEND));
            texture.text=text;texture.size=size;texture.width=int(image.width);texture.height=int(image.height);
        }
        const SDL_FRect target{(width-texture.width)*.5f,(height-448*scale)*.5f+6*scale,float(texture.width),float(texture.height)};
        check(SDL_RenderTexture(renderer,texture.image.get(),nullptr,&target));
    }
    check(SDL_SetRenderLogicalPresentation(renderer,old_width,old_height,old_mode));
}
void Subtitles::render_entry(SDL_Renderer* renderer,const std::string& text){
    int width=0,height=0,old_width=0,old_height=0;SDL_RendererLogicalPresentation old_mode{};
    check(SDL_GetRenderLogicalPresentation(renderer,&old_width,&old_height,&old_mode));
    check(SDL_SetRenderLogicalPresentation(renderer,0,0,SDL_LOGICAL_PRESENTATION_DISABLED));
    check(SDL_GetRenderOutputSize(renderer,&width,&height));
    if(width>0&&height>0){
        const float scale=std::min(width/640.f,height/448.f);
        const auto line=[&](unsigned slot,const std::string& words,float size,unsigned rgb)->Texture&{
            auto& texture=cache_[slot];
            if(!texture.image||texture.text!=words||texture.size!=size){
                const auto image=platform::rasterize_text(words,size,unsigned(520*scale),rgb);
                texture.image.reset(SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,int(image.width),int(image.height)));check(bool(texture.image));
                check(SDL_UpdateTexture(texture.image.get(),nullptr,image.rgba.data(),int(image.width*4)));check(SDL_SetTextureBlendMode(texture.image.get(),SDL_BLENDMODE_BLEND));
                texture.text=words;texture.size=size;texture.width=int(image.width);texture.height=int(image.height);
            }
            return texture;
        };
        auto& title=line(~2u,language_=="en"?"What went wrong?   Enter: save   Esc: cancel":"Che cosa non va?   Invio: salva   Esc: annulla",std::max(10.f,11.f*scale),0xa8c8c0);
        auto& entry=line(~3u,text+"_",std::max(12.f,14.f*scale),0xf5f5f0);
        const float gap=8*scale,inner=title.height+gap+std::max(float(entry.height),20*scale);
        const SDL_FRect box{(width-560*scale)*.5f,(height-inner)*.5f-gap,560*scale,inner+2*gap};
        check(SDL_SetRenderDrawBlendMode(renderer,SDL_BLENDMODE_BLEND));check(SDL_SetRenderDrawColor(renderer,8,16,20,225));check(SDL_RenderFillRect(renderer,&box));
        check(SDL_SetRenderDrawColor(renderer,168,200,192,255));check(SDL_RenderRect(renderer,&box));
        const SDL_FRect first{(width-title.width)*.5f,box.y+gap,float(title.width),float(title.height)},second{(width-entry.width)*.5f,first.y+title.height+gap,float(entry.width),float(entry.height)};
        check(SDL_RenderTexture(renderer,title.image.get(),nullptr,&first));check(SDL_RenderTexture(renderer,entry.image.get(),nullptr,&second));
    }
    check(SDL_SetRenderLogicalPresentation(renderer,old_width,old_height,old_mode));
}
void Subtitles::heard(std::string text,bool understood){
    if(text.empty())text="...";
    heard_=std::move(text);understood_=understood;heard_until_=SDL_GetTicks()+(understood?1800:2600);++heard_version_;
}
void Subtitles::render_heard(SDL_Renderer* renderer,float top){
    if(heard_.empty()||SDL_GetTicks()>=heard_until_)return;
    int width=0,height=0,old_width=0,old_height=0;SDL_RendererLogicalPresentation old_mode{};
    check(SDL_GetRenderLogicalPresentation(renderer,&old_width,&old_height,&old_mode));
    check(SDL_SetRenderLogicalPresentation(renderer,0,0,SDL_LOGICAL_PRESENTATION_DISABLED));
    check(SDL_GetRenderOutputSize(renderer,&width,&height));
    if(width>0&&height>0){
        const float scale=std::min(width/640.f,height/448.f),size=std::max(10.f,12.f*scale);
        auto& texture=cache_[~0u];
        if(!texture.image||heard_drawn_!=heard_version_||texture.size!=size){
            const bool en=language_=="en";const std::string open=en?"\xe2\x80\x9c":"\xc2\xab",close=en?"\xe2\x80\x9d":"\xc2\xbb";
            const auto shown=(understood_?"":en?"Didn't catch that: ":"Non ho capito: ")+open+heard_+close;
            const auto image=platform::rasterize_text(shown,size,unsigned(300*scale),understood_?0x8fe8d8:0xf0a868);
            texture.image.reset(SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,int(image.width),int(image.height)));check(bool(texture.image));
            check(SDL_UpdateTexture(texture.image.get(),nullptr,image.rgba.data(),int(image.width*4)));check(SDL_SetTextureBlendMode(texture.image.get(),SDL_BLENDMODE_BLEND));
            texture.size=size;texture.width=int(image.width);texture.height=int(image.height);heard_drawn_=heard_version_;
        }
        const SDL_FRect target{(width-640*scale)*.5f+30*scale,(height-448*scale)*.5f+top*scale,float(texture.width),float(texture.height)};
        check(SDL_RenderTexture(renderer,texture.image.get(),nullptr,&target));
    }
    check(SDL_SetRenderLogicalPresentation(renderer,old_width,old_height,old_mode));
}
}
