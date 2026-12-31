#pragma once
#include "assets/asset_directory.hpp"
#include "media/on_air.hpp"
#include <SDL3/SDL.h>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <vector>

namespace lifeline {
// Subtitles for dialogue cues and movies, Italian or, with the free Rio, English.
// Texts are plain UTF-8 files under data/italian and data/english, so they can be edited without rebuilding the game.
class Subtitles {
public:
    struct Cue {unsigned id=0;std::uint64_t elapsed_ms=0,duration_ms=0;std::uint64_t playback=0;};
    struct Line {std::string text;float y=0;}; // y: 0 bottom, otherwise 0..448 authored height.
private:
    struct Timed {double first=0,last=0;Line line;};
    std::string language_;
    std::map<unsigned,std::vector<std::string>> voices_;
    std::map<std::string,std::vector<Timed>> movies_;
    struct Texture {
        std::string text;float size=0;unsigned max_width=0;int width=0,height=0;
        std::unique_ptr<SDL_Texture,decltype(&SDL_DestroyTexture)> image{nullptr,SDL_DestroyTexture};
    };
    std::map<unsigned,Texture> cache_;
    std::optional<Line> held_;
    Uint64 held_until_=0;
    std::string heard_;
    bool understood_=false;
    Uint64 heard_until_=0;
    unsigned heard_version_=0,heard_drawn_=0;
    std::string around_words_;
    float around_lift_=0;
    std::vector<Line> timed(const std::string& name,double seconds)const;
    float draw(SDL_Renderer*,const Line&,unsigned slot,float bottom,unsigned rgb=0xf5f5f0); // Returns the authored height.
public:
    static bool installed(const AssetDirectory&);
    explicit Subtitles(const AssetDirectory&,std::string language="it");
    const std::string& language()const{return language_;}
    std::optional<Line> voice(const Cue&)const;
    std::vector<Line> movie(const std::string& name,unsigned frame)const;
    // Draws movie lines when one is on screen, otherwise the spoken cue. What is
    // heard around Rio (radio, screens in the room) has its rows in movies.tsv
    // under the name of the track or film, and goes above her line.
    void render(SDL_Renderer*,const std::optional<Cue>&,const std::string& movie,unsigned frame,float bottom=436,const std::string* spoken=nullptr,const std::vector<OnAir::Item>& around={});
    // A small line at the top for the state of the free conversation.
    void render_note(SDL_Renderer*,const std::string&);
    // The box where the player writes what went wrong.
    void render_entry(SDL_Renderer*,const std::string& text);
    // Briefly shows under the microphone panel what the game has understood.
    void heard(std::string text,bool understood);
    void render_heard(SDL_Renderer*,float top);
    std::size_t voice_count()const{return voices_.size();}
};
}
