#pragma once
#include <cstdint>
#include <filesystem>
#include <memory>
#include <optional>
#include <string>

namespace lifeline {
// The hidden local program that answers for Rio (prova_rio/PROTOCOLLO.md).
// One per process: it outlives the views, and never touches game objects.
// Every call returns at once; the network, 127.0.0.1 only, has its own threads.
class RioService {
    struct Impl;std::unique_ptr<Impl> impl_;
    RioService();
public:
    enum class State {off,starting,ready,failed};
    struct Reply {std::uint64_t id=0;int status=0;std::string body,error;unsigned ms=0;};
    static RioService& instance();
    ~RioService();
    RioService(const RioService&)=delete;
    RioService& operator=(const RioService&)=delete;
    // language: "it" for cervello/servizio.py, "en" for cervello_en/servizio.py. To
    // change it, stop() first.
    void start(const std::filesystem::path& user,const std::string& language="it");
    void stop();
    State state()const;
    std::string reason()const;
    // Which game is played. from: the save it was loaded from; before: the game
    // in which that save was made, if known. Both may be empty.
    void session(const std::string& game,const std::string& from={},const std::string& before={});
    // The game has just been saved: the service keeps the conversation as it is now.
    void saved(const std::string& game,const std::string& mark);
    // The room where Rio is and its story flags: the brain reads its new
    // instructions at once instead of at the first sentence.
    void scene(const std::string& json);
    // A new sentence replaces the one still waiting for an answer.
    void ask(std::uint64_t id,std::string json);
    // Whether Rio has something to say by herself: same place, same answer, but
    // to be asked only when no sentence is waiting.
    void ask_first(std::uint64_t id,std::string json);
    std::optional<Reply> take();
    void cancel();
};
}
