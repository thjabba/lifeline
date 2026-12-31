#include "app/rooms.hpp"
#include "app/json.hpp"
#include "game/session.hpp"
#include <SDL3/SDL.h>
#include <algorithm>
#include <cctype>
#include <fstream>
#include <iterator>
#include <stdexcept>

namespace lifeline {
namespace {
json::Value parsed(const std::filesystem::path& name){
    std::ifstream in(name,std::ios::binary);if(!in)throw std::runtime_error("manca "+name.filename().string());
    return json::Parser::parse(std::string{std::istreambuf_iterator<char>(in),{}});
}
std::string three(int number){auto r=std::to_string(number);while(r.size()<3)r='0'+r;return r;}
std::string lower(std::string text){for(auto& c:text)c=char(std::tolower(static_cast<unsigned char>(c)));return text;}
std::set<std::string> words(const json::Value& list){std::set<std::string> r;for(const auto& w:list.array)r.insert(lower(w.text()));return r;}
// Orders written whole ("go to + table") or in pieces (["Go to","Table"]).
Room::Orders orders(const json::Value& table){
    if(table.type!=json::Value::Type::object)throw std::runtime_error("elenco mancante");
    Room::Orders r;
    for(const auto& [context,rows]:table.object){auto& set=r[lower(context)];for(const auto& row:rows.array){std::string one=row.text();for(const auto& word:row.array)one+=(one.empty()?"":" + ")+word.text();if(!one.empty())set.insert(lower(one));}}
    return r;
}
// The file says it; the variable, when there is one, wins: 1 or 0.
bool chosen(const json::Value& value,const char* variable){
    const char* own=SDL_getenv(variable);return own&&*own?*own!='0':value.truth();
}
std::vector<std::pair<unsigned,bool>> conditions(const json::Value& list){
    std::vector<std::pair<unsigned,bool>> r;
    for(const auto& pair:list.array){if(pair.array.size()!=2||!pair.array[0].natural())throw std::runtime_error("condizione illeggibile");r.emplace_back(pair.array[0].natural(),pair.array[1].truth());}
    return r;
}
}
void Rooms::load(const std::filesystem::path& brain,const Log& log){
    loaded_=true;brain_=brain;folder_=(brain/(brain.filename()=="cervello_en"?"../stanze_en":"../stanze")).lexically_normal();on_.clear();sheets_.clear();spare_.clear();marks_.clear();moments_.clear();ready_.clear();begins_.clear();signs_.clear();earliest_.clear();distinct_.clear();leave();
    dialogues_=dialogue_waits_=false;std::vector<int> only;
    try{
        auto name=folder_/"stanze_attive.json";
        if(const char* other=SDL_getenv("LIFELINE_STANZE_ATTIVE");other&&*other){const std::string t(other);name=std::filesystem::path(std::u8string(t.begin(),t.end()));} // Only for tests.
        const auto list=parsed(name),story=parsed(folder_/"tappe.json");
        for(const auto& n:list["attive"].array)if(n.natural())on_.push_back(int(n.natural()));
        for(const auto& s:list["schede"].array)sheets_.push_back(s.text());
        spare_=list["ripiego"].text();
        dialogues_=chosen(list["dialoghi"],"LIFELINE_DIALOGHI");dialogue_waits_=chosen(list["dialoghi_pausa"],"LIFELINE_DIALOGHI_PAUSA");
        if(dialogues_)for(const auto& n:list["solo_dialoghi"].array)if(n.natural()&&std::find(on_.begin(),on_.end(),int(n.natural()))==on_.end())only.push_back(int(n.natural()));
        for(const auto& n:story["ordine"].array)marks_.push_back(n.natural());
        for(const auto& [moment,flags]:story["tappe"].object)for(const auto& n:flags.array)moments_[n.natural()]=moment;
        if(marks_.empty())throw std::runtime_error("tappe.json");
        for(const auto& [moment,pairs]:story["segnali"].object)signs_[moment]=conditions(pairs);
        for(const auto& [room,moment]:story["inizio_stanza"].object)earliest_[std::atoi(room.c_str())]=moment.text();
    }catch(const std::exception& e){on_.clear();log(std::string("stanze_attive.json non si legge: ")+e.what());}
    for(const int scene:on_)try{read(scene);}catch(const std::exception& e){ready_.erase(scene);log("stanza "+three(scene)+" spenta: "+e.what());}
    for(const int scene:only)try{read_only_dialogues(scene);}catch(const std::exception& e){ready_.erase(scene);log("dialoghi "+three(scene)+" spenti: "+e.what());}
    // The first room keeps its hand-checked list next to the brain, one copy
    // for the game and for the brain. Without it every order needs a yes.
    for(auto& [scene,room]:ready_)if(room.harmless.empty()&&!room.open.empty())log("stanza "+three(scene)+": ordini_innocui.json non si legge");
}
void Rooms::read_dialogues(const json::Value& file,Room& room)const{
    room.dialogue_waits=dialogue_waits_;if(!dialogues_)return;
    for(const auto& [name,one]:file["dialoghi"].object){
        const auto kind=one["classe"].text();
        if((kind=="A"||kind=="B"||kind=="C"||kind=="D")&&one["parla"].text().empty())room.dialogues[lower(name)]={kind.front(),one["non_capita"].text()=="resta"};
    }
}
void Rooms::read_only_dialogues(int scene){
    const auto file=parsed(folder_/three(scene)/"gioco.json");
    if(int(file["scena"].natural())!=scene)throw std::runtime_error("gioco.json di un'altra stanza");
    Room room;room.scene=scene;read_dialogues(file,room);if(room.dialogues.empty())throw std::runtime_error("nessuno");
    for(const auto& [moment,pairs]:signs_)for(const auto& [flag,value]:pairs)if(std::find(room.flags.begin(),room.flags.end(),flag)==room.flags.end())room.flags.push_back(flag);
    std::error_code error;room.own_lists=std::filesystem::is_directory(folder_/three(scene)/"commands",error);
    begins_[scene]={};ready_[scene]=std::move(room);
}
void Rooms::read(int scene){
    const auto file=parsed(folder_/three(scene)/"gioco.json");
    if(int(file["scena"].natural())!=scene||file["libero"].text().empty())throw std::runtime_error("gioco.json di un'altra stanza");
    Room room;room.scene=scene;room.open=lower(file["libero"].text());room.places=words(file["posti"]);room.outside=words(file["uscite"]);room.elsewhere=words(file["spostamenti"]);room.names=words(file["nomi"]);
    if(!file["uscite_di"].object.empty())room.doors=orders(file["uscite_di"]);
    for(const auto& f:file["flag"].array)room.flags.push_back(f.natural());
    // The brain finds the moment by itself: it needs the signs too.
    for(const auto& [moment,pairs]:signs_)for(const auto& [flag,value]:pairs)if(std::find(room.flags.begin(),room.flags.end(),flag)==room.flags.end())room.flags.push_back(flag);
    auto& distinct=distinct_[scene];for(const auto& same:file["distinte"].array){std::set<std::string> one;for(const auto& w:same.array)if(auto word=plain_text(w.text());!word.empty())one.insert(std::move(word));if(!one.empty())distinct.push_back(std::move(one));}
    if(file.object.contains("ordini_innocui")){
        room.harmless=orders(file["ordini_innocui"]);room.talk=orders(file["solo_voce"]);
        for(const auto& [context,groups]:file["innocui_se"].object)for(const auto& group:groups.array){
            Room::Sometimes some;some.orders=words(group["ordini"]);
            for(const auto& any:group["se"].array){
                some.when.push_back(conditions(any));
                if(some.when.back().empty())throw std::runtime_error("condizione vuota");
            }
            if(some.when.empty())throw std::runtime_error("condizione mancante");
            room.harmless_if[lower(context)].push_back(std::move(some));
        }
    }else try{
        const auto own=parsed(brain_/"ordini_innocui.json");
        if(int(own["scena"].natural())==scene){room.talk=orders(own["solo_voce"]);room.harmless=orders(own["ordini_innocui"]);}
    }catch(const std::exception&){room.harmless.clear();room.talk.clear();}
    std::error_code error;room.own_lists=std::filesystem::is_directory(folder_/three(scene)/"commands",error);
    read_dialogues(file,room);
    begins_[scene]=file["inizio"].text();ready_[scene]=std::move(room);
}
std::string Rooms::moment(const GameSession& session,int scene)const{
    std::string moment=begins_.at(scene);
    for(auto mark=marks_.rbegin();mark!=marks_.rend();++mark)if(session.story_flag(*mark)){if(const auto found=moments_.find(*mark);found!=moments_.end())moment=found->second;break;}
    // "T04", "T18": the order of the names is that of the story.
    if(const auto first=earliest_.find(scene);first!=earliest_.end())moment=std::max(moment,first->second);
    for(const auto& [later,signs]:signs_)if(later>moment&&std::any_of(signs.begin(),signs.end(),[&](const auto& sign){return session.story_flag(sign.first)==sign.second;}))moment=later;
    return moment;
}
bool Rooms::follow(const GameSession& session){
    const int scene=session.active_scene();const auto room=ready_.find(scene);std::string sheet;
    if(room!=ready_.end()){
        const auto now=moment(session,scene);
        sheet=std::find(sheets_.begin(),sheets_.end(),now)!=sheets_.end()?now:spare_;
    }
    if(sheet.empty()){const bool was=Room::now().scene!=0;if(was)leave();return was;}
    if(Room::now().scene==scene&&sheet==sheet_)return false;
    if(Room::now().scene!=scene){Room::now()=room->second;distinct_words()=distinct_[scene];}
    sheet_=std::move(sheet);return true;
}
std::filesystem::path Rooms::lists()const{return Room::now().scene&&Room::now().own_lists?folder_/three(Room::now().scene)/"commands":std::filesystem::path{};}
}
