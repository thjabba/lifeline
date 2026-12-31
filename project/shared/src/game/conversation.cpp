#include "game/session.hpp"
#include <algorithm>
#include <cctype>

namespace lifeline {
namespace {
constexpr unsigned second=60,think_gesture=72;
constexpr unsigned any_sigh=665,longest_sigh=2000; // The one in the bank of every room; milliseconds.
constexpr unsigned longest_sentence=60*second; // The idle wait always resumes by then.
// An order read by a close-up in the very step in which its script goes back
// to listening, at the end of a line or of a gesture, is lost, and that
// close-up then ignores every order for minutes. One step earlier or later it
// works: a player hits that step once in a blue moon, this code would always.
constexpr unsigned steady_listening=12,steady_polling=4;
// Letters of a UTF-8 text, with accented vowels folded for the mouth.
std::string mouth_letters(const std::string& text){
    std::string result;
    for(std::size_t i=0;i<text.size();++i){
        const auto c=static_cast<unsigned char>(text[i]);
        if(c<0x80){result+=char(std::tolower(c));continue;}
        if(c==0xc3&&i+1<text.size()){
            const auto d=static_cast<unsigned char>(text[++i])|0x20u;
            result+=d>=0xa0&&d<=0xa5?'a':d>=0xa8&&d<=0xab?'e':d>=0xac&&d<=0xaf?'i':d>=0xb2&&d<=0xb6?'o':d>=0xb9&&d<=0xbc?'u':'.';
        }else if((c&0xc0)!=0x80)result+=' ';
    }
    return result;
}
std::size_t characters(const std::string& text){return std::size_t(std::count_if(text.begin(),text.end(),[](char c){return (static_cast<unsigned char>(c)&0xc0)!=0x80;}));}
// Vowels select poses 1..5 of the same expression, about 14 letters a second.
unsigned mouth(const std::string& text,unsigned base,std::vector<script::VoiceBank::MimeKey>& keys){
    unsigned total=0;const auto add=[&](unsigned pose,unsigned ticks,float weight){keys.push_back({base,pose,ticks,weight});total+=ticks;};
    add(base,4,0);
    for(const char c:mouth_letters(text)){
        const auto vowel=std::string_view("aiueo").find(c);
        if(vowel!=std::string_view::npos)add(base+1+unsigned(vowel),6,.72f);
        else if(c==',')add(base,12,0);
        else if(c=='.'||c=='?'||c=='!'||c==':'||c==';')add(base,22,0);
        else if(c==' ')add(base,2,0);
        else if(c=='m'||c=='b'||c=='p')add(base,4,0);
    }
    add(base,10,0);return total;
}
std::vector<std::string> split_parts(const std::string& text){
    std::vector<std::string> result;std::size_t at=0;
    for(;;){
        const auto next=text.find('|',at);auto piece=text.substr(at,next==std::string::npos?next:next-at);
        const auto first=piece.find_first_not_of(" \t\r\n"),last=piece.find_last_not_of(" \t\r\n");
        if(first!=std::string::npos)result.push_back(piece.substr(first,last-first+1));
        if(next==std::string::npos)return result;at=next+1;
    }
}
std::string joined(const Conversation::Words& words){std::string r;for(const auto& w:words)r+=(r.empty()?"":" + ")+w;return r;}
}
namespace {
// The pointer with the name of an object is part of every close-up, and the
// game listens with it; an opened description or control is a panel.
bool panel_open(const Interaction& i){return i.view()==Interaction::View::description||i.view()==Interaction::View::controls;}
std::string lower(std::string text){for(auto& c:text)c=char(std::tolower(static_cast<unsigned char>(c)));return text;}
std::string bare(const std::string& context){return lower(context.substr(0,context.rfind('.')));} // "ai_013.ctx": "ai_013"
bool open_room(const std::string& context){return bare(context)==Room::now().open;}
}
bool Conversation::place(const std::string& context){
    return Room::now().scene&&(Room::now().places.contains(bare(context))||dialogue(context));
}
const Room::Dialogue* Conversation::dialogue(const std::string& context){
    const auto& all=Room::now().dialogues;const auto found=all.find(bare(context));return found==all.end()?nullptr:&found->second;
}
const Room::Dialogue* Conversation::guided()const{return in_room()?dialogue(game_.context_.name()):nullptr;}
bool Conversation::in_room()const{const int scene=Room::now().scene;return scene&&game_.active_scene_==scene&&game_.scene_number()==scene&&place(game_.context_.name());}
bool Conversation::game_listening()const{return game_.listening();}
bool Conversation::panel()const{return game_.navigator_.active()||game_.keyword_panel_.active()||panel_open(game_.interaction_);}
bool Conversation::here()const{
    const auto& g=game_;
    return in_room()&&g.context_.ready()&&
        !g.combat_panel_.active()&&!g.inventory_panel_.active()&&!g.control_panel_.active()&&
        !g.movies_.fullscreen_visible()&&!g.interface_.scene_suspended();
}
bool Conversation::possible()const{
    // While Rio leaves a close-up, or reaches it, the words of one view are
    // still loaded and the actions are already those of the other.
    // A dialogue may be put while she strolls, with the room's actions still on.
    return here()&&game_.listening()&&(guided()||open_room(game_.context_.name())==game_.objects_.automatic_commands());
}
bool Conversation::steady()const{
    // Mode 7: Rio gets up or steps away; the room only keeps the last word for later.
    if(steady_ticks_<steady_listening||!departing_.empty())return false;
    if(game_.objects_.automatic_commands())return game_.objects_.route_mode()!=7;
    if(const auto cue=game_.voice_.playing_cue()){if(cue->elapsed_ms+150>cue->duration_ms)return false;}
    else if(quiet_ticks_<steady_listening)return false;
    // A suspended script (held_) was already waiting for a word.
    return held_||game_.speech_.poll_run()>=steady_polling||
        game_.navigator_.active()||game_.inventory_panel_.active()||game_.keyword_panel_.active()||game_.control_panel_.active();
}
namespace {
std::string last_word(const Conversation::Words& words){
    std::string r;if(!words.empty())for(const char c:words.back())if(c!='.')r+=char(std::tolower(static_cast<unsigned char>(c)));
    return r;
}
}
bool Conversation::exits(const std::string& context,const Words& words){
    if(dialogue(context))return false; // An answer, whatever its last word.
    const auto& room=Room::now();if(room.outside.contains(last_word(words)))return true;
    const auto door=room.doors.find(bare(context));return door!=room.doors.end()&&door->second.contains(lower(joined(words)));
}
bool Conversation::travels(const std::string& context,const Words& words){return exits(context,words)||(!dialogue(context)&&Room::now().elsewhere.contains(last_word(words)));}
void Conversation::harmless_orders(Orders list){
    Orders low;for(const auto& [context,orders]:list)for(const auto& order:orders)low[lower(context)].insert(lower(order));
    Room::now().harmless=std::move(low);
}
bool Conversation::harmless(const std::string& context,const Words& words){
    const auto& list=Room::now().harmless;const auto found=list.find(bare(context));
    return found!=list.end()&&!words.empty()&&found->second.contains(lower(joined(words)));
}
bool Conversation::harmless_now(const Words& words)const{
    const auto& context=game_.context_.name();if(harmless(context,words))return true;
    const auto& list=Room::now().harmless_if;const auto found=list.find(bare(context));if(found==list.end()||words.empty())return false;
    const auto order=lower(joined(words));
    // The story flags are read here, in the step in which the order would start.
    return std::any_of(found->second.begin(),found->second.end(),[&](const auto& some){return some.orders.contains(order)&&
        std::all_of(some.when.begin(),some.when.end(),[&](const auto& any){return std::any_of(any.begin(),any.end(),[&](const auto& pair){return game_.story_flag(pair.first)==pair.second;});});});
}
void Conversation::given(const Words& words){
    idle_ticks_=0;busy_=true;
    leaving_=exits(game_.context_.name(),words);leaving_still_=0;
    departing_=travels(game_.context_.name(),words)&&!game_.objects_.automatic_commands()?game_.context_.name():std::string{};departing_ticks_=departing_quiet_=0;
    // These are obeyed, or refused, without a word or a step; the special
    // words do nothing until they are found.
    const auto last=last_word(words);effect_name_.clear();effect_ticks_=0;
    for(const char* silent:{"stop","get up","sit down","hurry up","slow down","wake up","change return",
        "sexy pose","camera check","microphone check","catergory game","break time","zoom in","she sells"})if(last==silent)return;
    effect_name_=joined(words);effect_context_=game_.context_.name();
}
void Conversation::follow_order(){
    const bool speaking=game_.voice_.speaking(),listening=game_.listening();const auto& context=game_.context_.name();
    quiet_ticks_=speaking?0:std::min(quiet_ticks_+1,second);
    if(game_.objects_.automatic_commands()||!listening||context!=steady_context_)idle_ticks_=0;else if(!held_)++idle_ticks_;
    if(!listening||context!=steady_context_){steady_ticks_=0;steady_context_=context;}else if(steady_ticks_<second)++steady_ticks_;
    if(!departing_.empty()){
        departing_quiet_=speaking?0:departing_quiet_+1;
        if(context!=departing_||departing_quiet_>second||++departing_ticks_>5*second)departing_.clear();
    }
    if(leaving_){
        leaving_still_=departing_.empty()&&listening&&game_.objects_.automatic_commands()&&standing()?leaving_still_+1:0;
        if(leaving_still_>second)leaving_=false; // She has stopped after all.
    }
    if(!effect_name_.empty()){
        if(!listening||speaking||context!=effect_context_||walking()||phase_!=Phase::idle)effect_name_.clear();
        else if(++effect_ticks_>4*second){event("ordine senza effetto",effect_name_);effect_name_.clear();}
    }
}
bool Conversation::valid(const Words& words)const{
    if(words.empty()||!game_.context_.ready())return false;
    const auto parsed=game_.context_.grammar().parse(words);
    if(parsed.command<0||parsed.matched_words!=words.size())return false;
    // In the open room the scene's own table tells whether anything happens.
    return guided()||!game_.objects_.automatic_commands()||game_.objects_.action_for(parsed.command)!=-1;
}
bool Conversation::walking()const{
    const auto& o=game_.objects_;return o.travelling()||(o.automatic_commands()&&(o.route_mode()==1||o.route_mode()==2));
}
bool Conversation::seated()const{const auto& o=game_.objects_;return o.automatic_commands()&&o.route_mode()==5;}
bool Conversation::standing()const{const auto& o=game_.objects_;return !o.travelling()&&(!o.automatic_commands()||o.route_mode()==0);}
bool Conversation::resting()const{return standing()||(seated()&&!game_.objects_.travelling());}
void Conversation::pose(unsigned id,unsigned mode,float speed,float blend){
    // Only decoration: a scene that has already put Rio away must not fail for it.
    try{game_.objects_.gesture(id,mode,speed,blend);}catch(const std::exception&){}
}
void Conversation::hold(){
    // In a dialogue the silence goes on being counted, unless its own switch is
    // on: then for ten seconds at most, and never while a riddle is open.
    if(const auto* now=guided();now&&(!Room::now().dialogue_waits||now->kind=='D'||waited_>=10*second))return;
    // Behind a panel she only talks: poses, gaze and waits are left to the game.
    if(held_||panel()||!resting()||!game_.listening()||game_.speech_.result()!=-1||!game_.process_->command_quiet())return;
    if(!game_.objects_.automatic_commands()&&game_.speech_.poll_run()<steady_polling)return; // Not yet back to listening.
    held_=true;wants_hold_=false;gesturing_=false;clip_=game_.objects_.playing_clip();game_.process_->hold_command(true);
}
void Conversation::release(bool restart_idle){
    if(held_){
        auto& o=game_.objects_;
        // A new command has already released the worker and owns the pose.
        if(game_.process_->command_held()){
            if(gesturing_&&o.playing_clip().id!=clip_.id)pose(clip_.id,clip_.mode,clip_.speed,.05f);
            game_.process_->hold_command(false);
            // The unanswered-sentence event closes gestures gracefully and
            // starts the wait again, exactly as an unknown sentence does.
            if(restart_idle&&!guided()&&o.automatic_commands()&&standing()&&game_.speech_.result()==-1)game_.recognition_failure(-2);
        }
    }
    held_=wants_hold_=gesturing_=false;
}
void Conversation::their_gaze(const Gaze::Aim& now){
    // Whatever a script asked meanwhile is what must come back afterwards.
    // Modes, point and speed are three separate requests, and a walk makes only
    // the last two: what is still as we left it must not be taken for its own,
    // or she would go on following her steps with her head for the whole walk.
    if(!looking_){before_=now;return;}
    const auto& p=now.target;const auto& q=ours_.target;
    if(now.eyes!=ours_.eyes){before_.eyes=now.eyes;before_.head=now.head;before_.body=now.body;}
    else{if(now.head!=ours_.head)before_.head=now.head;if(now.body!=ours_.body)before_.body=now.body;}
    if(p.x!=q.x||p.y!=q.y||p.z!=q.z||now.relative!=ours_.relative){before_.target=p;before_.relative=now.relative;}
    if(now.speed!=ours_.speed)before_.speed=now.speed;
}
void Conversation::look(){
    if(panel()||guided()){look_away();return;}
    auto& gaze=game_.objects_.gaze();their_gaze(gaze.aim());
    const auto seen=glance_?reachable(*glance_):std::nullopt;
    if(!seen)glance_.reset(); // Behind, or she has turned: no more, or her head would swing.
    auto point=glancing()?*seen:game_.camera_.current().eye;
    // Ours can be told from any request of a script, even for the same things:
    // a hair above the point, an odd speed, and eyes that hold a point already
    // reached (2) instead of following it (1), which no script asks for.
    point.y+=.002f;const auto moved=point+held_point_*-1.f;
    if(!looking_||math::dot_xyz(moved,moved)>.25f){held_point_=point;held_ticks_=0;}
    looking_=true;gaze.modes(held_ticks_<3?1:2,1,0);if(held_ticks_<3)++held_ticks_;
    gaze.speed(.0801f);gaze.target(point);ours_=gaze.aim();
}
std::optional<math::Vector4> Conversation::reachable(math::Vector4 point)const{
    // Eyes and head turn about sixty degrees in all: farther to one side she
    // turns as far as she can (past that the native limits would bend her neck
    // up or down), and what is behind her shoulders is not looked at.
    const auto body=game_.objects_.actor_world();const auto up=math::normalize_xyz(body.columns[1]),front=math::normalize_xyz(body.columns[2]);
    const auto from=point+body.columns[3]*-1.f;const float height=math::dot_xyz(from,up);const auto level=from+up*-height;
    const float far_=std::sqrt(math::dot_xyz(level,level)),along=math::dot_xyz(level,front);
    if(far_<1)return point;
    if(along<-.38f*far_)return {}; // 112 degrees
    if(along>=.57f*far_)return point; // 55 degrees
    const auto side=math::normalize_xyz(level+front*-along);
    auto turned=body.columns[3]+up*height+front*(.57f*far_)+side*(.82f*far_);turned.w=1;return turned;
}
bool Conversation::glancing()const{
    // Back to the camera for the last moment, or as soon as the player talks.
    constexpr unsigned back=45;
    if(!glance_||phase_!=Phase::speaking||attentive_)return false;
    if(!own_playback_)return phase_ticks_+back<duration_;
    const auto cue=game_.voice_.playing_cue();return cue&&cue->playback==own_playback_&&cue->elapsed_ms+back*1000/second<cue->duration_ms;
}
void Conversation::look_away(){
    if(!looking_)return;auto& gaze=game_.objects_.gaze();const auto now=gaze.aim();their_gaze(now);looking_=false;
    const auto on=[](const Gaze::Aim& a){return a.eyes>0||a.head>0||a.body>0;};
    if(!on(before_)&&on(now))before_.speed=.2f; // Nothing to look at: her head goes back gently.
    gaze.aim(before_);
}
void Conversation::follow_dialogue(){
    // What was being said, asked or obeyed belongs to the moment before.
    const auto now=guided()?game_.context_.name():std::string{};if(now==dialogue_)return;
    dialogue_=now;abandon("altro momento del gioco");tail_.clear();
}
void Conversation::listen(){
    follow_dialogue();
    if(!possible())return;
    attentive_=true;
    if(phase_==Phase::idle){phase_=Phase::listening;phase_ticks_=sentence_ticks_=0;look();if(!guided())hold();}
}
void Conversation::hush(){
    // The program's own messages stay, and so do the orders she is obeying.
    const bool speaking=phase_==Phase::speaking&&notice_.empty();
    if(!speaking&&tail_.empty())return;
    // Three fifths of the last part are enough to have read it all.
    bool all=false;auto read=read_;
    if(speaking&&own_playback_){
        const auto cue=game_.voice_.playing_cue();const bool on=cue&&cue->playback==own_playback_&&cue->duration_ms;read.clear();
        const auto part=on?std::min(pieces_.size(),std::size_t(cue->elapsed_ms*pieces_.size()/cue->duration_ms)+1):pieces_.size();
        for(std::size_t i=0;i<part;++i)read+=(i?" ":"")+pieces_[i];
        all=!on||cue->elapsed_ms*10>=cue->duration_ms*8;
    }else{
        const auto& parts=speaking?parts_:tail_;unsigned at=speaking?phase_ticks_:tail_ticks_;std::size_t i=0;
        while(i<parts.size()&&at>=parts[i].ticks)at-=parts[i++].ticks;
        all=i>=parts.size()||(i+1==parts.size()&&at*5>=parts[i].ticks*3);
    }
    event("zittita",all?"aveva finito":read);
    if(!all&&spoken_id_)cut_=Cut{spoken_id_,std::move(read)};
    tail_.clear();if(!speaking)return;
    game_.voice_.mime_stop();game_.voice_.reply_stop();own_playback_=sigh_=0;after_sigh_.clear();parts_.clear();glance_.reset();
    if(gesturing_){pose(clip_.id,clip_.mode,clip_.speed,.1f);gesturing_=false;}
    phase_=Phase::listening;phase_ticks_=0;attentive_=true;
}
bool Conversation::free_moment()const{
    const auto& g=game_;
    return phase_==Phase::idle&&!attentive_&&!talking_&&!ordering()&&!waiting_&&notice_.empty()&&tail_.empty()&&!leaving_&&departing_.empty()&&effect_name_.empty()&&
        possible()&&!guided()&&!settling()&&!panel()&&resting()&&!g.voice_.speaking()&&!g.pause_.active()&&!g.frontend_menu()&&!g.storage_menu()&&!g.tutorial_message()&&
        g.speech_.result()==-1&&g.process_->command_quiet()&&(g.objects_.automatic_commands()||g.speech_.poll_run()>=steady_polling);
}
void Conversation::follow_silence(){
    ++ticks_;if(since_own_!=~0u)++since_own_;
    // An order lasts until she stands still and quiet again, whatever it was.
    if(busy_&&game_.listening()&&!game_.voice_.speaking()&&!walking()&&!ordering()&&steady_ticks_>=second/2)busy_=false;
    if(phase_!=Phase::idle||attentive_||talking_||busy_||ordering()||!here()||guided())silence_=0;else if(silence_<3600*second)++silence_;
    still_=free_moment()?std::min(still_+1,3600*second):0;
}
bool Conversation::begin(Reply reply){
    if(!free_moment())return false;
    reply.orders.clear();reply.later=reply.notice=false;reply.ask.clear();reply.beyond.clear();since_own_=0;
    waiting_=std::move(reply);phase_=Phase::thinking;phase_ticks_=sentence_ticks_=0;look();hold();speak();return true;
}
void Conversation::unheard(){attentive_=false;if(phase_==Phase::listening)end("niente da dire",false);}
void Conversation::think(){
    follow_dialogue();
    cancel_orders("frase nuova");forget_beyond("frase nuova");
    if(phase_==Phase::speaking){game_.voice_.mime_stop();game_.voice_.reply_stop();own_playback_=sigh_=0;after_sigh_.clear();parts_.clear();}
    notice_.clear();tail_.clear();waiting_.reset();attentive_=false;phase_=Phase::thinking;phase_ticks_=sentence_ticks_=waited_=0;
    look();hold();
    if(guided())wants_hold_=!held_; // Never "not understood": in some dialogues it is an answer like the others.
    else if(panel())wants_hold_=true; // When it closes, if she is still answering.
    else if(!walking()){
        // As for any unknown sentence, the game itself closes a yawn, a
        // complaint or a nap, and knows that somebody has spoken: otherwise,
        // after eight seconds in the room, Rio would walk off in mid-answer.
        // The wait is suspended again as soon as she is quiet.
        const int mode=game_.objects_.route_mode();
        // In a close-up nothing is sent any more (nine_seconds()).
        const bool close=nine_seconds()&&!game_.objects_.automatic_commands()&&idle_ticks_>9*second;
        if(close&&held_){
            if(gesturing_&&game_.objects_.playing_clip().id!=clip_.id)pose(clip_.id,clip_.mode,clip_.speed,.05f);
            held_=gesturing_=false;if(game_.process_->command_held())game_.process_->hold_command(false);
        }
        if((close||(game_.objects_.automatic_commands()&&(mode==0||mode==3)))&&game_.speech_.result()==-1){game_.recognition_failure(-2);idle_ticks_=0;}
        wants_hold_=!held_;
    }
}
void Conversation::answer(Reply reply){
    if(phase_!=Phase::thinking)return;
    waiting_=std::move(reply);
}
void Conversation::speak(){
    auto reply=std::move(*waiting_);waiting_.reset();
    if(guided()){reply.gesture=reply.sigh=0;reply.look.reset();}
    orders_={};for(auto& step:reply.orders)orders_.steps.push_back(std::move(step));orders_.score=reply.score;
    if(!orders_.steps.empty()&&!reply.notice){orders_.ask=std::move(reply.ask);orders_.beyond=std::move(reply.beyond);}
    if(reply.later&&!orders_.steps.empty()&&!reply.notice){
        orders_.after=reply;orders_.after->orders.clear();orders_.after->later=false;reply.text.clear();reply.line=0;reply.gesture=0;
    }
    phase_=Phase::speaking;phase_ticks_=0;parts_.clear();duration_=0;glance_=reply.look;
    if(!reply.notice){spoken_id_=reply.id;read_.clear();shown_.clear();}
    if(gesturing_){pose(clip_.id,clip_.mode,clip_.speed,.05f);gesturing_=false;}
    std::vector<script::VoiceBank::MimeKey> keys;const auto pieces=split_parts(reply.text);
    if(reply.notice){
        look_away();unsigned total=0;
        for(const auto& piece:pieces){const auto ticks=unsigned(std::max<std::size_t>(6*second,characters(piece)*5));notice_.push_back({piece,ticks});total+=ticks;}
        if(!notice_.empty()&&total<13*second){notice_.back().ticks+=13*second-total;total=13*second;}
        notice_ticks_=0;notice_duration_=total;duration_=total;return;
    }
    pieces_=pieces;
    if(reply.line)if(const auto playback=game_.voice_.reply(reply.line)){own_playback_=playback;seen_playback_=playback;return;}
    for(const auto& piece:pieces){
        auto moving=mouth(piece,reply.base,keys);
        const auto reading=unsigned(std::max<std::size_t>(piece.ends_with('?')?150:110,54+characters(piece)*36/10));
        if(moving<reading){keys.push_back({reply.base,reply.base,reading-moving,0});moving=reading;}
        parts_.push_back({piece,moving});duration_+=moving;
    }
    if(!keys.empty()){
        keys.push_back({0,0,16,0});sigh_=0;
        // A sigh of Rio's own voice, if this room has it. The words are already
        // there and stay as much longer; only the mouth waits for its end.
        if(reply.sigh&&orders_.steps.empty()&&!game_.voice_.speaking()){
            sigh_=game_.voice_.reply(reply.sigh);if(!sigh_)sigh_=game_.voice_.reply(any_sigh);
            if(const auto cue=game_.voice_.playing_cue();sigh_&&cue&&cue->duration_ms<=longest_sigh){
                seen_playback_=sigh_;const auto more=cue->duration_ms*second/1000;parts_.front().ticks+=more;duration_+=more;
            }else if(sigh_){game_.voice_.reply_stop();seen_playback_=sigh_;sigh_=0;}
        }
        if(sigh_)after_sigh_=std::move(keys);else game_.voice_.mime(keys,10);
    }
    // Gestures belong to the neutral standing pose; elsewhere the face is enough.
    if(held_&&reply.gesture&&clip_.id==0&&!pieces.empty()){pose(reply.gesture,0,.5f,.05f);gesturing_=true;}
}
void Conversation::cancel_orders(const char* why){
    if(!orders_.last.forms.empty())event("ordine",orders_.name);
    tail_.clear();if(pending_orders())event("ordini annullati",why);
    orders_={};
}
void Conversation::order(){cancel_orders("ordine a voce");forget_beyond("ordine a voce");waiting_.reset();attentive_=false;end("ordine a voce",false);}
void Conversation::end(const char* why,bool restart_idle){
    if(phase_==Phase::idle)return;
    look_away();glance_.reset();game_.voice_.mime_stop();game_.voice_.reply_stop();own_playback_=sigh_=0;after_sigh_.clear();parts_.clear();waiting_.reset();
    release(restart_idle);phase_=Phase::idle;attentive_=false;event("fine",why);
}
void Conversation::abandon(const char* why,bool keep_notice){
    // Only the door she was sent through leaves the second half standing.
    if(!leaving_||std::string_view(why)!="cambio di scena")forget_beyond(why);
    cancel_orders(why);end(why,false);if(!keep_notice){notice_.clear();leaving_=false;departing_.clear();effect_name_.clear();steady_ticks_=0;}
}
void Conversation::forget_beyond(const char* why){if(beyond_){event("oltre lasciato",beyond_->text+" | "+why);beyond_.reset();}}
void Conversation::follow_beyond(){
    if(!beyond_)return;
    auto& b=*beyond_;const auto& g=game_;const int now=g.active_scene_;
    if(g.combat_panel_.active()||g.context_.name().starts_with("os_btl")){forget_beyond("scontro");return;}
    if(g.movies_.fullscreen_visible()){forget_beyond("filmato");return;}
    if(++b.ticks>45*second){forget_beyond("tempo scaduto");return;}
    const auto cue=g.voice_.playing_cue();
    if(!b.to){
        if(now==b.from){if(!leaving_&&orders_.last.forms.empty()&&!pending_orders())forget_beyond("non esce");return;}
        b.to=now;b.playback=cue?cue->playback:0; // A line begun on the way out may still be playing.
    }
    if(now!=b.to){forget_beyond("altra scena");return;}
    // "Where to now?" greets her in any corridor. A longer line, or a second one,
    // is the story going on: what he had asked before knowing it no longer counts.
    if(cue&&cue->playback!=b.playback){b.playback=cue->playback;if(++b.lines>1||cue->duration_ms>2500){forget_beyond("scena nuova");return;}}
    if(Room::now().scene!=now){if(g.scene_number()==now&&g.listening()&&++b.quiet>second)forget_beyond("stanza spenta");return;}
    if(phase_!=Phase::idle||attentive_||!possible()||panel()||settling()||cue||walking())return;
    event("oltre",b.text);beyond_.reset();
}
void Conversation::after_orders(){
    // Everything asked has been done: now Rio says what she promised.
    if(orders_.gap)--orders_.gap;
    if(++orders_.waited>30*second||game_.combat_panel_.active()){orders_={};return;}
    if(orders_.gap||talking_||phase_!=Phase::idle||!possible()||settling()||game_.voice_.speaking()||walking())return;
    if(!orders_.after){event("poi",orders_.ask);orders_={};return;}
    waiting_=std::move(orders_.after);orders_={};phase_=Phase::thinking;phase_ticks_=sentence_ticks_=0;look();hold();speak();
}
void Conversation::run_orders(){
    if(!orders_.last.forms.empty()){
        // During a change of view the game listens but nobody reads the word:
        // an order nobody has read goes back in the queue.
        if(game_.speech_.reads()==orders_.reads&&orders_.tries<40){orders_.steps.push_front(std::move(orders_.last));orders_.gap=30;++orders_.tries;orders_.first=orders_.last_first;orders_.back=orders_.last_back;event("ordine da ripetere",orders_.name);}
        else event("ordine",orders_.name);
        orders_.last={};
    }
    if(orders_.steps.empty()){if(orders_.after||!orders_.ask.empty())after_orders();return;}
    if(game_.combat_panel_.active()||game_.context_.name().starts_with("os_btl")){cancel_orders("scontro");return;}
    ++orders_.waited;if(orders_.gap)--orders_.gap;
    // An order whose line has not begun yet (Rio is finishing a gesture) would
    // be replaced by the next one: wait for a sign of it, a second and a half at most.
    const bool begun=effect_name_.empty()||orders_.waited>second*3/2;
    const bool ready=game_.listening()&&!settling()&&!game_.movies_.fullscreen_visible()&&game_.speech_.result()==-1&&
        ((orders_.first&&(!orders_.tries||!orders_.gap))||(!orders_.gap&&begun&&!game_.voice_.speaking()&&(orders_.back?open_room(game_.context_.name())&&(!walking()||orders_.waited>second):!walking())));
    bool refused=false;
    if(ready)for(const auto& words:orders_.steps.front().forms)if(valid(words)){
        // Last door before the game: whatever the brain has understood, an order
        // that moves the story on needs the player's own words or his yes. The
        // same words can mean something else in the view where she is now.
        const auto* question=guided();
        if((question&&question->kind=='D')||(!orders_.steps.front().allowed&&!harmless_now(words))){refused=true;continue;}
        const auto name=joined(words);const Words chosen=words;const auto score=std::uint16_t(orders_.score);
        orders_.last_first=orders_.first;auto step=std::move(orders_.steps.front());orders_.steps.pop_front();orders_.first=false;orders_.waited=0;orders_.gap=20;
        if(phase_==Phase::speaking&&!parts_.empty()){ // The text goes on while she moves.
            tail_=parts_;tail_ticks_=phase_ticks_;
        }
        end("parte un ordine",false);
        // One spoken sentence counts once, however many orders it contains.
        if(!orders_.counted){orders_.counted=true;game_.speech_attempt();game_.recognition_score(score);}
        orders_.reads=game_.speech_.reads();
        orders_.last_back=orders_.back;orders_.back=name=="Go back"||name=="Go to"||name=="Walk"||name=="Run"||name=="Dash"; // From there Rio strolls: nothing to wait for.
        given(chosen);
        if(game_.respond(chosen)){
            orders_.name=name;orders_.last=std::move(step);
            if(!orders_.beyond.empty()&&orders_.steps.empty()){
                if(leaving_){beyond_.emplace();beyond_->text=orders_.beyond;beyond_->from=game_.active_scene_;}
                else event("oltre lasciato",orders_.beyond+" | non porta fuori");
            }
        }else event("ordine rifiutato",name);
        return;
    }
    if(refused){tail_.clear();event("ordine non permesso",joined(orders_.steps.front().forms.front()));orders_={};return;}
    if(orders_.waited>(orders_.first&&!orders_.counted?12:30)*second){tail_.clear();event("ordine scaduto",joined(orders_.steps.front().forms.front()));orders_={};}
}
const std::string* Conversation::part(const std::vector<Part>& parts,unsigned tick){
    for(const auto& p:parts){if(tick<p.ticks)return &p.text;tick-=p.ticks;}
    return nullptr;
}
const std::string* Conversation::subtitle()const{
    if(!notice_.empty())return part(notice_,notice_ticks_);
    if(phase_==Phase::speaking)return part(parts_,phase_ticks_);
    return tail_.empty()?nullptr:part(tail_,tail_ticks_);
}
void Conversation::step(){
    follow_order();follow_dialogue();
    if(held_&&!dialogue_.empty()&&++waited_>=10*second)release(false);
    follow_beyond();
    const auto cue=game_.voice_.playing_cue();
    const bool started=cue&&cue->playback!=seen_playback_;
    if(started){seen_playback_=cue->playback;lines_.push_back(cue->id);if(lines_.size()>12)lines_.erase(lines_.begin());}
    if(sigh_&&(!cue||cue->playback!=sigh_)){sigh_=0;if(!cue&&phase_==Phase::speaking&&!after_sigh_.empty())game_.voice_.mime(after_sigh_,10);after_sigh_.clear();}
    if(!notice_.empty()&&!cue&&++notice_ticks_>=notice_duration_)notice_.clear();
    if(!tail_.empty()&&((!cue&&!part(tail_,++tail_ticks_))||game_.combat_panel_.active()||!place(game_.context_.name())))tail_.clear();
    if(phase_!=Phase::idle){
        ++phase_ticks_;++sentence_ticks_;
        // A recorded line, once begun, is never talked over.
        if(started&&phase_==Phase::speaking){
            // What was not read yet comes back when the line is over.
            unsigned begun=0;std::vector<Part> rest;std::size_t from=parts_.size();
            for(std::size_t i=0;i<parts_.size();begun+=parts_[i++].ticks)if(phase_ticks_<begun+parts_[i].ticks){from=phase_ticks_*2<begun*2+parts_[i].ticks*5/4?i:i+1;break;}
            rest.assign(parts_.begin()+std::ptrdiff_t(std::min(from,parts_.size())),parts_.end());
            end("parla il gioco",false);tail_=std::move(rest);tail_ticks_=0;
        }
        else if(game_.combat_panel_.active()||!place(game_.context_.name())){abandon("altro momento del gioco");}
        else if(sentence_ticks_>=longest_sentence)end("tempo massimo");
        else if(game_.movies_.fullscreen_visible()||game_.inventory_panel_.active()||game_.control_panel_.active())end("pannello",false);
        else if(held_&&panel()){release(false);wants_hold_=true;}
    }
    if(phase_!=Phase::idle){
        if(held_&&!game_.process_->command_held()){held_=gesturing_=false;wants_hold_=phase_==Phase::thinking;}
        if(held_&&!game_.listening())release(false);
        if(wants_hold_)hold();
        if(notice_.empty())look();
    }
    if(phase_==Phase::thinking){
        // Never over a recorded line, nor while the player is talking again.
        if(waiting_&&!attentive_&&(!game_.voice_.speaking()||phase_ticks_>10*second))speak();
        else if(held_&&dialogue_.empty()&&!gesturing_&&phase_ticks_>=second/2&&clip_.id==0){pose(think_gesture,0,.5f,.05f);gesturing_=true;}
    }else if(phase_==Phase::speaking){
        auto& o=game_.objects_;
        if(gesturing_&&!o.actor_transitioning()&&o.clip_finished()){pose(clip_.id,clip_.mode,clip_.speed,.03f);gesturing_=false;}
        const bool finished=own_playback_?!cue||cue->playback!=own_playback_:phase_ticks_>=duration_;
        if(finished){
            if(attentive_&&!pending_orders()){game_.voice_.mime_stop();own_playback_=0;parts_.clear();phase_=Phase::listening;phase_ticks_=0;}
            else end("risposta finita",!pending_orders());
        }
    }
    run_orders();
    if(notice_.empty()&&!own_playback_)if(const auto* now=subtitle();now&&*now!=shown_){shown_=*now;read_+=(read_.empty()?"":" ")+*now;}
    follow_silence();
}
}
