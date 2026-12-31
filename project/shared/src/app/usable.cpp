#include "app/usable.hpp"
#include "app/config.hpp"
#include "app/rio_language.hpp"
#include "app/json.hpp"
#include "game/session.hpp"
#include "platform/text_raster.hpp"
#include "ui/interaction.hpp"
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <iterator>
#include <sstream>

namespace lifeline {
namespace {
constexpr Uint64 stays=4000,refresh=250,silence=1500; // Milliseconds.
constexpr unsigned text_color=0xf5f5f0,title_color=0xa8c8c0;
void check(bool ok){if(!ok)throw std::runtime_error(std::string("Usable names: ")+SDL_GetError());}
std::filesystem::path rooms_folder(const std::string& language){
    if(language=="en")return rio_folder("stanze_en","stanze_attive.json");
    // Next to the brain, as the files of the rooms.
    const auto path=[](const char* text){const std::string t(text?text:"");return std::filesystem::path(std::u8string(t.begin(),t.end()));};
    std::vector<std::filesystem::path> folders;const auto here=path(SDL_GetBasePath());
    if(const char* chosen=SDL_getenv("LIFELINE_RIO_SERVIZIO");chosen&&*chosen)folders.push_back(path(chosen).parent_path()/"../stanze");
    folders.push_back(here/"rio/stanze");folders.push_back(here/"../stanze");folders.push_back(here/"../../stanze");
    std::error_code error;for(const auto& folder:folders)if(std::filesystem::is_regular_file(folder/"stanze_attive.json",error))return folder.lexically_normal();
    return {};
}
bool behind_wall(GameSession& session,const math::Vector4& at){
    const auto way=at+session.camera().eye*(-1.f);const float distance=std::sqrt(math::dot_xyz(way,way));
    const auto hit=session.collision_grid().segment(session.camera().eye,at);return hit&&hit->distance<distance-8;
}
std::vector<std::string> split(const std::string& text,char by){
    std::vector<std::string> r;if(text.empty())return r;
    for(std::size_t from=0;;){const auto at=text.find(by,from);r.push_back(text.substr(from,at==std::string::npos?at:at-from));if(at==std::string::npos)return r;from=at+1;}
}
}
Usable::Usable():folder_(rooms_folder("it")){}
void Usable::follow_language(){
    const auto now=rio_language();if(now.empty()||now==language_)return;
    language_=now;folder_=rooms_folder(now);rows_.clear();now_.clear();goals_.clear();names_read_=goals_read_=false;context_.clear();
}
bool Usable::enabled(){
    return !rio_language().empty();
}
bool Usable::holds(GameSession& session,const Conditions& when){
    return std::all_of(when.begin(),when.end(),[&](const auto& one){return session.story_flag(one.first)==one.second;});
}
void Usable::read_names(){
    if(names_read_)return;names_read_=true;if(folder_.empty())return;
    std::ifstream in(folder_/"nomi.tsv",std::ios::binary);unsigned bad=0;
    for(std::string line;std::getline(in,line);){
        while(!line.empty()&&line.back()=='\r')line.pop_back();
        if(line.empty()||line.front()=='#')continue;
        try{
            const auto fields=split(line,'\t');if(fields.size()!=6||fields[2].empty())throw std::runtime_error("colonne");
            Row row;row.name=fields[2];
            if(!fields[3].empty()){std::istringstream n(fields[3]);math::Vector4 p{0,0,0,1};if(!(n>>p.x>>p.y>>p.z)||!std::isfinite(p.x+p.y+p.z))throw std::runtime_error("posto");row.at=p;}
            for(const auto& order:split(fields[4],';'))row.orders.push_back(split(order,'|'));
            for(const auto& one:split(fields[5],',')){const auto at=one.find('=');if(at==std::string::npos)throw std::runtime_error("condizione");row.when.emplace_back(unsigned(std::stoul(one.substr(0,at))),one.substr(at+1)!="0");}
            rows_[{std::stoi(fields[0]),fields[1]}].push_back(std::move(row));
        }catch(const std::exception&){++bad;}
    }
    if(bad)std::cout<<"Nomi: "<<bad<<" righe illeggibili\n";
}
bool Usable::free_view(GameSession& s){
    return s.context().ready()&&!s.pause().active()&&!s.fullscreen_movie_visible()&&!s.tutorial_message()&&!s.frontend_menu()&&!s.storage_menu()&&!s.title_menu_visible()&&
        !s.map_active()&&!s.inventory_panel().active()&&!s.keyword_panel().active()&&!s.control_panel().active()&&s.interaction().view()==Interaction::View::closed&&
        !s.combat_panel().active()&&s.player_health().value_or(1)>0&&!s.conversation().guided();
}
void Usable::key(bool down,GameSession& session){
    if(!down){held_=false;return;}
    if(!enabled()||!app_config().rio_nomi||!free_view(session)||!session.listening())return;
    held_=true;until_=SDL_GetTicks()+stays;listened_=SDL_GetTicks();listed_=0;context_.clear();
}
void Usable::list(GameSession& session){
    follow_language();read_names();now_.clear();const auto name=session.context().name();
    const auto found=rows_.find({session.active_scene(),name.substr(0,name.rfind('.'))});
    if(found!=rows_.end())for(const auto& row:found->second)
        if(holds(session,row.when)&&std::any_of(row.orders.begin(),row.orders.end(),[&](const auto& words){return session.conversation().valid(words);}))now_.push_back(&row);
    if(context_!=name){context_=name;std::cout<<"Nomi\t"<<session.active_scene()<<'\t'<<name;for(const auto* row:now_)std::cout<<'\t'<<row->name;std::cout<<'\n';}
}
const Usable::Texture& Usable::text(SDL_Renderer* renderer,const std::string& words,float size,unsigned rgb){
    auto& texture=cache_[words];
    if(!texture.image||texture.size!=size){
        const auto image=platform::rasterize_text(words,size,4000,rgb);
        texture.image.reset(SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,int(image.width),int(image.height)));check(bool(texture.image));
        check(SDL_UpdateTexture(texture.image.get(),nullptr,image.rgba.data(),int(image.width*4)));check(SDL_SetTextureBlendMode(texture.image.get(),SDL_BLENDMODE_BLEND));
        texture.size=size;texture.width=int(image.width);texture.height=int(image.height);
    }
    return texture;
}
void Usable::render(SDL_Renderer* renderer,GameSession& session,unsigned output_width,unsigned output_height){
    const auto now=SDL_GetTicks();if(!held_&&now>=until_)return;
    if(!enabled()||!app_config().rio_nomi||!free_view(session))return clear();
    if(session.listening())listened_=now;else if(now-listened_>silence)return clear(); // A scene has begun.
    follow_language();if(context_!=session.context().name()||now-listed_>=refresh){listed_=now;list(session);}
    if(now_.empty())return;
    if(cache_.size()>80)cache_.clear();
    int width=0,height=0,old_width=0,old_height=0;SDL_RendererLogicalPresentation old_mode{};
    check(SDL_GetRenderLogicalPresentation(renderer,&old_width,&old_height,&old_mode));
    check(SDL_SetRenderLogicalPresentation(renderer,0,0,SDL_LOGICAL_PRESENTATION_DISABLED));
    check(SDL_GetRenderOutputSize(renderer,&width,&height));
    if(width>0&&height>0&&output_width&&output_height){
        const float w=float(width),h=float(height),fit=std::min(w/float(output_width),h/float(output_height));
        const float scale=std::min(float(output_width)/640.f,float(output_height)/448.f)*fit,picture_w=float(output_width)*fit,picture_h=float(output_height)*fit;
        const SDL_FRect picture{(w-picture_w)*.5f,(h-picture_h)*.5f,picture_w,picture_h};
        const float size=std::max(11.f,13.f*scale),pad=std::max(3.f,4.f*scale),gap=std::max(2.f,3.f*scale);
        // Kept free: the microphone with what has been heard, and the lines at the bottom.
        const float middle=w*.5f,top=h*.5f-224*scale,left=middle-320*scale;
        const std::vector<SDL_FRect> kept{{left,top,230*scale,88*scale},{picture.x,top+376*scale,picture_w,picture_h}};
        const auto crosses=[](const SDL_FRect& a,const SDL_FRect& b){return a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+b.h&&b.y<a.y+a.h;};
        struct Label {const Row* row;SDL_FPoint point;SDL_FRect plate;};
        std::vector<Label> seen;std::vector<const Row*> rest;
        const bool walled=context_.starts_with("ai_"); // From the middle of a room the places are far, also behind its walls.
        for(const auto* row:now_){
            std::optional<math::Vector4> p;
            if(row->at){Interaction::Record point;point.point={row->at->x,row->at->y,row->at->z,1};p=Interaction::project(point,session.camera());}
            const SDL_FPoint at=p?SDL_FPoint{middle+p->x*scale,h*.5f+p->y*scale}:SDL_FPoint{};
            if(p&&walled&&behind_wall(session,*row->at))p.reset();
            if(!p||at.x<picture.x||at.x>picture.x+picture.w||at.y<picture.y||at.y>top+400*scale)rest.push_back(row);
            else{const auto& t=text(renderer,row->name,size,text_color);seen.push_back({row,at,{0,0,float(t.width)+2*pad,float(t.height)+pad}});}
        }
        std::sort(seen.begin(),seen.end(),[](const auto& a,const auto& b){return a.point.y!=b.point.y?a.point.y<b.point.y:a.point.x<b.point.x;});
        SDL_FRect box{};std::vector<std::string> names;const std::string title=seen.empty()?shown_text("Qui c'\xc3\xa8","Here"):shown_text("Qui c'\xc3\xa8 anche","Also here");
        // A name without room near its thing goes to the box, and the box grows: again from the start.
        for(std::size_t again=seen.size()+1;again-->0;){
            box={};if(!rest.empty()){
                const auto& head=text(renderer,title,size*.85f,title_color);// In pictures of five rows: the rows keep the same distance, and a picture of text holds only six.
                names.clear();for(std::size_t i=0;i<rest.size();++i){if(i%5==0)names.emplace_back();names.back()+=(i%5?"\n":"")+rest[i]->name;}
                box.w=float(head.width);box.h=float(head.height)+4*pad;
                for(const auto& some:names){const auto& t=text(renderer,some,size,text_color);box.w=std::max(box.w,float(t.width));box.h+=float(t.height);}
                box.w+=4*pad;box.x=picture.x+picture.w-box.w-6*scale;box.y=std::max(picture.y,top)+14*scale;
            }
            std::vector<SDL_FRect> taken=kept;if(box.w>0)taken.push_back(box);std::size_t failed=seen.size();
            for(std::size_t i=0;i<seen.size()&&failed==seen.size();++i){
                auto& one=seen[i];const float x=std::clamp(one.point.x-one.plate.w*.5f,picture.x+gap,std::max(picture.x+gap,picture.x+picture.w-one.plate.w-gap));bool placed=false;
                for(int step=0;step<14&&!placed;++step){
                    const float y=one.point.y-one.plate.h*.5f+float((step+1)/2)*(step%2?-1.f:1.f)*(one.plate.h+gap)*.5f;
                    one.plate.x=x;one.plate.y=y;const SDL_FRect wide{x-gap,y-gap,one.plate.w+2*gap,one.plate.h+2*gap};
                    placed=y>=picture.y+gap&&y+one.plate.h<=picture.y+picture.h-gap&&std::none_of(taken.begin(),taken.end(),[&](const auto& other){return crosses(wide,other);});
                }
                if(placed)taken.push_back(one.plate);else failed=i;
            }
            if(failed==seen.size())break;
            rest.push_back(seen[failed].row);seen.erase(seen.begin()+std::ptrdiff_t(failed));
        }
        const float left_ms=held_?1e9f:float(until_>now?until_-now:0),alpha=std::clamp(left_ms/400.f,0.f,1.f);
        const auto shade=[&](const SDL_FRect& r,bool edge){
            check(SDL_SetRenderDrawBlendMode(renderer,SDL_BLENDMODE_BLEND));check(SDL_SetRenderDrawColor(renderer,8,16,20,Uint8((edge?225:190)*alpha)));check(SDL_RenderFillRect(renderer,&r));
            if(edge){check(SDL_SetRenderDrawColor(renderer,168,200,192,Uint8(255*alpha)));check(SDL_RenderRect(renderer,&r));}
        };
        const auto put=[&](const std::string& words,float letters,unsigned rgb,float x,float y){
            const auto& t=text(renderer,words,letters,rgb);const SDL_FRect target{x,y,float(t.width),float(t.height)};
            check(SDL_SetTextureAlphaModFloat(t.image.get(),alpha));check(SDL_RenderTexture(renderer,t.image.get(),nullptr,&target));return target.h;
        };
        for(const auto& one:seen){
            // Moved away from its thing, a name keeps a thin line to it.
            if(one.point.y<one.plate.y||one.point.y>one.plate.y+one.plate.h){
                check(SDL_SetRenderDrawBlendMode(renderer,SDL_BLENDMODE_BLEND));check(SDL_SetRenderDrawColor(renderer,168,200,192,Uint8(200*alpha)));
                const float from=std::clamp(one.point.x,one.plate.x,one.plate.x+one.plate.w);
                check(SDL_RenderLine(renderer,from,one.point.y<one.plate.y?one.plate.y:one.plate.y+one.plate.h,one.point.x,one.point.y));
            }
        }
        for(const auto& one:seen){shade(one.plate,false);put(one.row->name,size,text_color,one.plate.x+pad,one.plate.y+pad*.5f);}
        if(box.w>0){
            shade(box,true);float y=box.y+pad*1.5f;const auto centred=[&](const std::string& words,float letters,unsigned rgb){return box.x+(box.w-float(text(renderer,words,letters,rgb).width))*.5f;};
            y+=put(title,size*.85f,title_color,centred(title,size*.85f,title_color),y)+pad*.5f;
            for(const auto& some:names)y+=put(some,size,text_color,centred(some,size,text_color),y);
        }
        if(SDL_getenv("LIFELINE_PROVA_NOMI")){ // Tests only: where everything is.
            std::cout<<"Nomi posti\t"<<width<<'x'<<height<<"\triquadro "<<box.x<<' '<<box.y<<' '<<box.w<<' '<<box.h<<' '<<rest.size();
            for(const auto& one:seen)std::cout<<'\t'<<one.row->name<<' '<<one.plate.x<<' '<<one.plate.y<<' '<<one.plate.w<<' '<<one.plate.h;std::cout<<'\n';
        }
    }
    check(SDL_SetRenderLogicalPresentation(renderer,old_width,old_height,old_mode));
}
std::string Usable::goal(GameSession& session){
    if(!enabled())return {};
    follow_language();
    if(!goals_read_){
        goals_read_=true;goals_.clear();
        std::ifstream in(folder_/"obiettivi.json",std::ios::binary);
        if(!folder_.empty()&&in)try{
            for(const auto& one:json::Parser::parse(std::string{std::istreambuf_iterator<char>(in),{}}).array){
                Goal goal;goal.text=one["testo"].text();
                for(const auto& [flag,value]:one["se"].object)goal.when.emplace_back(unsigned(std::stoul(flag)),value.truth());
                goals_.push_back(std::move(goal));
            }
        }catch(const std::exception& e){goals_.clear();std::cout<<"obiettivi.json non si legge: "<<e.what()<<'\n';}
    }
    for(const auto& goal:goals_)if(holds(session,goal.when))return goal.text;
    return {};
}
}
