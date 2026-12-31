#pragma once
#include "app/config.hpp"
#include "assets/asset_directory.hpp"
#include <filesystem>
#include <string>

namespace lifeline {
// In which language Rio talks freely with this configuration: "it", "en", or
// nothing: the game as it was. English is one complete choice (texts and spoken
// orders) and needs its own files; without them the game stays the original one.
std::string rio_language(const AppConfig& =app_config());
// Looks for the English files: english/, cervello_en/, stanze_en/. To be called
// before the first question; what is missing is written once in the log.
void find_english_rio(const AssetDirectory&);
bool english_rio_installed();
// cervello, stanze, cervello_en, stanze_en: next to the program's folder or one
// step above. The first that has that file, or an empty path.
std::filesystem::path rio_folder(const std::string& name,const char* file);
// For what the player reads: Italian with Italian texts, otherwise English.
const char* shown_text(const char* italian,const char* english);

// The few things of the English language that the game itself must know. What is
// an order and what is not is in english::spoken_as_listed, with
// english::plain_text (app/spoken.hpp).
namespace english {
// The whole sentence is a yes, of four words at most ("Yeah, go ahead.").
bool sounds_like_yes(const std::string& heard);
// The bare order to go out; every longer wording asks for a yes first.
bool leaves_plainly(const std::string& phrase);
// Rio's own line speaks of going out ("Should I head out?").
bool speaks_of_leaving(const std::string& line);
}
}
