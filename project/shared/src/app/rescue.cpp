#include "app/rescue.hpp"
#include "app/config.hpp"
#include "platform/host.hpp"
#include "platform/text_raster.hpp"
#include <SDL3/SDL.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <sstream>

namespace lifeline {
namespace {
constexpr std::size_t kept_points=3,kept_orders=20,kept_reports=20;
constexpr unsigned tries=2,settled=300; // Thirty seconds of play in the resumed room.
constexpr const char* first_line="LIFELINE RIPRESA 1";
// The first half of every mark: the copies made here are told from those of
// the player's saves by their name alone.
constexpr std::uint64_t own=0x52495052;
std::uint64_t hashed(std::string_view bytes){std::uint64_t h=1469598103934665603ull;for(const char c:bytes)h=(h^static_cast<unsigned char>(c))*1099511628211ull;return h;}
std::string name_of(std::uint64_t mark){char text[17];std::snprintf(text,sizeof text,"%016llx",static_cast<unsigned long long>(mark));return text;}
std::string clock_text(const char* format,std::time_t when){std::tm t{};platform::local_time(when,t);std::ostringstream s;s<<std::put_time(&t,format);return s.str();}
}
Rescue& Rescue::instance(){static Rescue net;return net;}
void Rescue::folder(const std::filesystem::path& where){
    const auto user=std::filesystem::absolute(where).lexically_normal();if(user==user_)return;user_=user;points_.clear();open_=false;stale_=true;resumed_=0;read();
}
void Rescue::read(){
    try{
        std::ifstream in(file(),std::ios::binary);if(!in)return;
        std::string text{std::istreambuf_iterator<char>(in),{}};
        // The last sixteen letters answer for all the others.
        if(text.size()<16||name_of(hashed(std::string_view(text).substr(0,text.size()-16)))!=text.substr(text.size()-16))throw std::runtime_error("file rovinato");
        std::istringstream rows(text);std::string line;std::getline(rows,line);if(line!=first_line)throw std::runtime_error("versione sconosciuta");
        std::size_t count=0;bool open=false;rows>>open>>count;if(!rows||count>kept_points)throw std::runtime_error("numero sbagliato");
        std::deque<Point> points;
        while(count--){
            Point p;long long when=0;std::size_t size=0;
            rows>>p.at.scene>>p.at.from;for(auto& value:p.at.door)rows>>value;rows>>p.mark>>p.uses>>when>>size;
            if(!rows||rows.get()!='\n'||size>text.size())throw std::runtime_error("punto sbagliato");
            p.when=std::time_t(when);p.at.context.resize(size);rows.read(reinterpret_cast<char*>(p.at.context.data()),std::streamsize(size));
            if(!rows)throw std::runtime_error("punto a meta'");points.push_back(std::move(p));
        }
        points_=std::move(points);open_=open;
    }catch(const std::exception& e){std::cout<<"Rescue: "<<e.what()<<'\n';}
}
void Rescue::write()const{
    // A full disk stops nothing: the points in memory are still good.
    std::error_code error;auto fresh=file();fresh+=".nuovo";
    try{
        std::ostringstream text;text<<first_line<<'\n'<<open_<<' '<<points_.size()<<'\n';
        for(const auto& p:points_){
            text<<p.at.scene<<' '<<p.at.from;for(const auto value:p.at.door)text<<' '<<value;
            text<<' '<<p.mark<<' '<<p.uses<<' '<<static_cast<long long>(p.when)<<' '<<p.at.context.size()<<'\n';
            text.write(reinterpret_cast<const char*>(p.at.context.data()),std::streamsize(p.at.context.size()));
        }
        const auto all=text.str();std::filesystem::create_directories(file().parent_path());
        {std::ofstream out(fresh,std::ios::binary|std::ios::trunc);out<<all<<name_of(hashed(all));out.flush();if(!out)throw std::runtime_error("disco pieno?");}
        platform::replace_file(fresh,file());
    }catch(const std::exception& e){std::cout<<"Rescue: not written, "<<e.what()<<'\n';std::filesystem::remove(fresh,error);}
}
void Rescue::sweep()const{
    // Copies of the diary and of the conversation that no point needs any more.
    // The one this game came from stays: the brain may still have to read it.
    for(const auto* folder:{"rio_diario","rio_memoria","rio_memoria_en"}){
        std::error_code error;std::vector<std::filesystem::path> old;
        for(std::filesystem::directory_iterator at(user_/folder/"salvati",error),end;!error&&at!=end;at.increment(error)){
            const auto name=at->path().stem().string();if(name.size()!=16||!name.starts_with("52495052"))continue;
            if(name!=name_of(resumed_)&&std::none_of(points_.begin(),points_.end(),[&](const Point& p){return name==name_of(p.mark);}))old.push_back(at->path());
        }
        for(const auto& path:old)std::filesystem::remove(path,error);
    }
}
void Rescue::watch(const GameSession& session){folder(session.user_directory());session_=&session;seen_=session.entrances();looks_=0;}
void Rescue::unwatch(const GameSession& session){if(session_==&session)session_=nullptr;}
void Rescue::other_game(std::uint64_t loaded_mark){
    if(loaded_mark&&loaded_mark==resumed_)return;
    stale_=true;resumed_=0;lent_=false;if(open_){open_=false;write();}
}
void Rescue::order(const std::string& context,std::span<const std::string> words,bool understood){
    std::string text=clock_text("%H:%M:%S",std::time(nullptr))+"  scena "+(session_?std::to_string(session_->active_scene()):"?")+"  "+context+"  ";
    for(const auto& word:words)text+=(&word==words.data()?"":" + ")+word;
    orders_.push_back(text+(understood?"":"  (non capito)"));if(orders_.size()>kept_orders)orders_.pop_front();
}
std::uint64_t Rescue::due(){
    if(!session_)return 0;
    if(lent_&&++looks_>=settled){lent_=false;for(auto& p:points_)if(p.mark==resumed_&&p.uses){--p.uses;write();}}
    if(session_->entrances()==seen_||session_->entrance().scene!=session_->active_scene())return 0;
    const auto& bytes=session_->entrance().context;
    const auto moment=std::uint64_t(std::chrono::system_clock::now().time_since_epoch().count());
    return own<<32|((hashed({reinterpret_cast<const char*>(bytes.data()),bytes.size()})^moment*1099511628211ull)>>16&0xffffffff);
}
void Rescue::keep(std::uint64_t mark){
    seen_=session_->entrances();if(stale_){points_.clear();stale_=false;}
    points_.push_back({session_->entrance(),mark,0,std::time(nullptr)});while(points_.size()>kept_points)points_.pop_front();
    open_=true;write();sweep();
}
bool Rescue::usable(){
    while(!points_.empty()&&points_.back().uses>=tries)points_.pop_back();
    return !points_.empty();
}
std::optional<std::time_t> Rescue::interrupted(){if(!open_||session_||!usable())return {};return points_.back().when;}
void Rescue::close(){stale_=true;lent_=false;if(open_){open_=false;write();}}
bool Rescue::playing()const{
    if(!session_)return false;const int scene=session_->active_scene();
    return (scene>=0&&scene<=101)||scene==1000||scene==1015;
}
void Rescue::failed(const std::string& what){
    std::cout<<"Rescue: error, "<<what<<'\n';if(user_.empty())return;
    try{
        const auto folder=user_/"ripresa";std::filesystem::create_directories(folder);
        const auto now=std::time(nullptr);const auto base="errore-"+clock_text("%Y%m%d-%H%M%S",now);auto name=base;
        for(int n=2;std::filesystem::exists(folder/(name+".txt"));++n)name=base+"-"+std::to_string(n);
        std::ofstream out(folder/(name+".txt"),std::ios::binary);
        out<<"errore: "<<what<<"\nquando: "<<clock_text("%Y-%m-%d %H:%M:%S",now)<<'\n';
        if(session_)try{
            const auto& s=*session_;const auto& at=s.scene_objects().actor_motion();const auto& door=s.entrance().door;
            out<<"scena: "<<s.active_scene()<<" (da "<<s.entrance().from<<", ingresso "<<door[0]<<' '<<door[1]<<' '<<door[2]<<' '<<door[3]<<")\n"
               <<"vocabolario: "<<s.context().name()<<", ascolta "<<s.listening()<<", parla "<<s.speaking()<<", scontro "<<s.combat_panel_active()<<'\n'
               <<"rio: "<<at.position.x<<' '<<at.position.y<<' '<<at.position.z<<", gesto "<<s.scene_objects().animation()<<", vita "<<s.player_health().value_or(-1)<<'\n';
            out<<"programmi:";for(const auto& [program,address]:s.script_locations())out<<' '<<program<<":0x"<<std::hex<<address<<std::dec;
            out<<"\nflag:";for(const auto& [id,value]:s.story_flags().snapshot())if(value)out<<' '<<id;
            const auto context=s.game_context();std::ofstream(folder/(name+".contesto"),std::ios::binary).write(reinterpret_cast<const char*>(context.data()),std::streamsize(context.size()));
        }catch(const std::exception& e){out<<"\n(il resto non si legge: "<<e.what()<<')';}
        out<<"\nultimi ordini:\n";for(const auto& order:orders_)out<<"  "<<order<<'\n';
        out<<"stanze da cui si puo' riprendere:";if(!stale_)for(const auto& p:points_)out<<' '<<p.at.scene<<" (usata "<<p.uses<<')';out<<'\n';out.close();
        std::vector<std::filesystem::path> reports;for(const auto& entry:std::filesystem::directory_iterator(folder))if(entry.path().extension()==".txt"&&entry.path().stem().string().starts_with("errore-"))reports.push_back(entry.path());
        std::sort(reports.begin(),reports.end());
        for(std::size_t n=0;n+kept_reports<reports.size();++n){std::error_code error;std::filesystem::remove(reports[n],error);std::filesystem::remove(reports[n].replace_extension(".contesto"),error);}
    }catch(const std::exception& e){std::cout<<"Rescue: no report, "<<e.what()<<'\n';}
}
std::unique_ptr<GameSession> Rescue::resume(const AssetDirectory& assets,bool silent,bool after_error,std::optional<std::uint32_t> seed){
    if(after_error&&stale_)return {};
    if(!usable()){close();return {};}
    auto& point=points_.back();++point.uses;resumed_=point.mark;lent_=!after_error;stale_=false;open_=true;write();
    std::cout<<"Rescue: back to room "<<point.at.scene<<", mark "<<name_of(point.mark)<<", time "<<point.uses<<'\n';
    auto game=std::make_unique<GameSession>(assets,silent,GameSession::Entry::load,user_,seed,nullptr,app_config().voice_language);
    game->resume(point.at,point.mark);return game;
}
void RescueNotice::say(std::string text){text_=std::move(text);until_=SDL_GetTicks()+9000;image_.reset();}
void RescueNotice::render(SDL_Renderer* renderer){
    if(text_.empty()||SDL_GetTicks()>=until_)return;
    int width=0,height=0,old_width=0,old_height=0;SDL_RendererLogicalPresentation old_mode{};
    if(!SDL_GetRenderLogicalPresentation(renderer,&old_width,&old_height,&old_mode)||
        !SDL_SetRenderLogicalPresentation(renderer,0,0,SDL_LOGICAL_PRESENTATION_DISABLED)||!SDL_GetRenderOutputSize(renderer,&width,&height))return;
    if(const float scale=std::min(width/640.f,height/448.f);scale>0){
        if(!image_||scale!=scale_){
            const auto image=platform::rasterize_text(text_,std::max(10.f,11.f*scale),unsigned(600*scale),0xa8c8c0);
            image_.reset(SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,int(image.width),int(image.height)));
            if(image_){SDL_UpdateTexture(image_.get(),nullptr,image.rgba.data(),int(image.width*4));SDL_SetTextureBlendMode(image_.get(),SDL_BLENDMODE_BLEND);}
            scale_=scale;width_=float(image.width);height_=float(image.height);
        }
        const SDL_FRect target{(width-width_)*.5f,(height-448*scale)*.5f+25*scale,width_,height_};
        if(image_)SDL_RenderTexture(renderer,image_.get(),nullptr,&target);
    }
    SDL_SetRenderLogicalPresentation(renderer,old_width,old_height,old_mode);
}
}
