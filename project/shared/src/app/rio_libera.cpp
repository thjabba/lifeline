#include "app/rio_libera.hpp"
#include "app/config.hpp"
#include "app/json.hpp"
#include "app/rio_language.hpp"
#include "app/spoken.hpp"
#include "platform/host.hpp"
#include "platform/rio_service.hpp"
#include "rendering/renderer.hpp"
#include <SDL3/SDL.h>
#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <iterator>
#include <sstream>

namespace lifeline {
namespace {
using Clock=std::chrono::steady_clock;
constexpr unsigned heal_capsule=3;
// How often Rio is asked whether she has something to say, in updates of the
// game. The brain is stricter: these hold even if it always had an answer.
constexpr unsigned second=60,first_silence=6*second,ask_every=5*second,own_distance=100*second,own_most=5,after_voice=5*second;
constexpr unsigned no_jokes=46; // While it is on the game itself refuses every joke.
std::string plain(const std::string& text){return rio_language()=="en"?english::plain_text(text):plain_text(text);}
std::string one_line(std::string text){for(auto& c:text)if(c=='\n'||c=='\r'||c=='\t')c=' ';return text;}
std::string lower(std::string text){for(auto& c:text)if(c>='A'&&c<='Z')c=char(c+32);return text;}
std::string joined(const std::vector<std::string>& words){std::string r;for(const auto& w:words)r+=(r.empty()?"":" + ")+w;return r;}
std::string number(double value){std::ostringstream s;s<<std::fixed<<std::setprecision(1)<<(std::isfinite(value)?value:0.);return s.str();}
std::string exact(double value){std::ostringstream s;s<<std::fixed<<std::setprecision(3)<<(std::isfinite(value)?value:0.);return s.str();}
std::string point(const math::Vector4& p){return "["+exact(p.x)+","+exact(p.y)+","+exact(p.z)+"]";}
std::string bare_name(const std::string& label){
    // "@pv20@ph40Cup": place and colour of the writing, then the name.
    std::string r;const auto digits=[&](std::size_t at,std::size_t n){return at+n<=label.size()&&std::all_of(label.begin()+std::ptrdiff_t(at),label.begin()+std::ptrdiff_t(at+n),[](char c){return c>='0'&&c<='9';});};
    for(std::size_t i=0;i<label.size();){
        if(label.compare(i,2,"@p")==0&&digits(i+3,2))i+=5;else if(label.compare(i,2,"@c")==0&&digits(i+2,8))i+=10;
        else{const char c=label[i++];if(!r.empty()||(c!=' '&&c!='\n'))r+=c=='\n'?' ':c;}
    }
    while(!r.empty()&&r.back()==' ')r.pop_back();return r;
}
std::string hex(std::uint64_t value){std::ostringstream s;s<<std::hex<<value;return s.str();}
bool sounds_like_yes(const std::string& heard){
    if(rio_language()=="en")return english::sounds_like_yes(heard);
    static const std::set<std::string> words{"si","sii","c","s","ci","chi","se","ok","okay","okey","certo","certamente","va","bene","vai","fallo","fai","pure","procedi","volentieri","assolutamente","esatto","perfetto","d","accordo","rio","eh","e","dai","magari"};
    std::istringstream in(plain(heard));unsigned count=0;for(std::string word;in>>word;++count)if(!words.contains(word))return false;
    return count>0&&count<=4&&heard.find('?')==std::string::npos;
}
std::filesystem::path questions_file(const std::string& language){
    if(language=="en")return (rio_folder("cervello_en","domande_in_lista.txt")/"domande_in_lista.txt").lexically_normal();
    std::vector<std::filesystem::path> folders;
    const auto path=[](const char* text){const std::string t(text?text:"");return std::filesystem::path(std::u8string(t.begin(),t.end()));};
    if(const char* chosen=SDL_getenv("LIFELINE_RIO_SERVIZIO");chosen&&*chosen)folders.push_back(path(chosen).parent_path());
    const auto here=path(SDL_GetBasePath());folders.push_back(here/"rio/cervello");folders.push_back(here/"../cervello");folders.push_back(here/"../../cervello");
    std::error_code error;for(const auto& folder:folders)if(std::filesystem::is_regular_file(folder/"domande_in_lista.txt",error))return (folder/"domande_in_lista.txt").lexically_normal();
    return {};
}
}
RioLibera::RioLibera():user_(user_config_path().parent_path()),next_id_(std::uint64_t(std::time(nullptr))*1000){
    const char* list=SDL_getenv("LIFELINE_RIO_SENZA");std::istringstream names(list?list:"");
    for(std::string name;names>>name;)if(name=="iniziativa")starts_=false;else if(name=="ferma")stops_=false;else if(name=="sospiri")sighs_=false;else if(name=="radio")radio_=false;else if(name=="attesa")Conversation::nine_seconds()=true;
}
RioLibera::~RioLibera(){if(pending_)RioService::instance().cancel();}
void RioLibera::log(const std::string& kind,const std::string& text)const{
    // Text only, never audio. The file stays in this copy's user folder.
    std::tm t{};platform::local_time(std::time(nullptr),t);
    std::ofstream out(user_/"conversazione.log",std::ios::app|std::ios::binary);
    out<<std::put_time(&t,"%Y-%m-%d %H:%M:%S")<<'\t'<<kind<<'\t'<<one_line(text)<<"\r\n";
    std::cout<<"Rio log\t"<<SDL_GetTicks()<<"ms\t"<<kind<<'\t'<<one_line(text)<<'\n';
}
void RioLibera::mark(const GameSession& session){
    log("SEGNATO","F8 | "+session.context().name()+" | diario "+(game_.empty()?"-":game_));
}
void RioLibera::remark(const std::string& text){log("NOTA",text.empty()?"(senza testo)":text);show(shown_text("Segnato","Marked"),1500);}
void RioLibera::show(std::string text,int milliseconds){note_=std::move(text);note_until_=Clock::now()+std::chrono::milliseconds(milliseconds);}
Conversation::Orders RioLibera::orders_in(const std::filesystem::path& name,const std::string& key){
    std::ifstream in(name,std::ios::binary);if(!in)throw std::runtime_error("manca");
    const auto file=json::Parser::parse(std::string{std::istreambuf_iterator<char>(in),{}});Conversation::Orders result;
    for(const auto& [context,rows]:file[key].object)for(const auto& row:rows.array){std::vector<std::string> words;for(const auto& word:row.array)words.push_back(word.text());result[context].insert(joined(words));}
    return result;
}
void RioLibera::load_questions(){
    if(questions_loaded_)return;questions_loaded_=true;questions_.clear();
    std::ifstream in(questions_file(language_),std::ios::binary);
    for(std::string row;std::getline(in,row);){if(row.starts_with("\xef\xbb\xbf"))row.erase(0,3);if(row.starts_with("#"))continue;if(auto text=plain(row);!text.empty())questions_.insert(std::move(text));}
    std::cout<<"Rio: "<<questions_.size()<<" listed questions go to the brain\n";
    // Rooms, exits and harmless orders: the same files for the game and for the brain.
    rooms_.load(questions_file(language_).parent_path(),[this](const std::string& what){log("servizio",what);});
}
const std::vector<std::vector<std::string>>& RioLibera::list(const std::string& context){
    const auto [entry,made]=lists_.try_emplace(context);auto& result=entry->second;if(!made)return result;
    std::ifstream in(files_.list(context),std::ios::binary);std::set<std::string> seen;
    for(std::string row;std::getline(in,row);){
        if(!row.starts_with("F\t"))continue;
        // Seventh column; tens of thousands of spoken forms share a few hundred orders.
        std::size_t at=0;for(int i=0;i<6&&at!=std::string::npos;++i){at=row.find('\t',at);if(at!=std::string::npos)++at;}
        if(at==std::string::npos)continue;
        const auto field=row.substr(at,row.find('\t',at)-at);if(field.empty()||!seen.insert(field).second)continue;
        std::vector<std::string> words;std::istringstream pieces(field);for(std::string word;std::getline(pieces,word,'|');)words.push_back(word);
        result.push_back(std::move(words));
    }
    return result;
}
bool RioLibera::clear(const std::string& context,const SpeechResult& result)const{
    // "Leggi il giornale tutte le mattine?" contains an order and is not one.
    const auto& greetings=Room::now().talk;const auto place=greetings.find(context.substr(0,context.rfind('.')));
    const bool talk=place!=greetings.end()&&place->second.contains(lower(joined(result.components)));
    const bool halt=result.components.size()==1&&plain(result.components.front())=="stop";
    const bool strict=!Conversation::harmless(context,result.components);
    return halt||talk||(language_=="en"?english::spoken_as_listed(result.raw_transcript,result.normalized_transcript,strict):spoken_as_listed(result.raw_transcript,result.normalized_transcript,strict));
}
bool RioLibera::doubtful(const GameSession& session,const SpeechResult& result)const{
    return enabled_&&result.accepted&&result.error.empty()&&here(session)&&
        !session.conversation().guided()&&!(result.free_speech&&within(session))&&!clear(session.context().name(),result);
}
bool RioLibera::active(const GameSession& session)const{
    return enabled_&&RioService::instance().state()==RioService::State::ready&&session.conversation().possible();
}
void RioLibera::identify(const GameSession& session){
    // A memory belongs to one game, as the diary does: a new one starts empty, a
    // loaded one from the copy made with that save. Saves older than the copies
    // go on from the conversation that was open then: its name is in this table.
    const auto table=user_/"rio_partite.tsv";auto& service=RioService::instance();
    if(diary_->game()!=game_){
        awaits_=false;game_=diary_->game();
        if(!game_.empty()){
            std::string before;
            if(!diary_->from().empty()){
                const auto mark=hex(session.loaded_mark());std::ifstream in(table);
                for(std::string row;std::getline(in,row);){while(!row.empty()&&row.back()=='\r')row.pop_back();const auto tab=row.find('\t');if(tab!=std::string::npos&&row.substr(0,tab)==mark)before=row.substr(tab+1);}
            }
            log("partita",game_+(diary_->from().empty()?"":" dal salvataggio "+diary_->from())+(before.empty()?"":" (prima "+before+")"));
            service.session(game_,diary_->from(),before);
        }
    }
    if(session.saved_mark()!=seen_saved_){
        seen_saved_=session.saved_mark();
        if(!game_.empty())std::ofstream(table,std::ios::app)<<hex(seen_saved_)<<'\t'<<game_<<'\n';
    }
    if(diary_->copies()!=seen_copies_){seen_copies_=diary_->copies();if(!game_.empty())service.saved(game_,diary_->saved());}
}
void RioLibera::tell(GameSession& session){
    lists_.clear();const auto& room=Room::now();log("stanza",room.scene?std::to_string(room.scene)+" scheda "+rooms_.sheet():"spenta");
    if(room.scene&&rooms_.several())RioService::instance().scene("{\"scena\":"+std::to_string(room.scene)+",\"fatti\":"+facts(session)+"}");
}
void RioLibera::update(GameSession& session,Diary& diary,bool enabled,const ItalianSpeechFiles* files,bool recording,bool busy){
    diary_=&diary;
    if(files&&(files->commands!=files_.commands||files->room!=files_.room||files->scene!=files_.scene)){files_=*files;lists_.clear();}
    auto& service=RioService::instance();auto& talk=session.conversation();
    if(!enabled){if(enabled_)disable(session);identify(session);talk.take_lines();talk.take_events();return;}
    // Another language is another brain with other rooms: the old one stops first.
    if(const auto now=rio_language();enabled_&&now!=language_){log("lingua",now);disable(session);}
    if(!enabled_){enabled_=true;waited_=failure_shown_=false;if(const auto now=rio_language();!now.empty())language_=now;load_questions();service.start(user_,language_);}
    if(rooms_.follow(session))tell(session);
    identify(session);
    if(stops_){talk.recording(recording);if(recording&&!recording_)hush(session);}
    recording_=recording;
    for(const auto line:talk.take_lines())lines_.push_back(line);
    if(lines_.size()>12)lines_.erase(lines_.begin(),lines_.end()-12);
    for(const auto& event:talk.take_events()){
        log(event.kind,event.text);
        if(event.kind=="ordine scaduto"||event.kind=="ordine senza effetto")show(shown_text("Rio qui non riesce a farlo: riprova","Rio can't do that here: try again"),3500);
        if(event.kind=="poi"&&active(session)&&!pending_){ // "Go to the table and tell me what you see": she is there now.
            SpeechResult rest;rest.free_speech=true;rest.raw_transcript=event.text;rest.letters=1;rest.rejection=SpeechRejection::no_word;
            send(session,rest,true);continue;
        }
        if(event.kind=="oltre"&&active(session)&&!pending_){ // "Go out and go to room two": she is out now, and what he said is judged again here.
            SpeechResult rest;rest.free_speech=true;rest.raw_transcript=event.text;rest.letters=1;rest.rejection=SpeechRejection::no_word;
            send(session,rest,false,false,true);continue;
        }
        if(event.kind=="ordine"){std::vector<std::string> words;std::string rest=event.text;for(std::size_t at;(at=rest.find(" + "))!=std::string::npos;rest.erase(0,at+3))words.push_back(rest.substr(0,at));words.push_back(rest);done_.push_back(std::move(words));}
    }
    if(pending_){
        if(auto reply=service.take()){
            const auto pending=*pending_;
            if(reply->id==pending.id){
                try{
                    if(!reply->error.empty())throw std::runtime_error(reply->error);
                    const auto answer=json::Parser::parse(reply->body);
                    if(reply->status!=200||answer.object.contains("errore"))throw std::runtime_error(answer["errore"].text()+" "+answer["motivo"].text());
                    pending_.reset();
                    Conversation::Reply act;act.text=answer["dice"].text();act.line=answer["battuta"].natural();
                    const auto base=answer["base"].natural(),gesture=answer["gesto"].natural();
                    act.base=base<=40&&base%8==0?base:0;
                    for(const unsigned allowed:{31u,32u,33u,84u,100u,103u})if(gesture==allowed)act.gesture=gesture;
                    const auto& leave=answer["permessi"].array;std::size_t step_number=0;
                    act.notice=answer["programma"].truth();act.later=answer["dopo"].truth();act.ask=answer["poi"].text();act.beyond=answer["oltre"].text();
                    if(!act.beyond.empty()&&(pending.follow||!his(act.beyond))){log("oltre lasciato",act.beyond+" | non l'ha detto lui");act.beyond.clear();}
                    act.score=pending.score;std::string orders;
                    if(const auto& at=answer["guarda"].array;at.size()==3&&std::all_of(at.begin(),at.end(),[](const auto& v){return v.type==json::Value::Type::number&&std::abs(v.number)<1e5;}))
                        act.look=math::Vector4{float(at[0].number),float(at[1].number),float(at[2].number),1};
                    // The second half of a sentence is only talk. A yes counts only
                    // if Rio had just asked; the rest is up to Conversation.
                    // Neither does a riddle, nor what was said before the question.
                    const bool wordless=pending.only_talk&&act.text.empty()&&!act.line;if(pending.only_talk){act.later=false;act.ask.clear();act.beyond.clear();}
                    if(!pending.follow&&!pending.only_talk)for(const auto& step:answer["ordini"].array){
                        const auto via=step_number<leave.size()?leave[step_number].text():std::string{};++step_number;
                        Conversation::Step order;order.allowed=via=="conosciuto"||(via=="confermato"&&pending.asked);auto& forms=order.forms;for(const auto& form:step.array){Conversation::Words words;for(const auto& word:form.array)if(!word.text().empty())words.push_back(word.text());if(!words.empty())forms.push_back(std::move(words));}
                        if(!forms.empty()){orders+=(orders.empty()?"":" ; ")+joined(forms.front())+(order.allowed?" ["+via+"]":"");act.orders.push_back(std::move(order));}
                    }
                    if(wordless&&radio_)act=crackle();
                    awaits_=answer["attende"].truth()&&!pending.only_talk;awaits_in_=session.context().name();act.id=reply->id;act.sigh=sigh(act);
                    log("rio",std::to_string(reply->ms)+" ms | "+(act.line?"[battuta "+std::to_string(act.line)+"] ":act.notice?"[programma] ":act.later?"[dopo] ":"")+act.text+(orders.empty()?"":" | ordini: "+orders)+(act.ask.empty()?"":" | poi: "+act.ask)+(act.beyond.empty()?"":" | oltre: "+act.beyond)+(awaits_?" | attende":"")+" | base "+std::to_string(act.base)+" gesto "+std::to_string(act.gesture));
                    if(act.text.empty()&&!act.line&&act.orders.empty())talk.end("risposta vuota");
                    else talk.answer(std::move(act));
                }catch(const std::exception& e){give_back();failed(session,e.what());}
            }
        }else if(!talk.thinking()){service.cancel();give_back();log("lasciata","la risposta non serve pi\xc3\xb9");}
        else if(Clock::now()-pending_->sent>std::chrono::seconds(11)){service.cancel();give_back();failed(session,"tempo scaduto");}
    }
    speak_first(session,recording||busy);
    // Only while Rio cannot listen yet, or never will, does the player need to know.
    const auto state=service.state();const bool nearby=(Room::now().scene&&Room::now().scene==session.active_scene())||session.title_menu_visible();
    if(state!=RioService::State::starting){starting_since_=Clock::now();slow_shown_=false;}
    if(state==RioService::State::starting&&nearby&&!session.fullscreen_movie_visible()){
        // If the video card stays busy the note must not stay for ever.
        waited_=true;if(Clock::now()-starting_since_<std::chrono::seconds(120))show(shown_text("Rio si sta preparando: per ora valgono i comandi di sempre","Rio is getting ready: for now, use the usual commands"),600);
        else if(!slow_shown_){slow_shown_=true;show(shown_text("Rio non \xc3\xa8 ancora pronta: forse la scheda video \xc3\xa8 occupata da altri programmi","Rio isn't ready yet: other programs may be using the graphics card"),12000);log("servizio","lento: "+service.reason());}
    }
    else if(state==RioService::State::ready&&waited_){waited_=false;show(rooms_.only_first()?shown_text("Rio \xc3\xa8 pronta: nella prima stanza puoi parlarle come vuoi","Rio is ready: in the first room you can talk to her any way you like"):shown_text("Rio \xc3\xa8 pronta: puoi parlarle come vuoi","Rio is ready: talk to her any way you like"),6000);log("servizio","pronto");}
    else if(state==RioService::State::failed&&nearby&&!failure_shown_){failure_shown_=true;waited_=false;show(shown_text("Rio libera non parte: il gioco funziona come sempre","Free Rio won't start: the game works as usual"),9000);log("servizio","guasto: "+service.reason());}
    if(!note_.empty()&&Clock::now()>=note_until_)note_.clear();
}
void RioLibera::disable(GameSession& session){
    if(!enabled_)return;
    session.conversation().abandon("spenta");RioService::instance().stop();
    rooms_.leave();questions_loaded_=false;
    enabled_=awaits_=waited_=failure_shown_=false;pending_.reset();sight_.reset();lines_.clear();done_.clear();said_.clear();note_.clear();
    asking_=greet_until_=0;own_=empty_presses_=mute_=0;cut_.reset();recording_=false;session.conversation().recording(false);
}
bool RioLibera::his(const std::string& text)const{
    const auto part=" "+plain(text)+" ";return part.size()>2&&std::any_of(said_.begin(),said_.end(),[&](const auto& one){return (" "+one+" ").find(part)!=std::string::npos;});
}
void RioLibera::give_back(){
    if(!pending_)return;auto& p=*pending_;
    // Her question waits for the very next sentence. Cut short, that sentence
    // was still the next one; only a yes said twice keeps the question open.
    awaits_=awaits_||(p.asked&&(p.follow||sounds_like_yes(p.heard)));
    if(!cut_)cut_=p.cut;
    lines_.insert(lines_.begin(),p.lines.begin(),p.lines.end());done_.insert(done_.begin(),p.done.begin(),p.done.end());pending_.reset();
    if(lines_.size()>12)lines_.erase(lines_.begin(),lines_.end()-12);if(done_.size()>12)done_.erase(done_.begin(),done_.end()-12);
}
Conversation::Reply RioLibera::crackle(){
    static const char* const words[]{"Ti sento a tratti. Ripeti.","C'\xc3\xa8 un disturbo sulla linea. Dimmelo di nuovo.","Aspetta, qui gracchia tutto. Ripeti."};
    static const char* const in_english[]{"You're breaking up. Say that again.","There's static on the line. Tell me again.","Hold on, it's all crackling here. Say again."};
    static_assert(std::size(words)==std::size(in_english));
    Conversation::Reply act;act.text=(language_=="en"?in_english:words)[odd_++%std::size(words)];act.base=24;return act;
}
void RioLibera::failed(GameSession& session,const std::string& why){
    // Same outcome as a sentence the game does not know.
    log("errore",why);auto& talk=session.conversation();
    const bool thinking=talk.thinking();
    if(thinking&&radio_){talk.answer(crackle());return;}
    talk.end("nessuna risposta");
    if(thinking)show(shown_text("Rio non ha risposto: riprova","Rio didn't answer: try again"),3500);
}
RioLibera::Sight RioLibera::sight(const GameSession& session){
    const auto& objects=session.scene_objects();const auto& motion=objects.actor_motion();Sight s;
    s.rio=motion.position;s.turn=TransformMotion::angle(motion.rotation.y);s.camera=session.camera();
    // Half of the picture as it is drawn, in the units of the focal length: a wider window sees more.
    if(const auto [width,height]=scene_render_size();width&&height){const float scale=std::min(float(width)/640,float(height)/448);s.half_width=width/scale/2;s.half_height=height/scale/2;}
    if(const auto* room=objects.instance(0)){const auto shown=room->visibility();for(std::size_t i=0;i<shown.size();++i)if(shown[i])s.lit.push_back(i);}
    if(const auto& pointer=session.interaction();pointer.view()!=Interaction::View::closed&&pointer.active())s.pointed=bare_name(pointer.active()->label);
    return s;
}
void RioLibera::pressed(GameSession& session){
    if(enabled_){sight_=sight(session);begun_=Begun{session.context().name(),session.listening()};if(stops_){session.conversation().recording(true);recording_=true;hush(session);}}
    pressed_=active(session);if(pressed_)session.conversation().listen();
}
void RioLibera::hush(GameSession& session){
    auto& talk=session.conversation();talk.hush();if(auto cut=talk.take_cut())cut_=std::move(cut);
}
unsigned RioLibera::sigh(const Conversation::Reply& reply){
    // About one silent answer in four begins with a sound of her own voice,
    // when the face suits it, she asks no leave and no order starts with the words.
    if(!sighs_||awaits_||reply.text.empty()||reply.line||reply.notice||!reply.orders.empty())return 0;
    if(++mute_<4||(reply.base!=0&&reply.base!=16&&reply.base!=24))return 0;
    mute_=0;constexpr unsigned sounds[]{665,5687,5697};return sounds[odd_++%std::size(sounds)];
}
void RioLibera::drop_asking(){
    if(!asking_)return;
    // Her words had already arrived and nobody has read them.
    if(const auto reply=RioService::instance().take();reply&&reply->id==asking_&&reply->error.empty())try{
        if(!json::Parser::parse(reply->body)["dice"].text().empty())cut_=Conversation::Cut{asking_,{}};
    }catch(const std::exception&){}
    asking_=0;
}
void RioLibera::speak_first(GameSession& session,bool busy){
    auto& talk=session.conversation();auto& service=RioService::instance();
    if(!starts_||!app_config().rio_iniziativa){drop_asking();return;}
    const auto now=talk.ticks();
    if(greet_until_&&!pending_&&!busy&&talk.still()>second/2){ // The key pressed twice, and not a word.
        static const char* const words[]{"Ci sei?","Non ti sento.","Pronto? Mi senti?"};
        static const char* const in_english[]{"Are you there?","I can't hear you.","Hello? Can you hear me?"};static_assert(std::size(words)==std::size(in_english));
        Conversation::Reply act;act.text=(language_=="en"?in_english:words)[(empty_presses_/2+2)%std::size(words)];act.base=32;greet_until_=0;
        log("iniziativa",act.text+" | tasto premuto in silenzio");talk.begin(std::move(act));return;
    }
    if(now>greet_until_)greet_until_=0;
    if(asking_){
        const auto reply=service.take();
        if(!reply||reply->id!=asking_){if(Clock::now()-asked_>std::chrono::seconds(4)){asking_=0;next_ask_=now+30*second;}return;}
        const auto id=asking_;asking_=0;
        try{
            if(!reply->error.empty())throw std::runtime_error(reply->error);
            const auto answer=json::Parser::parse(reply->body);
            if(reply->status!=200||answer.object.contains("errore"))throw std::runtime_error(answer["errore"].text()+" "+answer["motivo"].text());
            complained_=false;
            Conversation::Reply act;act.text=answer["dice"].text();act.id=id;if(act.text.empty())return;
            // Words and nothing else: what moves the game, or asks leave to, is not for her to begin.
            if(!answer["ordini"].array.empty()||answer["attende"].truth()||!answer["poi"].text().empty()){cut_=Conversation::Cut{id,{}};log("iniziativa scartata",act.text);return;}
            act.line=answer["battuta"].natural();const auto base=answer["base"].natural(),gesture=answer["gesto"].natural();act.base=base<=40&&base%8==0?base:0;
            for(const unsigned allowed:{31u,32u,33u,84u,100u,103u})if(gesture==allowed)act.gesture=gesture;
            act.sigh=sigh(act);const auto text=act.text;
            if(busy||pending_||!talk.begin(std::move(act))){cut_=Conversation::Cut{id,{}};log("iniziativa persa",text);return;}
            ++own_;log("iniziativa",text+" | "+std::to_string(own_)+(own_==own_most?" | da qui tace":""));
        }catch(const std::exception& e){
            next_ask_=now+30*second;if(!complained_)log("iniziativa",std::string("nessuna: ")+e.what());complained_=true;
        }
        return;
    }
    if(busy||pending_||awaits_||own_>=own_most||now<next_ask_||talk.still()<after_voice||talk.silence()<first_silence||talk.since_own()<own_distance||!active(session)||session.story_flag(no_jokes))return;
    next_ask_=now+ask_every;asked_=Clock::now();asking_=++next_id_;
    const auto name=session.context().name();
    service.ask_first(asking_,"{\"id\":"+std::to_string(asking_)+",\"silenzio\":"+std::to_string(talk.silence()/second)+where(session,sight(session))+(diary_&&!diary_->file().empty()?",\"diario\":"+json::quote(diary_->file()):"")+"}");
}
void RioLibera::unheard(GameSession& session){
    // The key has come up and there was nothing to hear: the second time she asks.
    if(pressed_&&!recording_){pressed_=false;if(starts_&&enabled_&&++empty_presses_%2==0)greet_until_=session.conversation().ticks()+8*second;}
    sight_.reset();begun_.reset();session.conversation().unheard();
}
void RioLibera::ordered(GameSession& session,const std::vector<std::string>& words){
    drop_asking();own_=empty_presses_=0;greet_until_=0;pressed_=false;
    auto& talk=session.conversation();talk.order();if(pending_){RioService::instance().cancel();give_back();}
    if(here(session))talk.given(words);
    awaits_=false;sight_.reset();begun_.reset();done_.push_back(words);if(done_.size()>12)done_.erase(done_.begin());
    if(enabled_&&Room::now().scene&&Room::now().scene==session.active_scene())log("comando",joined(words));
}
std::string RioLibera::facts(const GameSession& session)const{
    std::string r="{";for(const auto id:Room::now().flags)r+=(r.size()>1?",\"":"\"")+std::to_string(id)+"\":"+(session.story_flag(id)?"1":"0");
    return r+"}";
}
std::string RioLibera::items(const GameSession& session)const{
    // What she has on her now, by number; not life and the recognizer's counters (kind 2).
    // Keys, papers and weapons (kind 1) are never counted: as in the game's own
    // panel their flag is enough. The others may be finished, the flag stays on.
    std::string r="{";
    for(const auto& [id,record]:session.items()){
        const int flag=record.fields[1],kind=record.fields[3];if(kind==2||flag<=0||flag>=32768||!session.story_flag(unsigned(flag)))continue;
        if(const int held=kind==1?std::max(1,record.quantity()):record.quantity();held>0)r+=(r.size()>1?",\"":"\"")+std::to_string(id)+"\":"+std::to_string(held);
    }
    return r+"}";
}
std::string RioLibera::where(const GameSession& session,const Sight& seen)const{
    const auto& talk=session.conversation();const auto name=session.context().name();const auto& motion=session.scene_objects().actor_motion();std::ostringstream s;
    s<<",\"contesto\":"<<json::quote(name.substr(0,name.rfind('.')))<<",\"scena\":"<<session.scene_number()
     <<",\"rio\":{\"cammina\":"<<(talk.walking()?"true":"false")<<",\"seduta\":"<<(talk.seated()?"true":"false")<<",\"x\":"<<number(seen.rio.x)<<",\"y\":"<<number(seen.rio.y)<<",\"z\":"<<number(seen.rio.z)<<",\"gira\":"<<exact(seen.turn)
     <<",\"adesso\":["<<number(motion.position.x)<<","<<number(motion.position.z)<<"]},\"vista\":{\"occhio\":"<<point(seen.camera.eye)<<",\"mira\":"<<point(seen.camera.target)
     <<",\"focale\":"<<number(seen.camera.focal_pixels)<<",\"mezza_larga\":"<<number(seen.half_width)<<",\"mezza_alta\":"<<number(seen.half_height)<<"},\"accesi\":[";
    for(std::size_t i=0;i<seen.lit.size();++i)s<<(i?",":"")<<seen.lit[i];
    s<<"]";if(!seen.pointed.empty())s<<",\"indicato\":"<<json::quote(seen.pointed);
    s<<",\"vita\":"<<session.player_health().value_or(1000)<<",\"capsule\":"<<session.item_quantity(heal_capsule)<<",\"inventario\":"<<items(session)<<",\"fatti\":"<<facts(session);
    return s.str();
}
std::string RioLibera::question(GameSession& session,const SpeechResult& result,bool follow,bool listed,bool beyond,bool early,bool only_talk){
    const auto& talk=session.conversation();const auto name=session.context().name();
    // The second half of a sentence is answered from where she has arrived.
    const auto seen=follow||!sight_?sight(session):*sight_;sight_.reset();
    std::ostringstream s;s<<"{\"id\":"<<++next_id_<<",\"testo\":"<<json::quote(result.raw_transcript)<<",\"sicurezza\":"<<std::round(result.letters*100)/100<<",\"vicino\":";
    if(result.near_phrase&&!only_talk)s<<"{\"testo\":"<<json::quote(result.near_phrase->spoken)<<",\"ordine\":"<<json::words(result.near_phrase->components)<<",\"punteggio\":"<<number(result.near_phrase->points)<<"}";else s<<"null";
    if(follow)s<<",\"seguito\":true";
    if(listed)s<<",\"in_lista\":true";
    if(early)s<<",\"prima\":true"; // Of the question that is open now.
    if(beyond)s<<",\"oltre\":true"; // Said before the door, sent from behind it.
    // What is open in front of him, over the room: she answers behind it.
    if(const auto* open=session.map_active()?"mappa":session.keyword_panel().active()?"parole":session.interaction().view()==Interaction::View::description?"descrizione":session.interaction().view()==Interaction::View::controls?"comandi":nullptr)s<<",\"aperto\":\""<<open<<'"';
    if(talk.leaving())s<<",\"esce\":true";
    s<<where(session,seen)
     <<",\"ordini\":[";bool first=true;if(!only_talk)for(const auto& words:list(name))if(talk.valid(words)){s<<(first?"":",")<<json::words(words);first=false;}
    s<<"],\"dette\":[";first=true;for(const auto line:lines_){s<<(first?"":",")<<line;first=false;}
    s<<"],\"eseguiti\":[";first=true;for(const auto& words:done_){s<<(first?"":",")<<json::words(words);first=false;}
    s<<"]";if(cut_)s<<",\"interrotta\":{\"id\":"<<cut_->id<<",\"letto\":"<<json::quote(cut_->read)<<"}";
    if(diary_){diary_->settle();if(const auto file=diary_->file();!file.empty())s<<",\"diario\":"<<json::quote(file);}
    s<<"}";return s.str();
}
bool RioLibera::settling(const GameSession& session)const{
    return enabled_&&RioService::instance().state()==RioService::State::ready&&session.conversation().settling();
}
RioLibera::Route RioLibera::route(GameSession& session,const SpeechResult& result){
    if(starts_&&result.error.empty()&&active(session)){
        if(result.rejection!=SpeechRejection::silence){own_=empty_presses_=0;pressed_=false;}
    }
    if(!active(session)||!result.error.empty()||result.rejection==SpeechRejection::silence)return Route::game;
    if(const auto* question=session.conversation().guided())return answer_to(session,result,*question);
    // The recognizer may believe in an order that was not given: a question, a
    // remark, a denial. Then it is a sentence like any other.
    const bool listed=result.accepted&&clear(session.context().name(),result);
    if(listed){
        const bool stop=result.components.size()==1&&plain(result.components.front())=="stop";
        const bool asks=questions_.contains(plain(result.normalized_transcript));
        // A known order that would do nothing here used to vanish in silence.
        const auto& talk=session.conversation();const bool idle=!talk.valid(result.components);
        // Going out cannot be undone and ends the trial: Rio asks "Esco?" for
        // every listed wording but the bare "esci". Once on her way, no more.
        const bool out=Conversation::exits(session.context().name(),result.components)&&!talk.leaving()&&!(language_=="en"?english::leaves_plainly(result.normalized_transcript):plain(result.normalized_transcript)=="esci");
        // Seated, she would only get up ("curati") or walk to the table ("siediti").
        const bool seated=talk.seated()&&(plain(result.components.back())=="recover"||plain(result.components.back())=="use a heal capsule"||plain(result.components.back())=="sit down");
        if(!asks&&!idle&&!out&&!seated&&(!awaits_||stop))return Route::game;
    }else if(!result.accepted){
        // The model writes something even for a breath or a click. On the
        // recordings of intelligenza/ascolto, asking a little more of the very
        // short texts stops 7 noises in 42 and loses 2 sentences in 800.
        const auto text=plain(result.raw_transcript);const auto letters=std::count_if(text.begin(),text.end(),[](char c){return c!=' ';});
        // After "Esco?" even a lone letter counts: "Si'" is often written "C.".
        if(result.letters<.70||letters<(awaits_?1:2)||(letters<=5&&result.letters<.85&&!awaits_))return Route::game;
    }
    send(session,result,false,listed);return Route::brain;
}
RioLibera::Route RioLibera::answer_to(GameSession& session,const SpeechResult& result,const Room::Dialogue& question){
    // An expected answer, said clearly, goes to the game at once, with the
    // original voice; in a riddle whatever the recognizer has accepted, for the
    // brain has no say there. The rest is for the brain, and the question stays open.
    const auto& name=session.context().name();
    const bool early=begun_&&(!begun_->listening||begun_->context!=name),riddle=question.kind=='D';
    if(awaits_&&awaits_in_!=name)awaits_=false;
    const bool listed=result.accepted&&!early&&clear(name,result);
    if(result.accepted&&!early&&(riddle||(listed&&!awaits_)))return Route::game;
    if(!result.accepted){
        const auto text=plain(result.raw_transcript);const auto letters=std::count_if(text.begin(),text.end(),[](char c){return c!=' ';});
        if(result.letters<.70||letters<(awaits_?1:2)||(letters<=5&&result.letters<.85&&!awaits_)){
            if(question.patient&&!early)return Route::game;
            // Here "not understood" is an answer like the others: she asks again.
            log("non capita",result.raw_transcript+" | "+name);auto& talk=session.conversation();
            if(radio_&&!pending_&&talk.phase()!=Conversation::Phase::speaking){talk.think();talk.answer(crackle());}
            return Route::nothing;
        }
    }
    send(session,result,false,listed);return Route::brain;
}
void RioLibera::send(GameSession& session,const SpeechResult& result,bool follow,bool listed,bool beyond){
    drop_asking();greet_until_=0;if(!follow){own_=empty_presses_=0;pressed_=false;}
    give_back(); // A newer sentence takes the place of one still waiting.
    const auto* guided=session.conversation().guided();const bool early=guided&&!follow&&begun_&&(!begun_->listening||begun_->context!=session.context().name()),only_talk=early||(guided&&guided->kind=='D');
    if(!follow)begun_.reset();
    const auto begun=Clock::now();auto json=question(session,result,follow,listed,beyond,early,only_talk);
    if(!follow){said_.push_back(plain(result.raw_transcript));if(said_.size()>3)said_.pop_front();}
    std::cout<<"Rio: question built in "<<std::chrono::duration_cast<std::chrono::microseconds>(Clock::now()-begun).count()<<" us\n";
    log("sentito",result.raw_transcript+(beyond?" | detto prima della porta":"")+" | sicurezza "+std::to_string(int(std::lround(result.letters*100)))+(early?" | detto prima della domanda":"")+(result.near_phrase?" | vicino: "+result.near_phrase->spoken+" "+number(result.near_phrase->points):"")+" | "+session.context().name());
    pending_=Pending{next_id_,result.raw_transcript,unsigned(std::clamp(6100+int(std::lround((result.letters-.7)/.3*3800)),6100,9900)),Clock::now(),std::move(lines_),std::move(done_),awaits_,follow,only_talk,cut_};
    awaits_=false;cut_.reset();lines_.clear();done_.clear();
    session.conversation().think();RioService::instance().ask(next_id_,std::move(json));
}
}
