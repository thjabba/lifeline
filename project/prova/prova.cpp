// Headless rehearsal tool: plays scripted game sections without window or sound,
// logs dialogue cues, vocabularies and answers, and saves screenshots.
#include "app/config.hpp"
#include "app/rio_language.hpp"
#include "app/session_view.hpp"
#include "app/spoken.hpp"
#include "app/rio_libera.hpp"
#include "app/rooms.hpp"
#include "app/rescue.hpp"
#include "game/session.hpp"
#include "speech/italian_backend.hpp"
#include "speech/task.hpp"
#include "ui/subtitles.hpp"
#include "ui/italian_text.hpp"
#include "ui/navigator.hpp"
#include "platform/menu_input.hpp"
#include "platform/microphone.hpp"
#include <SDL3/SDL.h>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
using namespace lifeline;
namespace {
void check(bool ok){if(!ok)throw std::runtime_error(SDL_GetError());}
std::string trim(std::string t){const auto a=t.find_first_not_of(" \t\r"),b=t.find_last_not_of(" \t\r");return a==std::string::npos?"":t.substr(a,b-a+1);}
std::string bench_language(){const char* l=SDL_getenv("LIFELINE_PROVA_LINGUA");return l&&*l?l:"it";} // LIFELINE_PROVA_LINGUA=en: the English files and rules.
struct Player {
    AssetDirectory assets;std::string output;
    std::unique_ptr<SDL_Window,decltype(&SDL_DestroyWindow)> window{nullptr,SDL_DestroyWindow};
    std::unique_ptr<SDL_Renderer,decltype(&SDL_DestroyRenderer)> renderer{nullptr,SDL_DestroyRenderer};
    std::unique_ptr<SessionView> view;GameSession* game=nullptr;Subtitles subtitles;
    std::shared_ptr<const ItalianSpeechFiles> italian;std::unique_ptr<SpeechTask> speech;std::string speech_context;
    // Recognizes a recording exactly as the game does with the microphone.
    void speak(const std::string& path){
        SDL_AudioSpec spec{};Uint8* raw=nullptr;Uint32 size=0;check(SDL_LoadWAV(path.c_str(),&spec,&raw,&size));
        std::vector<std::int16_t> pcm(reinterpret_cast<std::int16_t*>(raw),reinterpret_cast<std::int16_t*>(raw)+size/2);SDL_free(raw);
        if(spec.freq!=16000||spec.channels!=1||spec.format!=SDL_AUDIO_S16)throw std::runtime_error("Serve un WAV 16 kHz mono: "+path);
        if(pcm.size()>160000)pcm.resize(160000);
        const auto& context=game->context();
        if(!italian)italian=std::make_shared<ItalianSpeechFiles>(italian_speech_files(assets.resolve("resources.tsv").parent_path(),SDL_GetBasePath(),bench_language()));
        if(!italian->covers(context.name())){std::cout<<tick<<"\tNESSUNA LISTA ITALIANA\t"<<context.name()<<'\n';return;}
        if(!speech)speech=std::make_unique<SpeechTask>(context.vocabulary(),SpeechMode::commands,nullptr,context.grammar(),SpeechBackendConfiguration{},1,1,context.name(),italian);
        else if(speech_context!=context.name())speech->configure_context(context.vocabulary(),SpeechMode::commands,nullptr,context.grammar(),1,1,context.name(),italian);
        speech_context=context.name();
        speech->configure_target_scope(battle_speech_target_scope(game->combat_targets(),game->combat_panel().active()));
        speech->submit(std::move(pcm));std::optional<SpeechResult> result;while(!(result=speech->take()))SDL_Delay(1);
        const auto score=speech_score(*result);const bool accepted=result->error.empty()&&result->rejection==SpeechRejection::none&&score&&*score>=context.acceptance_threshold();
        std::cout<<tick<<"\tparlato\t"<<path.substr(path.find_last_of("/\\")+1)<<'\t'<<(accepted?"capito":"NON CAPITO")<<'\t'<<result->text<<'\t'<<score.value_or(-1)<<'\t'<<result->diagnostic<<result->error<<'\n';
        if(score)game->recognition_score(std::uint16_t(*score),!result->text.empty());
        if(result->rejection!=SpeechRejection::silence)view->heard(accepted?result->normalized_transcript:result->raw_transcript,accepted);
        if(accepted)game->respond(result->components);else game->recognition_failure(script_speech_failure(result->rejection));
        step();
    }
    unsigned long long tick=0;std::uint64_t playback=0;std::string context,movie;int scene=-1;bool listening=false;std::set<unsigned> missing;std::uint16_t held=0;bool sounds=false;
    Player(const std::string& data,std::string out,const std::string& entry,unsigned seed,bool audio=false):assets(data),output(std::move(out)),subtitles(assets,app_config().text_language==TextLanguage::italian?"it":"en"){
        sounds=audio;
        load_italian_texts(assets);
        window.reset(SDL_CreateWindow("prova",app_config().width,app_config().height,SDL_WINDOW_HIDDEN));check(bool(window));
        renderer.reset(SDL_CreateRenderer(window.get(),nullptr));check(bool(renderer));
        const auto kind=entry=="tutorial"?GameSession::Entry::tutorial:entry=="titolo"?GameSession::Entry::title:entry=="dopo_filmato"?GameSession::Entry::after_movie:entry=="storia"?GameSession::Entry::story:GameSession::Entry::cell;
        std::unique_ptr<GameSession> session;
        if(entry=="ripresa"){ // The program opened again after a power cut.
            auto& net=Rescue::instance();net.folder(std::filesystem::path(output)/"utente");const bool cut=net.interrupted().has_value();
            if(cut)session=net.resume(assets,true,false,seed);
            std::cout<<"0\tinterrotta\t"<<cut<<"\tstanza "<<(session?net.points().back().at.scene:-1)<<'\n';
        }
        if(!session)session=std::make_unique<GameSession>(assets,true,kind,std::filesystem::path(output)/"utente",seed);
        game=session.get();game->debug_steady_effects();view=std::make_unique<SessionView>(assets,renderer.get(),std::move(session),!audio);
    }
    // The safety net as frontend.cpp uses it: "rete" turns it on, "guasto N"
    // makes any operation of a script fail N updates later.
    bool net_on=false,fault=false;unsigned long long fault_at=0;
    bool recover(const std::string& what){
        auto& net=Rescue::instance();if(!net_on||!net.playing())return false;
        const auto begun=SDL_GetTicks();const int from=game->active_scene();
        for(std::string why=what;;){
            net.failed(why);view.reset();game=nullptr;fault=false;
            try{
                auto session=net.resume(assets,true,true,1u);if(!session){std::cout<<tick<<"\tRIPRESA IMPOSSIBILE\n";return false;}
                const auto made=SDL_GetTicks()-begun;
                game=session.get();game->debug_steady_effects();view=std::make_unique<SessionView>(assets,renderer.get(),std::move(session),!sounds);
                playback=0;scene=-1;context.clear();movie.clear();listening=false;rooms_on=false;held=0;
                const auto seen=SDL_GetTicks()-begun;step();
                std::cout<<tick<<"\tRIPRESA\t"<<from<<" > "<<game->active_scene()<<'\t'<<SDL_GetTicks()-begun<<"ms\tsessione "<<made<<" vista "<<seen-made<<'\n';return true;
            }catch(const std::exception& e){why=e.what();if(!game)throw;}
        }
    }
    std::string rio_line;bool rio_held=false;
#ifdef LIFELINE_RIO
    MenuInput menu_input;
    const bool snaps=SDL_getenv("LIFELINE_PROVA_SCATTI")!=nullptr,timed=SDL_getenv("LIFELINE_PROVA_VOCE")!=nullptr;
    int spoken=0,shots=0;std::string shot_text;Uint64 shown_since=0;bool shot_thinking=false;unsigned voice_shot=0;
    // Photographs of what the player sees: thinking, and every subtitle once.
    void snap(){
        if(!snaps)return;
        const auto& talk=game->conversation();const auto now=SDL_GetTicks();char name[48];
        const auto cue=game->playing_cue();
        if(cue&&cue->id!=voice_shot&&cue->elapsed_ms>500){voice_shot=cue->id;SDL_snprintf(name,sizeof name,"s%02d_%02d_voce%u",spoken,++shots,cue->id);photo(name);return;}
        if(talk.thinking()&&!shot_thinking&&now-release_at>1100){shot_thinking=true;SDL_snprintf(name,sizeof name,"s%02d_%02d_pensa",spoken,++shots);photo(name);return;}
        if(rio_line.empty()||rio_line==shot_text||now-shown_since<900)return;
        shot_text=rio_line;SDL_snprintf(name,sizeof name,"s%02d_%02d_dice",spoken,++shots);photo(name);
    }
    Uint64 release_at=0;
    void pump(int ms){run("tempo "+std::to_string(ms));snap();}
    static std::vector<std::int16_t> recording(const std::string& path){
        SDL_AudioSpec spec{};Uint8* raw=nullptr;Uint32 size=0;check(SDL_LoadWAV(path.c_str(),&spec,&raw,&size));
        std::vector<std::int16_t> pcm(reinterpret_cast<std::int16_t*>(raw),reinterpret_cast<std::int16_t*>(raw)+size/2);SDL_free(raw);
        if(spec.freq!=16000||spec.channels!=1||spec.format!=SDL_AUDIO_S16)throw std::runtime_error("Serve un WAV 16 kHz mono: "+path);
        return pcm;
    }
    // The whole path of the player's voice: the key goes down, the sound comes
    // in at its own pace, the key goes up. Nothing touches a real microphone.
    void live(const std::string& path,bool wait,bool once=false){
        auto pcm=recording(path);auto& fake=MicrophoneInput::fake;fake.on=true;
        const auto key=[&](bool down){SDL_Event e{};e.type=down?SDL_EVENT_KEY_DOWN:SDL_EVENT_KEY_UP;e.key.scancode=SDL_SCANCODE_T;e.key.key=SDLK_T;e.key.down=down;view->event(e,0);};
        const auto length=Uint64(pcm.size()/16);const auto presses=fake.presses;const auto asked=SDL_GetTicks();
        // As a person does: if the key does nothing, try again.
        for(int i=0;i<200;++i){fake.samples=pcm;fake.start=SDL_GetTicks()+60;key(true);if(fake.presses!=presses)break;if(once)break;key(false);if(!wait&&i>20)break;pump(50);}
        ++spoken;shot_thinking=false;const bool heard=fake.presses!=presses;
        std::cout<<tick<<"\tdetta\t"<<asked<<"ms\t"<<(heard?"premuto":"TASTO IGNORATO")<<"\t"<<SDL_GetTicks()<<"ms\t"<<path.substr(path.find_last_of("/\\")+1)<<'\n';
        const auto end=fake.start+length;while(SDL_GetTicks()<end){view->render();observe();SDL_Delay(4);}
        key(false);release_at=SDL_GetTicks();std::cout<<tick<<"\trilascio\t"<<release_at<<"ms\t"<<context<<'\n';
        if(!wait||!heard)return;
        pump(450);const auto limit=SDL_GetTicks()+60000;while(view->conversing()&&SDL_GetTicks()<limit)pump(30);
        pump(300);run("stato");
    }
#endif
    void observe(){
#ifdef LIFELINE_RIO
        {const auto& talk=game->conversation();const auto* now=talk.subtitle();const std::string text=now?*now:"";
         if(text!=rio_line){rio_line=text;shown_since=SDL_GetTicks();std::cout<<tick<<"\trio\t"<<SDL_GetTicks()<<"ms\t"<<(text.empty()?"-":text)<<'\n';}
         if(talk.holding()!=rio_held){rio_held=talk.holding();std::cout<<tick<<"\tattesa\t"<<SDL_GetTicks()<<"ms\t"<<(rio_held?"sospesa":"ripresa")<<'\n';}}
#endif
        if(const auto cue=game->playing_cue();cue&&cue->playback!=playback){
            playback=cue->playback;const auto line=subtitles.voice({cue->id,0,0,0});
            if(!line)missing.insert(cue->id);
#ifdef LIFELINE_RIO
            if(timed)std::cout<<tick<<"\tparte\t"<<SDL_GetTicks()<<"ms\t"<<cue->id<<'\n';
#endif
            std::cout<<tick<<"\tvoce\t"<<cue->id<<'\t'<<cue->duration_ms<<"ms\t"<<(line?line->text:std::string("### MANCA"))<<'\n';
        }
        const auto now=game->fullscreen_movie_visible()?game->fullscreen_movie_name():std::string{};
        if(now!=movie){movie=now;std::cout<<tick<<"\tfilmato\t"<<(movie.empty()?"-":movie)<<'\n';}
        if(game->context().name()!=context){context=game->context().name();std::cout<<tick<<"\tvocabolario\t"<<context<<"\tsoglia "<<game->context().acceptance_threshold()<<'\n';}
        if(game->scene_number()!=scene){scene=game->scene_number();std::cout<<tick<<"\tscena\t"<<scene<<'\n';}
        if(game->listening()!=listening){listening=game->listening();std::cout<<tick<<"\tascolto\t"<<(listening?"si":"no")<<'\t'<<context<<'\n';}
    }
#ifdef LIFELINE_RIO
    // Without the view (and its RioLibera) a script that talks to Rio needs the
    // room too: from the first such command on, she is where the game says.
    Rooms rooms;bool rooms_on=false;
    void rooms_ready(){
        if(rooms_on||app_config().rio_libera)return;rooms_on=true;const auto text=[](const char* t){const std::string s(t?t:"");return std::filesystem::path(std::u8string(s.begin(),s.end()));};
        auto brain=text(SDL_getenv("LIFELINE_CERVELLO"));if(brain.empty())brain=text(SDL_GetBasePath())/(app_config().text_language==TextLanguage::english?"../../cervello_en":"../../cervello");
        rooms.load(brain.lexically_normal(),[](const std::string& what){std::cout<<"STANZE\t"<<what<<'\n';});rooms.follow(*game);
    }
#endif
    void step(){
#ifdef LIFELINE_RIO
        if(rooms_on)rooms.follow(*game);
#endif
        game->microphone_state(2);game->buttons(held,false);game->advance();++tick;observe();}
    // Goes on until somebody has to decide: films skipped, fights fought.
    std::set<std::pair<int,int>> seen_points;bool stop_at_fight=false;bool immortal=false;std::size_t shots_fired=0;std::map<std::string,std::map<std::string,std::pair<int,float>>> parts;std::string last_part,last_who;float last_health=0;
    static std::string quoted(const std::string& t){std::string r="\"";for(const char c:t){if(c=='"'||c=='\\')r+='\\';if(static_cast<unsigned char>(c)>=32)r+=c;}return r+'"';}
    void pilot(int limit){
        float lx=0,lz=0;int quiet=0,since=0;const int from=int(tick);std::uint64_t skipped=~0ull;const char* why="tempo";bool fought=false;
        for(;limit>0;--limit){
            if(game->fullscreen_movie_visible()&&game->fullscreen_movie_skippable()&&game->fullscreen_movie_generation()!=skipped){skipped=game->fullscreen_movie_generation();game->skip_fullscreen_movie(skipped);}
            if(immortal)if(const auto h=game->player_health();h&&*h>0&&*h<1000)game->debug_quantity(1,1000);
            const bool fight=game->context().name().starts_with("os_btl")&&game->combat_panel().active();
            if(fight&&stop_at_fight){why="scontro";break;}
            if(fight){fought=true;quiet=0;
                if(game->listening()&&++since>=130){since=0;
                    float all=0;std::string who;for(const auto& e:game->battle_enemies())if(e.object>=0&&e.family>=0){all+=e.health;who+=std::to_string(e.family)+",";}
                    if(!last_part.empty()&&last_who==who){auto& p=parts[who][last_part];p.first+=1;p.second+=std::max(0.f,last_health-all);}
                    std::vector<std::string> on;for(const auto& t:game->context().grammar().phrases())if(const auto g=game->context().grammar().parse(std::vector<std::string>{"shoot",t});g.matched_words>=2){bool part=false;for(const int w:g.sequence)part|=(w>=16&&w<=18)||(w>=60&&w<=92);if(part)on.push_back(t);}
                    std::string pick;float best=-1;for(const auto& t:on){const auto& p=parts[who][t];const float v=p.first==0?1000.f:p.second/float(p.first)+20.f/float(p.first*p.first);if(v>best){best=v;pick=t;}}
                    std::vector<std::string> w{"shoot"};if(!pick.empty())w.push_back(pick);last_part=pick;last_health=all;last_who=who;++shots_fired;const bool ok=game->respond(w);std::cout<<tick<<"\tsparo\t"<<(pick.empty()?std::string("-"):pick)<<'\t'<<ok<<"\tvita "<<game->player_health().value_or(-1);for(const auto& e:game->battle_enemies())if(e.object>=0)std::cout<<"\t"<<e.family<<':'<<e.status<<':'<<e.health<<'/'<<e.full;std::cout<<'\n';}
                step();continue;}
            if(game->return_to_title()){why="titolo";break;}
            if(game->control_panel().active()&&game->control_panel().type()!=5){if(++quiet>40){why="pannello";break;}step();continue;}
            const auto& at=game->scene_objects().actor_motion().position;const bool still=std::abs(at.x-lx)+std::abs(at.z-lz)<.02f;lx=at.x;lz=at.z;
            if(game->listening()&&!game->speaking()&&(still||game->context().name().starts_with("os_"))){if(++quiet>30){why="ascolta";break;}}else quiet=0;
            if(!fight&&game->active_scene()<1000&&tick%15==0&&(game->panel_available()||(game->analysis_assets().active()&&int(game->interaction().view())>0))){bool fresh=false;for(const auto* r:game->analysis_assets().records())fresh|=r->kind()==2&&!seen_points.contains({game->active_scene(),int(r->event())});if(fresh){why="punto";break;}}
            if(game->active_scene()==1015){why="morta";for(int i=0;i<60;++i)step();break;}
            step();
        }
        const auto& m=game->scene_objects().actor_motion();
        std::cout<<"DECIDI\t{\"tick\":"<<tick<<",\"passi\":"<<int(tick)-from<<",\"perche\":\""<<why<<"\",\"scena\":"<<game->scene_number()<<",\"attiva\":"<<game->active_scene()<<",\"voc\":"<<quoted(game->context().name())<<",\"ascolta\":"<<game->listening()<<",\"scontro\":"<<fought<<",\"vita\":"<<game->player_health().value_or(-1)<<",\"capsule\":"<<game->item_quantity(3)<<",\"pann\":"<<(game->control_panel().active()?game->control_panel().type():0)<<",\"pos\":["<<m.position.x<<','<<m.position.z<<"],\"punti\":[";
        bool first=true;if(game->panel_available()||game->analysis_assets().active())for(const auto* r:game->analysis_assets().records()){std::cout<<(first?"":",")<<"["<<r->event()<<","<<r->kind()<<","<<r->control()<<","<<quoted(r->label)<<"]";first=false;}
        std::cout<<"],\"frasi\":[";first=true;const auto name=game->context().name();if(!name.starts_with("ai_")){int n=0;for(const auto& p:game->context().grammar().phrases())if(n<160){std::cout<<(first?"":",")<<quoted(p);first=false;++n;}}
        std::cout<<"],\"flag\":[";first=true;for(const auto& [id,v]:game->story_flags().snapshot())if(v&&id<1998){std::cout<<(first?"":",")<<id;first=false;}
        std::cout<<"]}\n";
    }
    static bool snap_png(){return SDL_getenv("LIFELINE_PROVA_SCATTI")!=nullptr;}
    void photo(const std::string& name){
        // Two frames let the view load panels created by the last game tick.
        for(int i=0;i<2;++i)view->render();
        SDL_Surface* image=SDL_RenderReadPixels(renderer.get(),nullptr);check(image);const bool ok=snap_png()?SDL_SavePNG(image,(output+"/"+name+".png").c_str()):SDL_SaveBMP(image,(output+"/"+name+".bmp").c_str());SDL_DestroySurface(image);check(ok);
        std::cout<<tick<<"\tfoto\t"<<name<<'\n';
    }
    void run(const std::string& row){
        std::istringstream in(row);std::string command;in>>command;std::string rest;std::getline(in,rest);rest=trim(rest);
#ifdef LIFELINE_RIO
        for(const char* talks:{"conversa","conversa_ordini","conversa_vieta","posto","innocui","ascolta_rio","stato","vale","finita"})if(command==talks)rooms_ready();
#endif
        if(command=="attendi"){for(int n=std::stoi(rest);n-->0;)step();}
        else if(command=="ascolto"){int limit=rest.empty()?7200:std::stoi(rest);while(!game->listening()&&limit-->0)step();std::cout<<tick<<(game->listening()?"\tpronto\t":"\tNON PRONTO\t")<<context<<'\n';}
        else if(command=="silenzio"){int limit=rest.empty()?7200:std::stoi(rest);while(game->speaking()&&limit-->0)step();}
        else if(command=="voce"){const unsigned id=std::stoul(rest);int limit=14400;while(!(game->playing_cue()&&game->playing_cue()->id==id)&&limit-->0)step();if(limit<0)std::cout<<tick<<"\tvoce non arrivata\t"<<id<<'\n';}
        else if(command=="filmato_finito"){int limit=40000;while(game->fullscreen_movie_visible()&&limit-->0)step();}
        else if(command=="salta"){std::cout<<tick<<"\tsalto\t"<<game->skip_fullscreen_movie(game->fullscreen_movie_generation())<<'\n';step();}
        else if(command=="conferma"){std::cout<<tick<<"\tconferma\t"<<game->confirm()<<'\n';step();}
        else if(command=="tasto"){held=std::uint16_t(std::stoul(rest,nullptr,16));for(int i=0;i<4;++i)step();held=0;for(int i=0;i<4;++i)step();std::cout<<tick<<"\ttasto\t"<<rest<<'\n';}
        else if(command=="pausa"){for(int i=0;i<4;++i){game->buttons(8,true);game->advance();++tick;}for(int i=0;i<4;++i)step();}
        else if(command=="pannello"){game->select_panel(rest!="su");step();}
        else if(command=="pilota")pilot(rest.empty()?20000:std::stoi(rest));
        else if(command=="rete")net_on=rest!="0";
        else if(command=="guasto"){
            std::vector<unsigned> all;for(const auto& [opcode,shape]:game->binding_shapes())all.push_back(opcode);
            fault=true;fault_at=tick+std::stoul(rest);
            game->debug_observe_bindings(all,[this](const script::Invocation& call){if(fault&&tick>=fault_at){fault=false;throw std::runtime_error("guasto di prova nell'operazione "+std::to_string(call.opcode));}});
        }
        else if(command=="muori"){std::cout<<tick<<"\tmuore\n"<<std::flush;std::_Exit(9);} // As when the power goes off.
        else if(command=="avviso"){ // How the words of the safety net look, together with a note of Rio.
            for(int i=0;i<2;++i)view->render();RescueNotice net;net.say(rest);subtitles.render_note(renderer.get(),"Rio si sta preparando: per ora valgono i comandi di sempre");net.render(renderer.get());
            SDL_Surface* image=SDL_RenderReadPixels(renderer.get(),nullptr);check(image);const bool ok=SDL_SavePNG(image,(output+"/avviso.png").c_str());SDL_DestroySurface(image);check(ok);
        }
        else if(command=="chiudi"){Rescue::instance().close();}
        else if(command=="immortale"){immortal=rest!="0";}
        else if(command=="quantita"){std::istringstream l(rest);unsigned id=0;int n=0;l>>id>>n;game->debug_quantity(id,n);} // quantita 1 40: how much life, or how many of a thing.
        else if(command=="fermo_scontro"){stop_at_fight=rest!="0";} // "pilota" stops when a fight begins: somebody else fights it.
        else if(command=="vita"){game->debug_quantity(1,std::stoi(rest));}
        else if(command=="oggetto"){std::istringstream l(rest);int id=0,n=0;l>>id>>n;game->debug_quantity(id,n);}
        else if(command=="lotta"){ // lotta N: up to N updates, less if the fight ends, Rio dies or (N<0) as soon as she listens.
            int n=std::stoi(rest);const bool until=n<0;if(until)n=-n;const auto on=[&]{return game->context().name().starts_with("os_btl")&&game->combat_panel().active()&&game->active_scene()!=1015;};
            if(until){for(;n>0&&on()&&!game->listening();--n)step();}else for(;n>0&&on();--n)step();
            std::cout<<"LOTTA\t{\"tick\":"<<tick<<",\"on\":"<<on()<<",\"ascolta\":"<<game->listening()<<",\"parla\":"<<game->speaking()<<",\"attiva\":"<<game->active_scene()<<",\"scena\":"<<game->scene_number()<<",\"voc\":"<<quoted(game->context().name())<<",\"vita\":"<<game->player_health().value_or(-1)<<",\"ogg\":[";
            for(int i=1;i<=8;++i)std::cout<<(i>1?",":"")<<game->item_quantity(unsigned(i));
            const auto& t=game->combat_targets();std::cout<<"],\"scelto\":"<<t.enemy()<<",\"parte\":"<<t.part()<<",\"parti\":[";
            for(unsigned e=0;e<3;++e){std::cout<<(e?",[":"[");const auto& g=t.groups()[e];if(g.source){const auto labels=g.source();bool f=true;for(unsigned i=0;i<8;++i)if(labels[i]){std::cout<<(f?"[":",[")<<quoted(*labels[i])<<","<<g.states[i]<<"]";f=false;}}std::cout<<"]";}
            std::cout<<"],\"nemici\":[";bool f=true;for(const auto& e:game->battle_enemies()){std::cout<<(f?"[":",[")<<e.object<<","<<e.family<<","<<e.status<<","<<e.health<<","<<e.full<<"]";f=false;}
            const auto& m=game->scene_objects().actor_motion();std::cout<<"],\"gesto\":"<<game->scene_objects().animation()<<",\"pos\":["<<m.position.x<<","<<m.position.z<<"]}\n";
        }
        else if(command=="istantanea"){auto b=game->game_context();std::ofstream(rest,std::ios::binary).write(reinterpret_cast<const char*>(b.data()),std::streamsize(b.size()));std::cout<<tick<<"\tistantanea\t"<<b.size()<<'\n';}
        else if(command=="riprendi"){ // riprendi SCENA file
            std::istringstream l(rest);int next=0;std::string name;l>>next>>name;std::ifstream in(name,std::ios::binary);std::vector<std::uint8_t> b((std::istreambuf_iterator<char>(in)),{});if(b.empty())throw std::runtime_error("Istantanea vuota: "+name);
            seen_points.clear();game->debug_load(std::move(b),next);step();std::cout<<tick<<"\tripreso\t"<<next<<'\n';
        }
        else if(command=="effetti"){const auto in=std::as_const(*game).live_effects().debug_instances();std::string types;int n=0;for(const auto& x:in)if(x){types+=" "+std::to_string(x->type);++n;}std::cout<<tick<<"\teffetti\t"<<n<<'/'<<in.size()<<':'<<types<<'\n';}
        else if(command=="risorse"){std::cout<<tick<<"\trisorse\t-\n";}
        else if(command=="spia"){int n=std::stoi(rest);std::string old;while(n-->0){step();const auto g=game->debug_speech_gates();std::ostringstream o;o<<"disp "<<game->panel_available()<<" voce "<<g[0]<<g[1]<<g[2]<<g[3]<<" parla "<<game->speaking()<<" attiva "<<game->analysis_assets().active()<<" vista "<<int(game->interaction().view())<<" punti "<<game->analysis_assets().records().size()<<" tasti "<<game->requested_buttons()<<" scena "<<game->active_scene();if(o.str()!=old){old=o.str();std::cout<<tick<<"\tspia\t"<<old<<'\n';}}}
        else if(command=="codice"){ // Types the digits on the operator's keypad and confirms.
            const std::string keys="789<456<123^0*#^";const auto go=[&](std::size_t to){for(int n=0;n<12&&game->control_panel().active()&&std::size_t(game->control_panel().selection())!=to;++n){const int now=game->control_panel().selection(),r=now/4,c=now%4,tr=int(to)/4,tc=int(to)%4;game->panel_direction(c>tc?2:c<tc&&r==tr?3:r>tr?0:r<tr?1:3);for(int k=0;k<5;++k)step();}game->confirm();for(int k=0;k<8;++k)step();};
            for(const char c:rest)if(const auto at=keys.find(c);at!=std::string::npos)go(at);
            std::cout<<tick<<"\tcodice\t"<<game->control_panel().text()<<'\n';go(11);for(int k=0;k<30;++k)step();
        }
        else if(command=="punti"){for(const auto* r:game->analysis_assets().records())std::cout<<tick<<"\tpunto\t"<<r->event()<<"\ttipo "<<r->kind()<<"\tcomando "<<r->control()<<'\t'<<r->label<<'\n';}
        else if(command=="opera"){ // The operator's own hands: opens the analysis panel, moves to that point and confirms.
            unsigned want=0;int side=1;{std::istringstream l(rest);l>>want>>side;}bool done=false;seen_points.insert({game->active_scene(),int(want)});
            if(!game->analysis_assets().active()){for(int i=0;i<60&&!game->panel_available();++i)step();
            game->confirm();for(int i=0;i<30;++i)step();}
            for(int i=0;i<40;++i){const auto* a=game->interaction().active();if(a&&a->event()==want){done=true;break;}game->panel_direction(i<14?2:3);for(int k=0;k<6;++k)step();}
            if(done)for(int i=0;i<3&&game->interaction().view()!=Interaction::View::closed;++i){if(side==0&&game->interaction().view()==Interaction::View::controls){game->panel_direction(3);for(int k=0;k<10;++k)step();}if(game->control_panel().active()&&game->control_panel().type()==3)break;game->confirm();for(int k=0;k<40;++k)step();}
            std::cout<<tick<<"\topera\t"<<want<<'\t'<<(done?"trovato":"NON TROVATO")<<"\tvista "<<int(game->interaction().view())<<"\tpannello "<<game->control_panel().active()<<' '<<game->control_panel().type()<<'\n';
            if(!done){game->cancel();for(int i=0;i<20;++i)step();}
        }
        else if(command=="di"){
            std::vector<std::string> words;std::istringstream list(rest);std::string word;while(std::getline(list,word,'+'))words.push_back(trim(word));
            game->recognition_score(9000);const bool ok=game->respond(words);std::cout<<tick<<"\tdetto\t"<<rest<<'\t'<<(ok?"accettato":"RIFIUTATO")<<'\t'<<context<<'\n';step();
        }
        else if(command=="parla")speak(rest);
        else if(command=="corri"){ // Seconds of the game, many times faster than real: updates without a picture, one view every ten.
            for(long n=std::stol(rest)*60;n-->0;){step();if(n%10==0){view->render();observe();}}std::cout<<tick<<"\tcorsi\t"<<rest<<'\n';
        }
        else if(command=="dati"){std::istringstream l(rest);std::cout<<tick<<"\tdati";for(unsigned w;l>>w;)std::cout<<'\t'<<w<<'='<<game->debug_scene_data(w);std::cout<<'\n';} // Values the scene's program keeps for itself.
        else if(command=="tieni"){std::istringstream l(rest);std::string bits;int n=0;l>>bits>>n;held=std::uint16_t(std::stoul(bits,nullptr,16));while(n-->0)step();held=0;step();} // tieni 1000 30: that button held for 30 steps.
        else if(command=="fallito"){game->recognition_failure(std::stoi(rest));step();}
        else if(command=="foto")photo(rest);
        else if(command=="nomi"){ // The real key of the names: giu, su, or a tap.
            const auto key=[&](bool down){SDL_Event e{};e.type=down?SDL_EVENT_KEY_DOWN:SDL_EVENT_KEY_UP;e.key.scancode=SDL_SCANCODE_TAB;e.key.key=SDLK_TAB;e.key.down=down;view->event(e,0);};
            if(rest!="su")key(true);if(rest!="giu")key(false);
        }
        else if(command=="chiave"){ // Any key, by its English name, as from the keyboard.
            SDL_Event e{};e.key.scancode=SDL_GetScancodeFromName(rest.c_str());e.key.key=SDL_GetKeyFromScancode(e.key.scancode,SDL_KMOD_NONE,false);
            for(const bool down:{true,false}){e.type=down?SDL_EVENT_KEY_DOWN:SDL_EVENT_KEY_UP;e.key.down=down;view->event(e,0);view->render();}
        }
        else if(command=="misura"){int w=0,h=0;SDL_sscanf(rest.c_str(),"%dx%d",&w,&h);check(SDL_SetWindowSize(window.get(),w,h));check(SDL_SyncWindow(window.get()));app_config().width=w;app_config().height=h;}
        else if(command=="lingua"){auto& c=app_config();c.text_language=rest=="en"?TextLanguage::english:TextLanguage::italian;c.command_language=rest=="en"?CommandLanguage::english:CommandLanguage::italian;} // As the menu does.
        else if(command=="rio_si"||command=="rio_no")app_config().rio_libera=command=="rio_si"; // As the menu does.
        else if(command=="tempo"){for(const auto end=SDL_GetTicks()+std::stoul(rest);SDL_GetTicks()<end;SDL_Delay(8)){view->render();observe();}}
        else if(command=="microfono"){ // Holds the real push-to-talk key for the given milliseconds.
            const auto key=[&](bool down){SDL_Event e{};e.type=down?SDL_EVENT_KEY_DOWN:SDL_EVENT_KEY_UP;e.key.scancode=SDL_SCANCODE_T;e.key.key=SDLK_T;e.key.down=down;view->event(e,0);};
            run("tempo 700");key(true);run("tempo "+rest);key(false);run("tempo 1500");
        }
        else if(command=="impronta"){ // Everything a save would contain, except the play-time counter.
            auto b=game->game_context();std::uint64_t h=1469598103934665603ull;std::ofstream f(output+"/impronta_"+rest+".bin",std::ios::binary);
            for(std::size_t i=0;i<b.size();++i)if(i<12||i>=16){h=(h^b[i])*1099511628211ull;f.put(char(b[i]));}
            const auto& m=game->scene_objects().actor_motion();std::cout<<tick<<"\timpronta\t"<<rest<<'\t'<<std::hex<<h<<std::dec<<'\t'<<b.size()<<" byte\trio "<<m.position.x<<','<<m.position.z<<'\t'<<context<<'\n';
        }
        else if(command=="contesto"){int limit=3600;while((context!=rest||!game->listening()||game->speaking())&&limit-->0)step();std::cout<<tick<<(limit>0?"\tarrivata\t":"\tNON ARRIVATA\t")<<context<<'\n';}
#ifdef LIFELINE_RIO
        else if(command=="stato"){
            const auto& t=game->conversation();const auto& o=game->scene_objects();const auto& m=o.actor_motion();
            std::cout<<tick<<"\tstato\t"<<context<<" fase "<<int(t.phase())<<" sospesa "<<t.holding()<<" possibile "<<t.possible()<<" cammina "<<t.walking()<<" seduta "<<t.seated()<<" modo "<<o.route_mode()<<" libera "<<o.automatic_commands()<<" gesto "<<o.animation()<<" pos "<<m.position.x<<','<<m.position.z<<" ordini "<<t.pending_orders()<<" vita "<<game->player_health().value_or(-1)<<" capsule "<<game->item_quantity(3)<<" silenzio "<<t.silence()/60<<" ferma "<<t.still()/60<<" da "<<int(std::min(t.since_own(),599940u)/60)<<'\n';
        }
        else if(command=="conversa"||command=="conversa_ordini"||command=="conversa_vieta"){ // [ms of thinking] [face] [gesture] text  |  orders after //
            std::istringstream values(rest);unsigned ms=0;Conversation::Reply reply;values>>ms>>reply.base>>reply.gesture;std::string text;std::getline(values,text);text=trim(text);
            if(const auto at=text.find("//");at!=std::string::npos){
                std::istringstream steps(text.substr(at+2));for(std::string one;std::getline(steps,one,';');){Conversation::Words words;std::istringstream list(one);for(std::string word;std::getline(list,word,'+');)words.push_back(trim(word));reply.orders.push_back({{words},command!="conversa_vieta"});}
                text=trim(text.substr(0,at));
            }
            reply.text=text;auto& talk=game->conversation();std::cout<<tick<<"\tconversa\tpossibile "<<talk.possible()<<'\n';talk.think();
            for(unsigned n=ms*60/1000;n-->0;)step();
            talk.answer(std::move(reply));step();
        }
        else if(command=="posto"){ // Rio in that view, standing still and listening, whatever happened before.
            const auto end=SDL_GetTicks()+90000;const std::map<std::string,std::string> way{{"os_604.ctx","Table"},{"os_607.ctx","Desk"},{"os_608.ctx","Lockers"},{"os_611.ctx","Vending machines"},{"ai_013.ctx",""}};
            const bool open=rest==Room::now().open+".ctx"||rest=="ai_013.ctx";const auto calm=[&]{const auto& c=game->conversation();return game->listening()&&!game->speaking()&&!view->conversing()&&(!c.walking()||(open&&context==rest&&!c.leaving()))&&!c.settling();}; // In the open room she strolls about.
            const auto wait=[&](unsigned ms){const auto stop=std::min<Uint64>(end,SDL_GetTicks()+ms);while(SDL_GetTicks()<stop&&!calm())pump(40);};
            const auto& talk=game->conversation(); // Already there and only talking: the next sentence may cut in.
            if(context==rest&&!talk.seated()&&(!talk.walking()||open)&&!talk.leaving()&&game->listening()&&!talk.pending_orders()&&!talk.thinking()&&!game->speaking()){std::cout<<tick<<"\tal posto\t"<<context<<'\n';return;}
            wait(30000);
            for(int i=0;i<4&&(context!=rest||game->conversation().seated())&&SDL_GetTicks()<end;++i){
                Conversation::Words words;if(rest=="ai_013.ctx")words={game->conversation().seated()?"Get up":"Go back"};
                else for(const char* go:{"Go to the","Go to"})for(const auto& name:{way.at(rest),std::string("Desks")})if(words.empty()&&(name!="Desks"||rest=="os_607.ctx")&&game->conversation().valid({go,name}))words={go,name};
                if(words.empty()){pump(300);continue;}
                game->recognition_score(9000);game->respond(words);pump(900);wait(25000);
            }
            std::cout<<tick<<(context==rest?"\tal posto\t":"\tNON AL POSTO\t")<<context<<'\n';
        }
        else if(command=="innocui"){if(rest!="-")Conversation::harmless_orders(RioLibera::orders_in(rest,"ordini_innocui"));std::cout<<tick<<"\tinnocui letti\n";} // "-": those of the room.
        // To try the other rooms without playing up to them.
        else if(command=="entra_scena"){game->debug_enter_authored_scene(unsigned(std::stoul(rest)));std::cout<<tick<<"\tentro nella scena\t"<<rest<<'\n';step();}
        else if(command=="flag_su"||command=="flag_giu"){std::istringstream l(rest);for(unsigned n;l>>n;)game->debug_scene_flag(n,command=="flag_su");}
        else if(command=="evento"){std::cout<<tick<<"\tevento di scena\t"<<rest<<'\t'<<game->debug_dispatch_scene_event(unsigned(std::stoul(rest)))<<'\n';step();}
        else if(command=="fino_vita"){int limit=60000;while(game->player_health().value_or(0)>std::stoi(rest)&&limit-->0)step();std::cout<<tick<<(limit>0?"\tvita\t":"\tNON SCESA\t")<<game->player_health().value_or(-1)<<'\n';} // Waits, giving no orders.
        else if(command=="dal_titolo"){ // What the game does after "back to the title": another session, from the title screen.
            view.reset();auto session=std::make_unique<GameSession>(assets,true,GameSession::Entry::title,std::filesystem::path(output)/"utente",1u);
            game=session.get();game->debug_steady_effects();view=std::make_unique<SessionView>(assets,renderer.get(),std::move(session),!sounds);playback=0;scene=-1;context.clear();movie.clear();listening=false;rooms_on=false;std::cout<<tick<<"\tdal titolo\n";
        }
        else if(command=="combatti"){ // combatti 60 shoot + left eye ; shoot + mouth: those orders in turn until the fight is over.
            std::istringstream l(rest);int left=0;l>>left;std::vector<std::string> orders;for(std::string one;std::getline(l,one,';');)if(!trim(one).empty())orders.push_back(trim(one));
            const auto on=[&]{return game->combat_panel().active();};std::size_t n=0;
            while(on()&&left-->0){for(int i=0;i<900&&on()&&!game->listening();++i)step();if(!on())break;run("di "+orders.at(n++%orders.size()));for(int i=0;i<150&&on();++i)step();}
            for(int i=0;i<900&&on();++i)step();std::cout<<tick<<(on()?"\tSCONTRO APERTO\t":"\tscontro finito\t")<<context<<'\n';
        }
        else if(command=="fino_scena"){int limit=3000;while(int(game->scene_number())!=std::stoi(rest)&&limit-->0)step();std::cout<<tick<<(limit>0?"\tin scena\t":"\tNON IN SCENA\t")<<rest<<'\n';}
        else if(command=="calma"){int limit=rest.empty()?1500:std::stoi(rest);while((!game->listening()||game->speaking())&&limit-->0)step();std::cout<<tick<<(limit>0?"\tcalma\t":"\tNON CALMA\t")<<context<<'\n';}
        else if(command=="libera"){ // Away from what she is looking at, into the open room.
            run("calma 1500");if(context!=rest){game->recognition_score(9000);game->respond({"Go back"});int limit=2500;while((context!=rest||!game->listening())&&limit-->0)step();
                if(context!=rest){run("calma 1500");game->recognition_score(9000);game->respond({"Run"});limit=2500;while((context!=rest||!game->listening())&&limit-->0)step();}run("attendi 200");}
            std::cout<<tick<<(context==rest?"\tlibera\t":"\tNON LIBERA\t")<<context<<'\n';
        }
        else if(command=="raggiungi"){ // raggiungi os_073.ctx Security Room: goes there unless she is there already.
            const auto cut=rest.find(' ');const auto there=rest.substr(0,cut);run("calma 1500");
            if(context!=there){run("di "+trim(rest.substr(cut+1)));int limit=12000;while((context!=there||!game->listening()||game->speaking())&&limit-->0)step();}
            std::cout<<tick<<(context==there?"\traggiunto\t":"\tNON RAGGIUNTO\t")<<context<<'\n';
        }
        else if(command=="flag"){std::istringstream l(rest);std::cout<<tick<<"\tflag";for(unsigned n;l>>n;)std::cout<<'\t'<<n<<'='<<game->story_flag(n);std::cout<<"\tscena "<<game->active_scene()<<"\tstanza "<<Room::now().scene<<'\n';}
        else if(command=="viva_breve"){ // As a player in a hurry: goes on as soon as Rio has begun to answer and has nothing left to do.
            live(rest,false);const auto end=SDL_GetTicks()+45000;const auto& talk=game->conversation();
            pump(400);while(SDL_GetTicks()<end&&view->conversing()&&!(talk.phase()==Conversation::Phase::speaking&&!talk.pending_orders()&&!rio_line.empty()&&SDL_GetTicks()-shown_since>350))pump(20);
            pump(120);run("stato");
        }
        else if(command=="tasto_giu"||command=="tasto_su"){ // The real talk key, with a fake microphone: rest is the recording.
            auto& fake=MicrophoneInput::fake;const bool down=command=="tasto_giu";
            if(down){fake.on=true;fake.samples=rest.empty()?std::vector<std::int16_t>(160000):recording(rest);fake.start=SDL_GetTicks();}
            const auto before=fake.presses;const auto at=SDL_GetTicksNS();
            SDL_Event e{};e.type=down?SDL_EVENT_KEY_DOWN:SDL_EVENT_KEY_UP;e.key.scancode=SDL_SCANCODE_T;e.key.key=SDLK_T;e.key.down=down;view->event(e,0);
            const auto us=(SDL_GetTicksNS()-at)/1000;observe();const auto& t=game->conversation();
            std::cout<<tick<<'\t'<<command<<'\t'<<SDL_GetTicks()<<"ms\t"<<(down?fake.presses!=before?"premuto":"IGNORATO":"lasciato")<<"\tin "<<us<<" us\tfase "<<int(t.phase())<<"\tscritta "<<(t.subtitle()?"RESTA":"via")<<'\n';
        }
        else if(command=="segna"){std::cout<<tick<<"\tsegna\t"<<SDL_GetTicks()<<"ms\t"<<rest<<'\n';}
        else if(command=="ascolta_rio"){game->conversation().listen();step();}
        else if(command=="finita"){int limit=rest.empty()?3600:std::stoi(rest);const auto& t=game->conversation();while((t.phase()!=Conversation::Phase::idle||t.pending_orders())&&limit-->0)step();std::cout<<tick<<(limit>0?"\tconversazione finita\t":"\tCONVERSAZIONE NON FINITA\t")<<context<<'\n';for(const auto& e:game->conversation().take_events())std::cout<<tick<<"\tevento\t"<<e.kind<<'\t'<<e.text<<'\n';}
        else if(command=="subito")std::cout<<tick<<"\tsubito\t"<<SDL_GetTicks()<<"ms\t"<<(view->say(rest)?"inviata":"NON INVIATA")<<'\t'<<rest<<'\n'; // Does not wait for the answer.
        else if(command=="scrivi"){SDL_Event e{};e.type=SDL_EVENT_TEXT_INPUT;e.text.text=rest.c_str();view->event(e,menu_input);run("tempo 80");}
        else if(command=="premi"){ // Real keyboard events, by key name, for menus and settings.
            std::istringstream names(rest);for(std::string name;names>>name;){
                const auto key=SDL_GetKeyFromName(name.c_str());if(key==SDLK_UNKNOWN)throw std::runtime_error("Tasto sconosciuto: "+name);
                for(const bool down:{true,false}){SDL_Event e{};e.type=down?SDL_EVENT_KEY_DOWN:SDL_EVENT_KEY_UP;e.key.key=key;e.key.scancode=SDL_GetScancodeFromKey(key,nullptr);e.key.down=down;view->event(e,menu_input);run("tempo 80");}
            }
        }
        else if(command=="rio_pronta"){const auto end=SDL_GetTicks()+std::stoul(rest)*1000;while(SDL_GetTicks()<end&&!view->rio_ready())run("tempo 100");std::cout<<tick<<(view->rio_ready()?"\tRIO PRONTA\t":"\tRIO NON PRONTA\t")<<SDL_GetTicks()<<"ms\n";}
        else if(command=="dici"||command=="scrivi"){ // A recording, or a text, through the real session view, in real time.
            bool sent=false;const auto begun=SDL_GetTicks();
            if(command=="scrivi")sent=view->say(rest);
            else{
                SDL_AudioSpec spec{};Uint8* raw=nullptr;Uint32 size=0;check(SDL_LoadWAV(rest.c_str(),&spec,&raw,&size));std::vector<std::int16_t> pcm(reinterpret_cast<std::int16_t*>(raw),reinterpret_cast<std::int16_t*>(raw)+size/2);SDL_free(raw);
                if(spec.freq!=16000||spec.channels!=1||spec.format!=SDL_AUDIO_S16)throw std::runtime_error("Serve un WAV 16 kHz mono: "+rest);
                for(int i=0;i<200&&!(sent=view->speak(pcm));++i)run("tempo 50");
            }
            std::cout<<tick<<"\tdici\t"<<begun<<"ms\t"<<(sent?"inviata":"NON INVIATA")<<'\t'<<rest.substr(rest.find_last_of("/\\")+1)<<'\n';
            run("tempo 300");const auto end=SDL_GetTicks()+40000;while(view->conversing()&&SDL_GetTicks()<end)run("tempo 50");
            run("tempo 400");run("stato");
        }
        else if(command=="vale"){ // Is this order worth something right now?
            Conversation::Words words;std::istringstream list(rest);for(std::string word;std::getline(list,word,'+');)words.push_back(trim(word));
            const auto parsed=game->context().grammar().parse(words);std::cout<<tick<<"\tvale\t"<<rest<<'\t'<<game->conversation().valid(words)<<"\tcomando "<<parsed.command<<" parole "<<parsed.matched_words<<" azione "<<(parsed.command<0?-9:game->scene_objects().action_for(parsed.command))<<" automatici "<<game->scene_objects().automatic_commands()<<'\t'<<context<<'\n';
        }
        else if(command=="presto"){ // presto MS WAV: the key goes down now and stays down, the voice begins MS later.
            std::istringstream l(rest);unsigned ms=0;std::string wav;l>>ms>>wav;auto pcm=recording(wav);auto& fake=MicrophoneInput::fake;fake.on=true;
            const auto key=[&](bool down){SDL_Event e{};e.type=down?SDL_EVENT_KEY_DOWN:SDL_EVENT_KEY_UP;e.key.scancode=SDL_SCANCODE_T;e.key.key=SDLK_T;e.key.down=down;view->event(e,0);};
            const auto presses=fake.presses;fake.samples=pcm;fake.start=SDL_GetTicks()+ms;key(true);std::cout<<tick<<"\tpresto\t"<<SDL_GetTicks()<<"ms\t"<<(fake.presses!=presses?"premuto":"non ancora")<<'\n';
            for(const auto end=fake.start+pcm.size()/16;SDL_GetTicks()<end;SDL_Delay(4)){view->render();observe();}
            key(false);std::cout<<tick<<"\trilascio\t"<<SDL_GetTicks()<<"ms\t"<<context<<"\t"<<(fake.presses!=presses?"registrata":"PERSA")<<'\n';
        }
        else if(command=="viva"||command=="viva_subito"||command=="viva_una")live(rest,command!="viva_subito",command=="viva_una"); // viva_una: one press, as a person who does not try again.
        else if(command=="finche_parla"){const auto end=SDL_GetTicks()+20000;while(SDL_GetTicks()<end&&rio_line.empty()&&!game->speaking())pump(30);std::cout<<tick<<"\tparla\t"<<SDL_GetTicks()<<"ms\n";} // Until Rio begins to say something.
        else if(command=="quiete"){run("tempo 1200");const auto end=SDL_GetTicks()+std::stoul(rest)*1000;while(SDL_GetTicks()<end&&(!game->listening()||game->speaking()||view->conversing()||game->conversation().walking()))pump(50);std::cout<<tick<<(game->listening()?"\tquiete\t":"\tNON PRONTO\t")<<SDL_GetTicks()<<"ms\t"<<context<<'\n';}
        else if(command=="fotogrammi"){ // Real pace of the picture, no pause between frames.
            std::vector<double> t;const auto end=SDL_GetTicks()+std::stoul(rest)*1000;auto last=SDL_GetTicksNS();
            while(SDL_GetTicks()<end){view->render();observe();SDL_RenderPresent(renderer.get());const auto now=SDL_GetTicksNS();t.push_back(double(now-last)/1e6);last=now;}
            double sum=0;for(const auto x:t)sum+=x;std::sort(t.begin(),t.end());const auto at=[&](double q){return t[std::min(t.size()-1,std::size_t(q*double(t.size())))];};
            std::cout<<tick<<"\tfotogrammi\t"<<t.size()/(sum/1000)<<" al secondo\tms: mediana "<<at(.5)<<" 95% "<<at(.95)<<" 99% "<<at(.99)<<" peggiore "<<t.back()<<'\n';
        }
        else if(command=="attendi_ascolto"){const auto end=SDL_GetTicks()+std::stoul(rest)*1000;while(SDL_GetTicks()<end&&(!game->listening()||game->speaking()||game->conversation().walking()))run("tempo 50");std::cout<<tick<<(game->listening()?"\tpronto\t":"\tNON PRONTO\t")<<context<<'\n';}
#endif
        else throw std::runtime_error("Comando sconosciuto: "+command);
    }
};
}
// Scores the game's own recognizer on a list of recordings:
// input rows "id<TAB>vocabulary<TAB>wav", output rows "id, got, score, ms, heard".
int voice_bench(const std::string& data,const std::string& list,const std::string& output,bool free=false){
    const AssetDirectory assets(data);const std::string probe="speech/contexts/ai_001/ai_001.tsv";
    const auto files=std::make_shared<ItalianSpeechFiles>(italian_speech_files(assets.resolve("resources.tsv").parent_path(),SDL_GetBasePath(),bench_language()));
    const auto backend=make_italian_speech_backend();std::ifstream input(list);std::ofstream result(output,std::ios::binary);
    std::map<std::string,std::shared_ptr<const SpeechContextSnapshot>> contexts;std::string row;std::uint64_t id=0;
    while(std::getline(input,row)){
        std::istringstream fields(row);std::string name,context,path;std::getline(fields,name,'\t');std::getline(fields,context,'\t');std::getline(fields,path,'\t');path=trim(path);
        auto& snapshot=contexts[context];
        if(!snapshot){SpeechContextSnapshot made{1,1,context+".ctx",SpeechMode::commands,SpeechVocabulary(assets.read(probe)),std::nullopt,nullptr,{},files};
#ifdef LIFELINE_RIO
            made.free_speech=free;
#endif
            static_cast<void>(free);
snapshot=std::make_shared<const SpeechContextSnapshot>(std::move(made));backend->warm(*snapshot);}
        SDL_AudioSpec spec{};Uint8* raw=nullptr;Uint32 size=0;check(SDL_LoadWAV(path.c_str(),&spec,&raw,&size));
        backend->begin(++id,snapshot);backend->accept_audio(std::span(reinterpret_cast<const std::int16_t*>(raw),std::min<std::size_t>(size/2,160000)));SDL_free(raw);
        const auto started=SDL_GetTicksNS();backend->finish_input();const auto took=double(SDL_GetTicksNS()-started)/1e6;
        const auto answer=backend->poll_result();std::string got;for(const auto& word:answer->components)got+=(got.empty()?"":" + ")+word;
        result<<name<<'\t'<<got<<'\t'<<answer->pc_score.value_or(0)<<'\t'<<took<<'\t'<<answer->diagnostic<<'\n';
#ifdef LIFELINE_RIO
        if(free)result<<"#\t"<<name<<'\t'<<context<<'\t'<<answer->letters<<'\t'<<answer->raw_transcript<<'\t'<<(answer->accepted?"ordine":answer->near_phrase?"dubbio":"libera")<<'\t'<<(answer->near_phrase?answer->near_phrase->spoken:"")<<'\t'<<(answer->near_phrase?answer->near_phrase->points:0)<<'\n';
#endif
    }
    return 0;
}
#ifdef LIFELINE_RIO
// Rows "heard<TAB>phrase": 1 or 0 for "that order was really given", strict and
// not. Compared with prova_rio/cervello/detto.py on every transcript we have.
int spoken_bench(const std::string& list,const std::string& output){
    if(const char* n=SDL_getenv("LIFELINE_PROVA_NOMI")){std::istringstream w(n);for(std::string one;w>>one;)Room::now().names.insert(one);} // Names of another room.
    if(const char* n=SDL_getenv("LIFELINE_PROVA_DISTINTE")){std::istringstream lists(n);for(std::string one;std::getline(lists,one,'|');){std::istringstream w(one);auto& same=distinct_words().emplace_back();for(std::string x;w>>x;)same.insert(x);}}
    std::ifstream input(list,std::ios::binary);std::ofstream result(output,std::ios::binary);
    for(std::string row;std::getline(input,row);){while(!row.empty()&&row.back()=='\r')row.pop_back();const auto tab=row.find('\t');if(tab==std::string::npos)continue;
        const auto heard=row.substr(0,tab),phrase=row.substr(tab+1);result<<(bench_language()=="en"?english::spoken_as_listed(heard,phrase,true):spoken_as_listed(heard,phrase,true))<<(bench_language()=="en"?english::spoken_as_listed(heard,phrase,false):spoken_as_listed(heard,phrase,false))<<'\n';}
    return 0;
}
// Rows of English sentences: yes, bare "leave", line that speaks of leaving, plain form (app/rio_language.hpp).
int english_bench(const std::string& list,const std::string& output){
    std::ifstream input(list,std::ios::binary);std::ofstream result(output,std::ios::binary);
    for(std::string row;std::getline(input,row);){while(!row.empty()&&row.back()=='\r')row.pop_back();
        result<<english::sounds_like_yes(row)<<english::leaves_plainly(row)<<english::speaks_of_leaving(row)<<'\t'<<english::plain_text(row)<<'\n';}
    return 0;
}
#endif
// Saves every map sheet with its Italian names over a dark background.
int map_preview(const std::string& data,const std::string& output){
    Resources resources{AssetDirectory(data)};Navigator navigator(resources,[](int,int,int){});int count=0;
    navigator.preview_italian([&](const std::string& path,const AssetImage&,const AssetImage& sheet){
        SDL_Surface* image=SDL_CreateSurface(int(sheet.width),int(sheet.height),SDL_PIXELFORMAT_RGBA32);check(image);
        for(unsigned y=0;y<sheet.height;++y)for(unsigned x=0;x<sheet.width;++x){
            const auto* in=sheet.rgba.data()+(std::size_t(y)*sheet.width+x)*4;auto* out=static_cast<Uint8*>(image->pixels)+y*image->pitch+x*4;
            const float a=std::min(1.f,in[3]/128.f);for(int c=0;c<3;++c)out[c]=Uint8(in[c]*a+40*(1-a));out[3]=255;
        }
        auto name=path;for(auto& c:name)if(c=='/')c='_';
        const bool ok=SDL_SaveBMP(image,(output+"/"+name).c_str());SDL_DestroySurface(image);check(ok);++count;
    });
    std::cout<<count<<" immagini\n";return 0;
}
int main(int argc,char** argv){
    try{
        if(argc==5&&std::string(argv[1])=="--voce")return voice_bench(argv[2],argv[3],argv[4]);
        if(argc==5&&std::string(argv[1])=="--libera")return voice_bench(argv[2],argv[3],argv[4],true);
#ifdef LIFELINE_RIO
        if(argc==4&&std::string(argv[1])=="--detto")return spoken_bench(argv[2],argv[3]);
        if(argc==4&&std::string(argv[1])=="--inglese")return english_bench(argv[2],argv[3]);
#endif
        if(argc==4&&std::string(argv[1])=="--mappe")return map_preview(argv[2],argv[3]);
        if(argc<5){std::cerr<<"prova dati uscita ingresso copione [seme] [lingua]\n";return 2;}
        const bool disk=SDL_getenv("LIFELINE_PROVA_MICROFONO")!=nullptr,audio=disk||SDL_getenv("LIFELINE_PROVA_VOCE")!=nullptr;
        SDL_SetHint(SDL_HINT_AUDIO_DRIVER,disk?"disk":"dummy");check(SDL_Init(SDL_INIT_VIDEO));
        select_renderer_backend(SDL_getenv("LIFELINE_PROVA_SENZA_SCHEDA")?"software":"d3d12");
        app_config().text_language=argc>6&&std::string(argv[6])=="inglese"?TextLanguage::english:TextLanguage::italian;
        if(app_config().text_language==TextLanguage::italian)app_config().command_language=CommandLanguage::italian;
        app_config().width=1280;app_config().height=896;
        if(const char* size=SDL_getenv("LIFELINE_PROVA_MISURA"))SDL_sscanf(size,"%dx%d",&app_config().width,&app_config().height); // 1920x1080
#ifdef LIFELINE_RIO
        app_config().rio_libera=SDL_getenv("LIFELINE_PROVA_RIO")!=nullptr;
#endif
        Player player(argv[1],argv[2],argv[3],argc>5?unsigned(std::stoul(argv[5])):1u,audio);
        std::ifstream file(argv[4]);std::istream& script=std::string(argv[4])=="-"?static_cast<std::istream&>(std::cin):file;std::string row;
        while(std::getline(script,row)){row=trim(row);if(row.empty()||row.front()=='#')continue;
            try{player.run(row);}catch(const std::exception& error){if(!player.recover(error.what()))throw;}
            std::cout<<std::flush;}
        std::cout<<"FINE\t"<<player.tick<<" passi\tbattute senza testo: "<<player.missing.size();for(const auto id:player.missing)std::cout<<' '<<id;std::cout<<'\n';
        return 0;
    }catch(const std::exception& error){std::cout<<std::flush;std::cerr<<"ERRORE: "<<error.what()<<'\n';return 1;}
}
