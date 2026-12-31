#pragma once
#include "game/session.hpp"
#include <array>
#include <filesystem>
#include <fstream>
#include <map>
#include <optional>
#include <string>
#include <vector>

namespace lifeline {
// Rio's diary (DIARIO.md): what happens while the game is played, one line of
// JSON for each thing, in a text file that follows the saves: empty in a new
// game, back to how it was in a loaded one. It only looks: the game, its state
// and its save files do not know about it, and a disk that fails stops nothing.
class Diary {
    GameSession& session_;std::filesystem::path folder_;
    std::string name_,from_,saved_;  // This game; the save it comes from; the last copy made.
    std::string text_,rows_;         // The whole diary, and the lines not written yet.
    std::size_t copied_=0;std::ofstream out_;bool behind_=false;std::uint64_t retry_=0; // The file lacks something: write it all again.
    std::uint64_t ticks_=0,base_=0;  // Updates in this file; tenths of a second before it.
    std::uint64_t loads_=0,writes_=0,copies_=0,playback_=0;std::string movie_;
    int active_=0,scene_=0;bool over_=false;
    struct Flag {std::uint32_t id=0;bool value=false;unsigned changes=0;};
    std::vector<Flag> flags_;std::map<int,int> items_;
    int health_=0,health_now_=0;std::uint64_t health_since_=0;
    struct Foe {std::string model;int family=0;bool dead=false;};
    struct Fight {
        std::uint64_t begun=0,tenths=0,hit=0;int scene=0,health=0,low=0,capsules=0,held=0,used=0,hits=0;bool told=false;
        std::vector<Foe> foes;std::array<int,3> places{-1,-1,-1};std::map<std::string,int> orders;
    };
    std::optional<Fight> fight_;
    std::uint64_t tenths()const{return base_+ticks_/6;}
    void row(const char* what,const std::string& rest={}){row(what,rest,tenths(),scene_);}
    void row(const char* what,const std::string& rest,std::uint64_t tenths,int scene);
    void open(bool loaded);
    void baseline();
    void write();
    bool put(const std::string& text);
    void copy();
    void prune();
    void flags(bool tell);
    void items(bool tell);
    void health();
    void fight();
    void fight_begun();
    void fight_over(bool lost);
    void step();
    void ordered(const std::string& context,std::span<const std::string> words,bool understood);
public:
    explicit Diary(GameSession&);
    ~Diary();
    Diary(const Diary&)=delete;
    Diary& operator=(const Diary&)=delete;
    // Everything known so far goes to the disk.
    void settle();
    const std::string& game()const{return name_;}   // Empty outside a game.
    const std::string& from()const{return from_;}   // Only after a load.
    const std::string& saved()const{return saved_;} // The save the last copy belongs to,
    std::uint64_t copies()const{return copies_;}    // and how many have been made.
    std::string file()const{return name_.empty()||behind_?std::string{}:name_+".jsonl";}
};
}
