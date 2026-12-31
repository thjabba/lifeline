#include "app/rio_language.hpp"
#include "app/spoken.hpp"
#include "speech/italian_backend.hpp"
#include <SDL3/SDL.h>
#include <algorithm>
#include <iostream>
#include <regex>
#include <set>
#include <sstream>
#include <vector>

namespace lifeline {
namespace {
bool english_files=false;
std::filesystem::path program_folder(){const auto* base=SDL_GetBasePath();const std::string t(base?base:"");return std::filesystem::path(std::u8string(t.begin(),t.end()));}
}
std::filesystem::path rio_folder(const std::string& name,const char* file){
    const auto here=program_folder();std::error_code error;
    for(const auto& folder:{here/"rio"/name,here/".."/name,here/"../.."/name})if(std::filesystem::is_regular_file(folder/file,error))return folder.lexically_normal();
    return {};
}
void find_english_rio(const AssetDirectory& assets){
    std::string missing;const auto need=[&](bool there,const char* what){if(!there)missing+=(missing.empty()?"":", ")+std::string(what);};
    const auto files=italian_speech_files(assets.resolve("resources.tsv").parent_path(),program_folder(),"en");std::error_code error;
    need(files.installed(),"english/voice");need(std::filesystem::is_directory(files.commands,error),"english/commands");
    need(assets.file_exists("english/voices.tsv"),"english/voices.tsv");
    need(!rio_folder("cervello_en","servizio.py").empty(),"cervello_en");need(!rio_folder("stanze_en","stanze_attive.json").empty(),"stanze_en");
    english_files=missing.empty();
    static std::string told;if(missing!=told&&app_config().text_language==TextLanguage::english)std::cout<<"English Rio: "<<(missing.empty()?"installed":"not installed, the game stays the original one: "+missing)<<'\n';
    told=missing;
}
bool english_rio_installed(){return english_files;}
std::string rio_language(const AppConfig& c){
    if(!c.rio_libera)return {};
    if(c.text_language==TextLanguage::italian&&c.command_language==CommandLanguage::italian)return "it";
    if(c.text_language==TextLanguage::english&&c.command_language==CommandLanguage::english&&english_files)return "en";
    return {};
}
const char* shown_text(const char* italian,const char* english){return app_config().text_language==TextLanguage::italian?italian:english;}

namespace english {
namespace {
std::vector<std::string> split(const std::string& text){std::istringstream in(text);std::vector<std::string> r;for(std::string w;in>>w;)r.push_back(w);return r;}
}
bool sounds_like_yes(const std::string& heard){
    if(heard.find('?')!=std::string::npos)return false;
    auto words=split(plain_text(heard));if(words.empty()||words.size()>4)return false;
    // Whole expressions first: "go right" or "do not" must not pass for a yes word by word.
    static const std::vector<std::vector<std::string>> phrases{{"go","ahead"},{"go","for","it"},{"go","on"},{"do","it"},{"do","that"},{"please","do"},{"of","course"},{"all","right"},{"that","is","right"},{"uh","huh"},{"mm","hmm"},{"mm","hm"},{"by","all","means"},{"why","not"},{"sounds","good"},{"you","bet"},{"i","do"},{"let","us","go"}};
    static const std::set<std::string> yes{"yes","yeah","yep","yup","yea","ya","yah","aye","sure","ok","okay","okey","certainly","absolutely","definitely","fine","alright","correct","exactly","affirmative","perfect","proceed","gladly","right"},
        beside{"please","rio","oh","ah","uh","eh","well","and","so","then","now","very"};
    bool any=false;
    for(std::size_t i=0;i<words.size();){
        std::size_t used=0;for(const auto& p:phrases)if(p.size()<=words.size()-i&&std::equal(p.begin(),p.end(),words.begin()+std::ptrdiff_t(i)))used=std::max(used,p.size());
        if(used){any=true;i+=used;continue;}
        if(yes.contains(words[i]))any=true;else if(!beside.contains(words[i]))return false;
        ++i;
    }
    return any;
}
bool leaves_plainly(const std::string& phrase){const auto p=plain_text(phrase);return p=="leave"||p=="exit"||p=="go out";}
bool speaks_of_leaving(const std::string& line){
    static const std::regex out("\\b(?:(?:go|going|head|heading|step|stepping|walk|walking|get|getting) (?:back )?(?:out|outside)|leave|leaving|exit)\\b");
    static const std::regex not_going("\\b(?:leave|leaving) (?:it|that|this|them|him|her|me|a|the (?!room|cell|suite|bar|hall|house|place))"); // "Leave it there?"
    static const std::regex pieces("\\b(?:get|getting) out of (?:this|here) (?:alive|thing|mess)");
    const auto text=plain_text(line);return std::regex_search(text,out)&&!std::regex_search(text,not_going)&&!std::regex_search(text,pieces);
}
}
}
