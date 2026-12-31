#pragma once
#include "app/spoken.hpp"
#include "game/room.hpp"
#include <filesystem>
#include <functional>
#include <map>
#include <string>
#include <vector>

namespace lifeline {
class GameSession;
namespace json{struct Value;}
// Which rooms are switched on, and for which moments of the story Rio has her
// sheet: prova_rio/stanze/stanze_attive.json, the same file the brain reads
// (cervello/scena.py applies the same rules). Everywhere else, and at any other
// moment, the game stays the original one.
// The moment is the furthest of: the one of the last story flag that is on, the
// first one in which this room can be visited ("inizio_stanza" of tappe.json),
// and those that have no flag of their own but a sign ("segnali").
class Rooms {
    std::filesystem::path folder_,brain_;
    std::vector<int> on_;std::vector<std::string> sheets_;std::string spare_; // spare_: only for tests, the sheet used when one is missing.
    std::vector<unsigned> marks_;std::map<unsigned,std::string> moments_;     // Story flags in order, and the moment each one opens.
    std::map<std::string,std::vector<std::pair<unsigned,bool>>> signs_;std::map<int,std::string> earliest_; // One pair (flag, value) is enough.
    std::map<int,Room> ready_;std::map<int,std::string> begins_;std::map<int,Distinct> distinct_;std::string sheet_;
    bool loaded_=false,dialogues_=false,dialogue_waits_=false;
    void read(int scene);
    void read_dialogues(const json::Value& file,Room&)const;
    void read_only_dialogues(int scene); // A scene without a room of its own: only its questions are open.
    std::string moment(const GameSession&,int scene)const;
public:
    using Log=std::function<void(const std::string&)>;
    // brain: folder of cervello/ (ordini_innocui.json is there).
    void load(const std::filesystem::path& brain,const Log&);
    bool loaded()const{return loaded_;}
    // Puts the room where Rio is now in Room::now(), or an empty one. True when it changes.
    bool follow(const GameSession&);
    void leave(){Room::now()=Room{};distinct_words().clear();sheet_.clear();}
    // Lists of the room, when the game's own folder does not have them.
    std::filesystem::path lists()const;
    const std::string& sheet()const{return sheet_;}
    bool only_first()const{return on_.size()==1&&on_.front()==13;}
    // More than one room or sheet: the brain must be told in advance.
    bool several()const{return on_.size()>1||sheets_.size()>1||!spare_.empty();}
};
}
