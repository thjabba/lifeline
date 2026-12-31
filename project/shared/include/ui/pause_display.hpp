#pragma once
#include "assets/asset_directory.hpp"
#include "ui/pause.hpp"
#include "ui/text_language.hpp"
#include <memory>
#include <string>
struct SDL_Renderer;
namespace lifeline {
class PauseDisplay {
    struct Impl;std::unique_ptr<Impl> impl_;
public:
    PauseDisplay(const AssetDirectory&,SDL_Renderer*);
    ~PauseDisplay();
    // goal: what there is to do now, over the panel; empty, nothing.
    void render(const Pause&,TextLanguage=TextLanguage::english,const std::string& goal={});
};
}
