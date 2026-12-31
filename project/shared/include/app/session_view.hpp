#pragma once
#include "assets/asset_directory.hpp"
#include <SDL3/SDL.h>
#include <memory>
#include <optional>
#include <span>
#include <string>
namespace lifeline {
class GameSession;
class MenuInput;
class MovieSkipHold;
enum class MenuAction;
class SessionView {
    struct Impl;std::unique_ptr<Impl> impl_;
public:
    SessionView(const AssetDirectory&,SDL_Renderer*,bool silent=false,bool load_game=false,bool title=false);
    SessionView(const AssetDirectory&,SDL_Renderer*,std::unique_ptr<GameSession>,bool silent=true);
    ~SessionView();
    void confirm();
    bool cancel();
    void event(const SDL_Event&,SDL_JoystickID selected_gamepad);
    void event(const SDL_Event&,MenuInput&);
    void action(MenuAction);
    std::string status() const;
    void render();
    // Shows a recognized phrase; also used by the rehearsal tool.
    void heard(const std::string& text,bool understood);
    // Rehearsal only: a recorded sentence, or its text, instead of the microphone.
    bool speak(std::span<const std::int16_t> pcm16000);
    bool say(const std::string& text);
    bool conversing()const;
    bool rio_ready()const;
    void movie_skip_hold(std::shared_ptr<MovieSkipHold>);
    bool return_to_title()const;
    bool options_requested()const;
    bool quit_requested()const;
    std::optional<unsigned> title_selection()const;
    bool settings_open()const;
    void finish_options();
};
}
