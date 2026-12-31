#pragma once
#include "game/gaze.hpp"
#include "game/objects.hpp"
#include "game/room.hpp"
#include "script/voice_bank.hpp"
#include <cstdint>
#include <deque>
#include <map>
#include <optional>
#include <set>
#include <string>
#include <vector>

namespace lifeline {
class GameSession;
// Rio's free conversation in the rooms that are switched on (game/room.hpp says
// which one she is in). It only acts: gaze, face, one
// gesture, a subtitle. Orders enter the game through GameSession::respond,
// the same door as the player's voice, and only while they are valid.
class Conversation {
public:
    using Words=std::vector<std::string>;
    // One order, in equivalent wordings. allowed: the player gave an order Rio
    // knows, or said yes when she asked; otherwise only a harmless order starts.
    struct Step {std::vector<Words> forms;bool allowed=false;};
    enum class Phase {idle,listening,thinking,speaking};
    struct Reply {
        std::string text;            // Parts divided by '|'.
        unsigned line=0;             // Installed line to play instead, or 0.
        unsigned base=0,gesture=0;
        bool notice=false;           // The program speaks, not Rio.
        std::vector<Step> orders;
        bool later=false;            // Say the text once every order is done.
        std::string ask;             // A question to answer once every order is done.
        std::string beyond;          // The rest of his words, for the room behind the door she is sent through.
        unsigned score=8000;         // Recognition score of the spoken sentence.
        std::optional<math::Vector4> look; // What she is talking about: a glance while she speaks.
        std::uint64_t id=0;          // Of the answer, or 0: to tell the brain that it was cut short.
        unsigned sigh=0;             // One of Rio's own sounds without words, before a silent text.
    };
    // An answer the player has cut short: what had been on the screen until then.
    struct Cut {std::uint64_t id=0;std::string read;};
    struct Event {std::string kind,text;};
private:
    GameSession& game_;
    Phase phase_=Phase::idle;
    bool attentive_=false;           // The talk key is down or being recognized.
    unsigned phase_ticks_=0,sentence_ticks_=0;
    bool held_=false,wants_hold_=false,gesturing_=false,looking_=false;
    script::Objects::PlayingClip clip_{};
    Gaze::Aim before_{},ours_{};
    math::Vector4 held_point_{};unsigned held_ticks_=0; // Where her eyes rest, and since when (up to 3).
    std::optional<math::Vector4> glance_; // Of the reply being spoken.
    struct Part {std::string text;unsigned ticks=0;};
    // tail_: words said while an order starts, shown between recorded lines.
    std::vector<Part> parts_,notice_,tail_;
    unsigned duration_=0,notice_ticks_=0,notice_duration_=0,tail_ticks_=0;
    std::optional<Reply> waiting_;
    std::uint64_t seen_playback_=0,own_playback_=0;
    std::vector<unsigned> lines_;
    struct Queue {std::deque<Step> steps;unsigned waited=0,gap=0,score=8000;bool first=true,counted=false,last_first=false,back=false,last_back=false;std::optional<Reply> after;std::string ask,beyond;Step last;std::string name;std::uint64_t reads=0;unsigned tries=0;} orders_;
    std::vector<Event> events_;
    unsigned idle_ticks_=0;          // In a close-up, waiting for a word: after 28 seconds she complains.
    unsigned quiet_ticks_=0,steady_ticks_=0;        // How long the game has been listening without a break.
    std::string steady_context_;
    std::string dialogue_;unsigned waited_=0; // The guided dialogue she is in, and how long its clock has been still for this answer.
    bool leaving_=false;unsigned leaving_still_=0; // On her way out of the room.
    // Asked to go elsewhere from a close-up: its script still listens for a
    // couple of seconds, but no longer acts on what it hears.
    std::string departing_;unsigned departing_ticks_=0,departing_quiet_=0;
    std::string effect_name_,effect_context_;unsigned effect_ticks_=0; // An order given, and not a sign of it yet.
    // "Go out and go to room two": the second half waits for the other side of the
    // door, one scene away, and is judged again there as if he said it then.
    struct Beyond {std::string text;int from=0,to=0;unsigned ticks=0,quiet=0,lines=0;std::uint64_t playback=0;};
    std::optional<Beyond> beyond_;
    // Of the words she is saying: what has been shown, for the brain.
    std::uint64_t spoken_id_=0;std::string read_,shown_;std::vector<std::string> pieces_;std::optional<Cut> cut_;
    std::uint64_t sigh_=0;std::vector<script::VoiceBank::MimeKey> after_sigh_; // The mouth waits for the end of the sigh.
    // How long nobody has asked or answered anything (her idle complaints do not
    // count), how long she has been free to speak first, and since she last did.
    bool talking_=false,busy_=false;std::uint64_t ticks_=0;unsigned silence_=0,still_=0,since_own_=~0u;
    void follow_silence();
    void follow_dialogue(); // A question is put, or gives way to another.
    void follow_beyond();
    void forget_beyond(const char* why);
    void follow_order();
    bool steady()const;
    bool game_listening()const;
    void event(std::string kind,std::string text){if(events_.size()<64)events_.push_back({std::move(kind),std::move(text)});}
    bool here()const;
    bool panel()const; // The map, the words found or a description is open: the game listens behind it.
    bool standing()const;
    bool resting()const; // Standing or seated, going nowhere.
    void pose(unsigned id,unsigned mode,float speed,float blend);
    void hold();
    void release(bool restart_idle);
    void their_gaze(const Gaze::Aim& now); // What the scripts want, to be put back.
    void look();
    bool glancing()const; // At the thing, not yet back to the camera.
    std::optional<math::Vector4> reachable(math::Vector4 point)const; // As far as her neck goes; nothing if behind.
    void look_away();
    void speak();
    void run_orders();
    void after_orders();
    static const std::string* part(const std::vector<Part>&,unsigned tick);
public:
    explicit Conversation(GameSession& game):game_(game){}
    Conversation(const Conversation&)=delete;
    Conversation& operator=(const Conversation&)=delete;
    // The room and its close-ups, outside every other activity.
    bool possible()const;
    // There, but for a moment between two views: a sentence can wait.
    bool settling()const{return in_room()&&((here()&&!possible())||(game_listening()&&!steady()));}
    // Out of the room, or maybe out, said in that view: it cannot be undone.
    static bool exits(const std::string& context,const Words&);
    // The closed list of orders that change nothing in the story, by vocabulary.
    // What is not there moves the story on, also in rooms nobody has prepared
    // yet; no list, nothing harmless.
    using Orders=Room::Orders;
    static void harmless_orders(Orders); // Tests only: another list for the room.
    static bool harmless(const std::string& context,const Words&);
    // Harmless too, or only now: some orders are after a thing has happened.
    bool harmless_now(const Words&)const;
    static bool travels(const std::string& context,const Words&); // To another place, or away from this one.
    bool leaving()const{return leaving_;}
    void given(const Words&);          // These words have just gone to the game.
    static bool place(const std::string& context); // A view of the room where she is, or one of its open dialogues.
    // A guided dialogue where she may chat: the scene directs her, so only her
    // mouth and the subtitle are ours, and the game is never told of the sentence.
    static const Room::Dialogue* dialogue(const std::string& context);
    const Room::Dialogue* guided()const;
    // Tests only: as it was, after nine seconds in a close-up a free sentence
    // also reaches the game, as one it does not know.
    static bool& nine_seconds(){static bool on=false;return on;}
    bool in_room()const;
    // Whether the game would do something with these words right now.
    bool valid(const Words&)const;
    bool walking()const;
    bool seated()const;
    void listen();               // Talk key pressed: Rio looks at the camera.
    // The talk key is down, whatever the view: nothing new begins meanwhile.
    void recording(bool on){talking_=on;}
    // Rio stops at once: text, face and a recorded line of her own, never the game's.
    void hush();
    std::optional<Cut> take_cut(){auto r=std::move(cut_);cut_.reset();return r;}
    // Rio may say something nobody has asked for: standing or seated, no voice,
    // panel, order, fight or key. In updates of the game, as the three counts.
    bool free_moment()const;
    std::uint64_t ticks()const{return ticks_;}
    unsigned silence()const{return silence_;}
    unsigned still()const{return still_;}
    unsigned since_own()const{return since_own_;}
    bool begin(Reply);           // Only words: orders and questions to confirm are dropped.
    void unheard();              // Nothing to answer: back to what she was doing.
    void think();                // The sentence went to the brain.
    void answer(Reply);
    // An order spoken by the player replaces everything still pending.
    void order();
    void cancel_orders(const char* why);
    void end(const char* why,bool restart_idle=true);
    void step();                 // Once per game update, before the scripts.
    // Scene, loading or pause: let go at once. A pause keeps the program's
    // own message, which goes on when the game does.
    void abandon(const char* why,bool keep_notice=false);
    Phase phase()const{return phase_;}
    bool thinking()const{return phase_==Phase::thinking;}
    std::uint64_t own_playback()const{return own_playback_?own_playback_:sigh_;} // Of a recorded line that answers, or of her sigh, or 0.
    bool holding()const{return held_;}
    bool ordering()const{return pending_orders()||!orders_.last.forms.empty()||beyond_;}
    std::size_t pending_orders()const{return orders_.steps.size()+(orders_.after||!orders_.ask.empty()?1:0);}
    const std::string* subtitle()const;
    std::vector<unsigned> take_lines(){auto r=std::move(lines_);lines_.clear();return r;}
    std::vector<Event> take_events(){auto r=std::move(events_);events_.clear();return r;}
};
}
