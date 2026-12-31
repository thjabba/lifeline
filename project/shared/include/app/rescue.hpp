#pragma once
#include "game/session.hpp"
#include <SDL3/SDL_render.h>
#include <ctime>
#include <deque>
#include <filesystem>
#include <memory>
#include <optional>
#include <string>
#include <vector>

namespace lifeline {
// The safety net: an error of a script must not cost the game, nor must a PC
// that goes off. Entering a room, the diary keeps that moment here: what a save
// would hold, the door Rio came from, a copy of the diary and, through the
// brain, one of the conversation. Then a new session can enter that room again.
// Everything is in <user>/ripresa/; the player's saves are not touched.
class Rescue {
public:
    // uses: how many times it was tried; after two, the room before is better.
    struct Point {GameSession::Entrance at;std::uint64_t mark=0;unsigned uses=0;std::time_t when=0;};
private:
    std::filesystem::path user_;
    std::deque<Point> points_;       // The last three rooms, the newest last.
    bool open_=false;                // A game is going on: if it stays written, it was cut short.
    bool stale_=true;                // The points belong to a game that is no longer played.
    bool lent_=false;                // The last use was a restart, not an error: given back later.
    const GameSession* session_=nullptr;std::uint64_t seen_=0,resumed_=0;unsigned looks_=0;
    std::deque<std::string> orders_; // For the report of an error.
    std::filesystem::path file()const{return user_/"ripresa"/"punti.bin";}
    void read();
    void write()const;
    void sweep()const;
    bool usable();
public:
    static Rescue& instance();
    void folder(const std::filesystem::path& user);
    // Told by the diary, which sees every session, update and order.
    void watch(const GameSession&);
    void unwatch(const GameSession&);
    void other_game(std::uint64_t loaded_mark);
    void order(const std::string& context,std::span<const std::string> words,bool understood);
    // Ten times a second: the mark for the room just entered, or zero.
    std::uint64_t due();
    void keep(std::uint64_t mark);
    // The last run did not end by itself: when that room was entered.
    std::optional<std::time_t> interrupted();
    // The player leaves the game: nothing to resume.
    void close();
    // Whether an error now belongs to a game, and not to the title screen.
    bool playing()const;
    // Writes the report of an error, while its session still exists.
    void failed(const std::string& what);
    // A session about to enter the last good room; null when there is none.
    std::unique_ptr<GameSession> resume(const AssetDirectory&,bool silent,bool after_error,std::optional<std::uint32_t> seed={});
    const std::deque<Point>& points()const{return points_;}
};
// A few words about it over the picture, one line below Rio's own notes
// (RioLibera::note), which may be there at the same time.
class RescueNotice {
    std::string text_;std::uint64_t until_=0;float scale_=0,width_=0,height_=0;
    std::unique_ptr<SDL_Texture,decltype(&SDL_DestroyTexture)> image_{nullptr,SDL_DestroyTexture};
public:
    void say(std::string text);
    void render(SDL_Renderer*);
};
}
