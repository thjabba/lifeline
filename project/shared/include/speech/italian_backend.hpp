#pragma once
#include "speech/backend.hpp"
#include <filesystem>
#include <string>

namespace lifeline {
// Files used by the Italian recognizer, all inside the game folder.
struct ItalianSpeechFiles {
    std::filesystem::path runtime,model,pieces,commands;
    // The same vocabulary name can mean other things in another scene (os_077):
    // first the list of the room where Rio may talk freely (room/os_077.tsv),
    // then one with the scene number (commands/061-os_077.tsv), then the common one.
    std::filesystem::path room;int scene=0;
    // "it" or "en": the words of a yes and a no, the thresholds and, in English,
    // the check that an order is not a piece of a story ("you read the magazine").
    std::string language="it";
    // Phrase list of one vocabulary, e.g. "os_602.ctx" -> commands/os_602.tsv.
    std::filesystem::path list(const std::string& context)const;
    bool installed()const;
    bool covers(const std::string& context)const;
};
// language "en": the folder "english" beside "italian", with the same contents.
ItalianSpeechFiles italian_speech_files(const std::filesystem::path& data,const std::filesystem::path& application,std::string language="it");
// English only: the transcript tells or asks something instead of ordering the phrase.
// sound: how near the sound is to the phrase (Risultato::puro). From -12 up one unknown word
// before it is a slip of the pen; without it only the words are compared.
bool english_not_an_order(const std::string& heard,const std::string& phrase,double sound=-99);
// Listens in Italian and answers with the canonical phrases of the original
// vocabulary, so grammar, scripts and game logic stay unchanged.
std::unique_ptr<SpeechBackend> make_italian_speech_backend();
}
