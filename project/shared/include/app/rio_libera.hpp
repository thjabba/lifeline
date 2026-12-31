#pragma once
#include "app/diary.hpp"
#include "app/rooms.hpp"
#include "game/session.hpp"
#include "speech/backend.hpp"
#include "speech/italian_backend.hpp"
#include <chrono>
#include <deque>
#include <filesystem>
#include <map>
#include <set>
#include <string>

namespace lifeline {
// "Rio libera": decides which sentences go to the local brain, tells it what
// the room is like and hands its answer to the Conversation of the session.
// Switched off, or while the brain is not ready, nothing here has any effect.
class RioLibera {
public:
    enum class Route {game,brain,nothing}; // nothing: not even "not understood" must reach the game.
private:
    std::filesystem::path user_;std::string language_="it";ItalianSpeechFiles files_;Rooms rooms_;
    std::set<std::string> questions_;bool questions_loaded_=false;
    std::map<std::string,std::vector<std::vector<std::string>>> lists_;
    std::uint64_t next_id_;
    struct Pending {std::uint64_t id=0;std::string heard;unsigned score=8000;std::chrono::steady_clock::time_point sent;std::vector<unsigned> lines;std::vector<std::vector<std::string>> done;bool asked=false,follow=false,only_talk=false;std::optional<Conversation::Cut> cut={};};
    std::optional<Pending> pending_;
    // Where she was and what the player saw when the talk key went down: in the
    // three seconds of a sentence she may walk three metres.
    struct Sight {math::Vector4 rio;float turn=0;SceneCamera camera;float half_width=320,half_height=224;std::vector<std::size_t> lit;std::string pointed;};
    std::optional<Sight> sight_;
    static Sight sight(const GameSession&);
    // And the question that was open then: said before it was put, or before it
    // was over, a sentence cannot be its answer.
    struct Begun {std::string context;bool listening=false;};std::optional<Begun> begun_;
    bool awaits_=false;              // Rio has just asked something: yes or no.
    std::string awaits_in_;          // Where: in a dialogue it is worth nothing elsewhere.
    std::vector<unsigned> lines_;    // Recorded lines since the last sentence.
    std::vector<std::vector<std::string>> done_; // Orders given since then.
    Diary* diary_=nullptr;           // Which game this is, and what happened in it.
    std::string game_;std::uint64_t seen_saved_=0,seen_copies_=0;
    std::string note_;std::chrono::steady_clock::time_point note_until_{},starting_since_=std::chrono::steady_clock::now();bool waited_=false,failure_shown_=false,slow_shown_=false;
    bool enabled_=false;
    void log(const std::string& kind,const std::string& text)const;
    void load_questions();
    const std::vector<std::vector<std::string>>& list(const std::string& context);
    std::string question(GameSession&,const SpeechResult&,bool follow,bool listed,bool beyond,bool early,bool only_talk);
    void send(GameSession&,const SpeechResult&,bool follow,bool listed=false,bool beyond=false);
    Route answer_to(GameSession&,const SpeechResult&,const Room::Dialogue&); // In a guided dialogue.
    Conversation::Reply crackle();   // The line is bad: that is what she would say of it.
    std::deque<std::string> said_;   // His last sentences, plain: what is left for the next room must be in one of them.
    bool his(const std::string& text)const;
    std::string facts(const GameSession&)const; // The story flags the brain wants, as JSON.
    std::string items(const GameSession&)const; // What she has on her: number of the item, quantity.
    void tell(GameSession&);                    // She is in another room, or the story has moved on.
    // The player really said the phrase the recognizer believes in.
    bool clear(const std::string& context,const SpeechResult&)const;
    void identify(const GameSession&);
    void show(std::string text,int milliseconds);
    void failed(GameSession&,const std::string& why);
    // What Rio does without being asked. Each habit can be left out, for the
    // tests, naming it in LIFELINE_RIO_SENZA: iniziativa ferma sospiri radio.
    bool starts_=true,stops_=true,sighs_=true,radio_=true,recording_=false,pressed_=false;
    std::uint64_t asking_=0;std::chrono::steady_clock::time_point asked_{}; // The question "anything to say?" on its way.
    std::uint64_t next_ask_=0,greet_until_=0;bool complained_=false;
    unsigned own_=0,empty_presses_=0,mute_=0,odd_=0; // Said first and not answered; the key pressed in silence; answers without a sigh.
    std::optional<Conversation::Cut> cut_;   // For the next sentence.
    void hush(GameSession&);
    void speak_first(GameSession&,bool busy);
    void drop_asking();                      // The player was quicker.
    unsigned sigh(const Conversation::Reply&);
    std::string where(const GameSession&,const Sight&)const; // The part that both questions share.
    void give_back(); // An unanswered sentence: tell its news with the next one.
public:
    RioLibera();
    ~RioLibera();
    // One of the lists of ordini_innocui.json, by vocabulary.
    static Conversation::Orders orders_in(const std::filesystem::path& file,const std::string& key);
    // Once per frame. files: where the Italian lists are.
    // recording: the talk key is down; busy: what he said is still being worked on.
    void update(GameSession&,Diary&,bool enabled,const ItalianSpeechFiles* files,bool recording=false,bool busy=false);
    // Rio may talk freely in this view of this room, at this moment of the story.
    bool here(const GameSession& session)const{return enabled_&&session.conversation().in_room();}
    // Lists that only this room has, or an empty path.
    std::filesystem::path lists()const{return enabled_?rooms_.lists():std::filesystem::path{};}
    void disable(GameSession&);
    // Whether a sentence begun now may go to the brain.
    bool active(const GameSession&)const;
    // Between two views: a sentence heard now is judged when Rio is there.
    bool settling(const GameSession&)const;
    bool within(const GameSession& session)const{return active(session)||settling(session);}
    // An accepted order that nobody gave, heard while the brain cannot judge it:
    // to be treated as a sentence the game does not know.
    bool doubtful(const GameSession&,const SpeechResult&)const;
    void pressed(GameSession&);
    void unheard(GameSession&);
    // Decides for one recognized sentence; brain means it has been sent.
    Route route(GameSession&,const SpeechResult&);
    void ordered(GameSession&,const std::vector<std::string>& words);
    const std::string& note()const{return note_;}
    // The player's "this was wrong" key: a line in the log to find the moment by,
    // then what he wrote about it.
    void mark(const GameSession&);
    void remark(const std::string& text);
    bool waiting()const{return pending_.has_value();}
    bool asked()const{return awaits_;} // Rio waits for a yes or a no.
};
}
