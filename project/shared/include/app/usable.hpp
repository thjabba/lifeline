#pragma once
#include "core/math.hpp"
#include <SDL3/SDL.h>
#include <filesystem>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <utility>
#include <vector>

namespace lifeline {
class GameSession;
// "Che cosa posso fare qui": while its key is held, and for a few seconds, the
// names of what the game accepts in this view, near the things when they are on
// the screen, otherwise in a small box. Names only, never what they are for.
// stanze/nomi.tsv says them (strumenti/fai_nomi.py writes it from the rooms and
// the spoken lists); without the file nothing is ever shown.
class Usable {
    using Conditions=std::vector<std::pair<unsigned,bool>>;
    struct Row {std::string name;std::optional<math::Vector4> at;std::vector<std::vector<std::string>> orders;Conditions when;};
    struct Goal {Conditions when;std::string text;};
    std::filesystem::path folder_;std::string language_="it";
    void follow_language(); // Another language: other names and goals.
    std::map<std::pair<int,std::string>,std::vector<Row>> rows_;
    std::vector<Goal> goals_;
    bool names_read_=false,goals_read_=false;
    bool held_=false;Uint64 until_=0,listened_=0,listed_=0;
    std::string context_;
    std::vector<const Row*> now_;
    struct Texture {float size=0;int width=0,height=0;std::unique_ptr<SDL_Texture,decltype(&SDL_DestroyTexture)> image{nullptr,SDL_DestroyTexture};};
    std::map<std::string,Texture> cache_;
    static bool enabled();            // Rio libera, Italian texts and spoken orders.
    static bool holds(GameSession&,const Conditions&);
    static bool free_view(GameSession&); // Nothing open over the room, no film, no fight, no dialogue.
    void read_names();
    void list(GameSession&);
    const Texture& text(SDL_Renderer*,const std::string&,float size,unsigned rgb);
public:
    Usable();
    void key(bool down,GameSession&);
    void release(){held_=false;}
    void clear(){held_=false;until_=0;}
    // output: size of the picture the scene is drawn in, centred in the window.
    void render(SDL_Renderer*,GameSession&,unsigned output_width,unsigned output_height);
    // Of stanze/obiettivi.json: the first whose conditions all hold, or empty.
    std::string goal(GameSession&);
    void forget_goals(){goals_read_=false;} // The file is read again at every pause.
};
}
