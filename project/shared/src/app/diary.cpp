#include "app/diary.hpp"
#include "app/json.hpp"
#include "app/rescue.hpp"
#include "platform/host.hpp"
#include <SDL3/SDL_stdinc.h>
#include <algorithm>
#include <charconv>
#include <cstdio>
#include <ctime>
#include <iostream>
#include <iterator>

namespace lifeline {
namespace {
namespace fs=std::filesystem;
constexpr int life=1,heal_capsule=3,tutorial=1000,title=1004,game_over=1015;
// The scripts number the flags of the story below this; above it are those of
// menus, camera, saves and passing states, set and cleared all the time.
constexpr std::uint32_t story_flags=1998;
constexpr unsigned restless=20;      // A flag that keeps changing tells nothing more.
constexpr std::size_t kept_games=40;
bool playing(int scene){return (scene>0&&scene<100)||scene==tutorial;}
std::string hex(std::uint64_t value){char text[17];std::snprintf(text,sizeof text,"%016llx",static_cast<unsigned long long>(value));return text;}
std::string tenth(std::uint64_t value){return std::to_string(value/10)+"."+std::to_string(value%10);}
std::string number(const char* key,long long value){return std::string(",\"")+key+"\":"+std::to_string(value);}
// The number after a key of a line written by this module.
std::optional<double> value(std::string_view line,std::string_view key){
    const auto at=line.find(key);if(at==std::string_view::npos)return {};
    double result=0;const auto* first=line.data()+at+key.size();
    return std::from_chars(first,line.data()+line.size(),result).ec==std::errc{}?std::optional(result):std::nullopt;
}
// Whole lines only: a copy cut short by a power failure must not spoil the rest.
std::string read_lines(const fs::path& path){
    std::ifstream in(path,std::ios::binary);std::string text;
    for(std::string line;std::getline(in,line);)if(line.starts_with("{\"t\":")&&line.ends_with('}'))text+=line+'\n';
    return text;
}
bool keep_copy(const fs::path& target,const std::string& text){
    auto fresh=target;fresh+=".nuovo";
    std::error_code error;fs::create_directories(target.parent_path(),error);
    {std::ofstream out(fresh,std::ios::binary|std::ios::trunc);out<<text;out.flush();if(!out){std::cout<<"Diary: copy for the save not written\n";out.close();fs::remove(fresh,error);return false;}}
    platform::replace_file(fresh,target);return true;
}
}
Diary::Diary(GameSession& session):session_(session),folder_(session.user_directory()/"rio_diario"),loads_(session.loads()),writes_(session.saves_written()){
    session_.watch({[this]{step();},[this](const std::string& context,std::span<const std::string> words,bool understood){Rescue::instance().order(context,words,understood);ordered(context,words,understood);}});
    Rescue::instance().watch(session_);
}
Diary::~Diary(){session_.watch({});Rescue::instance().unwatch(session_);settle();}
void Diary::row(const char* what,const std::string& rest,std::uint64_t tenths,int scene){
    rows_+="{\"t\":"+tenth(tenths)+(scene?",\"s\":"+std::to_string(scene):"")+",\"e\":\""+what+"\""+rest+"}\n";
}
void Diary::write(){
    if(rows_.empty()&&!behind_)return;
    text_+=rows_;
    if(!behind_&&!put(rows_)){behind_=true;retry_=ticks_;}
    rows_.clear();if(!behind_||name_.empty()||ticks_<retry_)return;
    // The disk was full or away: every ten seconds, the whole diary again.
    std::error_code error;fs::create_directories(folder_/"salvati",error);
    out_.close();out_.clear();out_.open(folder_/(name_+".jsonl"),std::ios::binary|std::ios::trunc);
    behind_=!put(text_);if(behind_){out_.close();retry_=ticks_+600;}
}
bool Diary::put(const std::string& text){
    out_<<text;out_.flush();
#ifdef LIFELINE_DEV_SCENE_PROBE
    // Tests: a disk that refuses everything between two updates of the diary.
    if(const char* full=SDL_getenv("LIFELINE_PROVA_DISCO")){unsigned from=0,to=0;std::sscanf(full,"%u:%u",&from,&to);if(ticks_>=from&&ticks_<to)out_.setstate(std::ios::badbit);}
#endif
    return bool(out_);
}
void Diary::open(bool loaded){
    Rescue::instance().other_game(loaded?session_.loaded_mark():0);
    out_.close();out_.clear();rows_.clear();text_.clear();from_.clear();fight_.reset();
    ticks_=base_=retry_=0;scene_=0;over_=false;
    if(loaded){
        from_=hex(session_.loaded_mark());text_=read_lines(folder_/"salvati"/(from_+".jsonl"));
        if(!text_.empty()){
            const auto last=text_.rfind('\n',text_.size()-2);const auto line=std::string_view(text_).substr(last==std::string::npos?0:last+1);
            base_=std::uint64_t(value(line,"\"t\":").value_or(0)*10+.5);scene_=int(value(line,"\"s\":").value_or(0));
        }
    }
    std::error_code error;const auto name=(loaded?"ripresa-":"nuova-")+std::to_string(std::time(nullptr));name_=name;
    for(int n=2;fs::exists(folder_/(name_+".jsonl"),error);++n)name_=name+"-"+std::to_string(n);
    flags(false);items(false);health_=health_now_=session_.player_health().value_or(0);
    if(const auto cue=session_.playing_cue())playback_=cue->playback;
    movie_.clear();
    if(loaded&&text_.empty()){ // Saved before there was a diary: at least what the story remembers.
        row("senza_passato",{},0,0);std::string on;
        for(const auto& flag:flags_)if(flag.value)on+=(on.empty()?"":",")+std::to_string(flag.id);
        row("stato",",\"flag\":["+on+"]",0,session_.active_scene());
    }
    behind_=true;write();prune();
    std::cout<<"Diary: "<<name_<<(from_.empty()?"":" from "+from_)<<(behind_?" (not on disk)":"")<<'\n';
}
void Diary::prune(){
    std::error_code error;std::vector<std::pair<fs::file_time_type,fs::path>> files;
    for(fs::directory_iterator at(folder_,error),end;!error&&at!=end;at.increment(error))
        if(at->path().extension()==".jsonl"&&at->path().stem().string()!=name_)files.emplace_back(at->last_write_time(error),at->path());
    if(files.size()<kept_games)return;
    std::sort(files.begin(),files.end(),[](const auto& a,const auto& b){return a.first>b.first;});
    for(std::size_t n=kept_games-1;n<files.size();++n)fs::remove(files[n].second,error);
}
void Diary::copy(){
    write();const auto mark=hex(session_.saved_mark());
    if(mark==saved_&&copied_==text_.size())return; // The several files of one save.
    saved_=mark;copied_=text_.size();++copies_;
    keep_copy(folder_/"salvati"/(saved_+".jsonl"),text_);
}
void Diary::flags(bool tell){
    std::size_t at=0;
    for(const auto& [id,value]:session_.story_flags().values()){
        if(id>=story_flags)break;
        while(at<flags_.size()&&flags_[at].id<id)++at;
        if(at==flags_.size()||flags_[at].id!=id)flags_.insert(flags_.begin()+std::ptrdiff_t(at),Flag{id});
        auto& flag=flags_[at];if(flag.value==value)continue;
        flag.value=value;if(tell&&++flag.changes<=restless)row("flag",number("n",id)+number("x",value));
    }
    if(tell)return;
    // Another game: what it does not have is off.
    for(auto& flag:flags_){flag.value=session_.story_flag(flag.id);flag.changes=0;}
}
void Diary::items(bool tell){
    if(!tell)items_.clear();
    for(const auto& [id,record]:session_.items()){
        if(record.fields[3]==2)continue; // Life and the counters of the recognizer.
        const int now=session_.item_quantity(unsigned(id));auto& before=items_[id];
        if(tell&&now!=before)row("oggetto",number("n",id)+number("q",now)+number("d",now-before));
        before=now;
    }
}
void Diary::health(){
    if(health_now_!=health_)row("vita",number("q",health_now_)+number("d",health_now_-health_));
    health_=health_now_;
}
void Diary::fight_begun(){
    if(fight_->told)return;fight_->told=true;
    std::string foes,families;for(const auto& foe:fight_->foes){foes+=(foes.empty()?"":",")+json::quote(foe.model);families+=(families.empty()?"":",")+std::to_string(foe.family);}
    row("scontro",",\"x\":1"+(foes.empty()?"":",\"nemici\":["+foes+"],\"famiglie\":["+families+"]")+number("q",fight_->health)+number("c",fight_->capsules),fight_->tenths,fight_->scene);
}
void Diary::fight_over(bool lost){
    fight_begun();const auto& f=*fight_;
    const auto dead=std::count_if(f.foes.begin(),f.foes.end(),[](const Foe& foe){return foe.dead;});
    std::string foes,orders;for(const auto& foe:f.foes)foes+=(foes.empty()?"":",")+json::quote(foe.model);
    for(const auto& [order,count]:f.orders)orders+=(orders.empty()?"":",")+json::quote(order)+":"+std::to_string(count);
    row("scontro",",\"x\":0,\"esito\":\""+std::string(lost?"perso":!f.foes.empty()&&dead==std::ptrdiff_t(f.foes.size())?"vinto":"finito")+"\",\"durata\":"+tenth((ticks_-f.begun)/6)
        +(foes.empty()?"":",\"nemici\":["+foes+"]")+number("uccisi",dead)+number("q",health_now_)+number("min",f.low)+number("ferite",f.hits)+number("c",f.used)+",\"ordini\":{"+orders+"}",tenths(),f.scene);
    fight_.reset();health_=health_now_;items(false);
}
void Diary::fight(){
    const bool on=session_.combat_panel().active();
    if(!fight_){
        // The tutorial opens the same panel to train the player: not a fight.
        if(!on||!session_.context().name().starts_with("os_btl"))return;
        health();items(true);fight_.emplace();fight_->begun=ticks_;fight_->tenths=tenths();fight_->scene=scene_;
        fight_->health=fight_->low=health_now_;fight_->capsules=fight_->held=session_.item_quantity(heal_capsule);
    }
    auto& f=*fight_;
    if(health_now_<health_){if(!f.hits||ticks_-f.hit>60)++f.hits;f.hit=ticks_;} // A leech that holds her takes a little at a time.
    health_=health_now_;f.low=std::min(f.low,health_now_);
    const int held=session_.item_quantity(heal_capsule);if(held<f.held)f.used+=f.held-held;f.held=held;
    const auto enemies=session_.battle_enemies();
    for(unsigned n=0;n<enemies.size();++n){
        const auto& enemy=enemies[n];auto& place=f.places[n];if(enemy.object<0){place=-1;continue;}
        const bool dead=enemy.status==-2||enemy.status==-3||(enemy.full>0&&enemy.health<=0);
        // The next of a group takes the place of a dead one.
        if(place<0||(f.foes[std::size_t(place)].dead&&!dead)){place=int(f.foes.size());f.foes.push_back({session_.object_model(unsigned(enemy.object)),enemy.family,false});}
        f.foes[std::size_t(place)].dead=dead;
    }
    if(ticks_-f.begun>(f.foes.empty()?300u:120u))fight_begun(); // They come in one after another.
    if(health_now_<=0)fight_over(true);else if(!on)fight_over(false);
}
void Diary::settle(){
    try{if(!name_.empty()){if(!fight_&&!over_){health();items(true);}write();}}
    catch(const std::exception& e){std::cout<<"Diary: "<<e.what()<<'\n';}
}
void Diary::ordered(const std::string& context,std::span<const std::string> words,bool understood){
    if(name_.empty()||over_||!understood||!playing(session_.active_scene()))return;
    if(context.starts_with("os_btl")){
        if(!fight_)return;std::string order;for(const auto& word:words)order+=(order.empty()?"":" + ")+word;++fight_->orders[order];return;
    }
    row("ordine",",\"v\":"+json::quote(context.substr(0,context.rfind('.')))+",\"o\":"+json::words({words.begin(),words.end()}));
}
void Diary::step(){
    try{
        const int scene=session_.active_scene(),before=active_;active_=scene;
        if(session_.loads()!=loads_){ // Loaded without a mark: the finished game that begins again.
            loads_=session_.loads();write();open(session_.loaded_mark()!=0);
        }else if((scene==tutorial&&before!=tutorial)||(name_.empty()&&playing(scene))){write();open(false);}
        if(name_.empty())return;
        if(session_.saves_written()!=writes_){writes_=session_.saves_written();if(scene==100)copy();}
        if(!playing(scene)){
            if(scene!=before){if(fight_)fight_over(scene==game_over);settle();}
            if(scene==game_over&&!over_){over_=true;row("morta");write();}
            if(scene==title)name_.clear();
            return;
        }
        ++ticks_;
        const int life_now=session_.player_health().value_or(health_now_);
        if(over_){if(life_now<=0)return;over_=false;}
        if(scene!=scene_){if(fight_)fight_over(false);health();scene_=scene;row("scena");}
        if(life_now!=health_now_){health_now_=life_now;health_since_=ticks_;}
        flags(true);
        fight();
        if(!fight_){
            if(health_!=health_now_&&(ticks_-health_since_>30||health_now_<=0))health(); // A cure takes a moment.
            if(ticks_%6==0)items(true);
            if(health_now_<=0){over_=true;row("morta");write();return;}
        }
        if(auto movie=session_.fullscreen_movie_visible()?session_.fullscreen_movie_name():std::string{};movie!=movie_){movie_=std::move(movie);if(!movie_.empty())row("filmato",",\"nome\":"+json::quote(movie_));}
        if(const auto cue=session_.playing_cue();cue&&cue->playback!=playback_){
            playback_=cue->playback;
            // Not what the free conversation says, nor the shouts of a fight (bank bNNN.sv).
            if(playback_!=session_.conversation().own_playback()&&!(fight_&&session_.voice_bank().starts_with("b")))row("voce",number("n",cue->id));
        }
        write();
        // A room just entered: the safety net keeps this moment, diary and brain
        // too, on an update that has already looked at items and health.
        if(ticks_%6==0&&!fight_)if(auto& net=Rescue::instance();const auto mark=net.due()){
            if(keep_copy(folder_/"salvati"/(hex(mark)+".jsonl"),text_)){saved_=hex(mark);copied_=text_.size();++copies_;}
            net.keep(mark);
        }
    }catch(const std::exception& e){rows_.clear();std::cout<<"Diary: "<<e.what()<<'\n';}
}
}
// Built here, so that both programs have it without another entry in cmake.
#include "rescue.cpp"
