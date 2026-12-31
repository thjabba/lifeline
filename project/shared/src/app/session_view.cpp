#include "app/session_view.hpp"
#include "app/config.hpp"
#include "app/settings_overlay.hpp"
#include "game/session.hpp"
#include "ui/script_display.hpp"
#include "ui/presentation_display.hpp"
#include "ui/pause_display.hpp"
#include "ui/title_exit.hpp"
#include "ui/hud.hpp"
#include "ui/scene_viewport.hpp"
#include "ui/world_overlay.hpp"
#include "ui/geometry_batch.hpp"
#include "ui/font.hpp"
#include "ui/subtitles.hpp"
#include "ui/italian_text.hpp"
#include "app/rio_language.hpp"
#include "platform/microphone.hpp"
#include "speech/recognizer.hpp"
#include "speech/task.hpp"
#include "speech/italian_backend.hpp"
#include "app/rio_libera.hpp"
#include "app/usable.hpp"
#include "platform/script_pad.hpp"
#include "platform/menu_input.hpp"
#include "platform/movie_skip.hpp"
#include "ui/movie_skip_display.hpp"
#include <fstream>
#include <iostream>
namespace lifeline {
namespace {
void checked(bool ok){if(!ok)throw std::runtime_error(std::string("Session display: ")+SDL_GetError());}
using Texture=std::unique_ptr<SDL_Texture,decltype(&SDL_DestroyTexture)>;
}
struct SessionView::Impl {
    SDL_Renderer* renderer;
    AssetDirectory assets;
    GameHud hud;
    bool silent=false,focused=true;
    std::unique_ptr<GameSession> session;std::unique_ptr<Diary> diary;
    std::unique_ptr<ScriptInterfaceDisplay> script_interface;
    std::unique_ptr<PresentationDisplay> presentation;
    std::unique_ptr<PauseDisplay> pause_display;
    std::unique_ptr<SettingsOverlay> settings;
    std::unique_ptr<TitleExit> title_exit;
    bool title_input_owned=false;
    bool title_start_reported=false;
    ScriptPad pad;
    std::shared_ptr<MovieSkipHold> movie_skip=std::make_shared<MovieSkipHold>();
    std::unique_ptr<MovieSkipDisplay> movie_skip_display;
    bool movie_confirm_event=false;
    std::uint64_t seen_movie=0;
    bool movie_owned_input=false;
    MicrophoneInput microphone;
    std::uint64_t speech_utterance=0;
    RioLibera rio;
    Usable usable;BindingState names_keys; // The names of what can be used here, and the goal in the pause.
    bool uncounted_attempt=false; // A press whose sentence may turn out to be conversation.
    // A free sentence survives a change of view inside the room: Rio arriving
    // at the table must not throw away what the player is saying meanwhile.
    bool free_utterance=false;Uint64 free_since=0;
    std::optional<SpeechResult> late_sentence;Uint64 late_since=0;
    // Said while the game was not listening: a recorded line, a move between two
    // views. It is taken down all the same, shown, and given to the brain as soon
    // as Rio listens again, never straight to the game. Late, it may no longer be
    // wanted: see watch_held().
    struct Held {bool on=false;std::uint64_t id=0;Uint64 since=0,listening=0;int scene=0;std::string shown;} held;
    // Rio's last words had a question: a short answer is then judged by its sound.
    struct Question {bool open=false,leaving=false;std::string shown;} question;
    Texture scene_texture{nullptr,SDL_DestroyTexture};
    AssetImage scene_frame{};
    unsigned scene_width=640,scene_height=448;
    unsigned presentation_width=0,presentation_height=0;
    std::unique_ptr<SpeechTask> speech_task;
    unsigned speech_revision=0,room_ticks=0;
    std::uint64_t speech_generation=0;
    CommandLanguage command_language=CommandLanguage::english;
    std::optional<JapaneseCommandCatalog> japanese_commands;
    std::shared_ptr<const ItalianSpeechFiles> italian_speech; // Or English ones, with the free Rio.
    std::string speech_language; // Of the lists in use: "it", "en", empty for the original engine.
    std::string listens_in()const{return app_config().command_language==CommandLanguage::italian?"it":!silent&&rio_language()=="en"?"en":"";}
    std::optional<Bytes> speech_normalization,speech_fallback,japanese_acoustics;
    SpeechTargetScope speech_target_scope;
    Uint64 room_started=0;
    struct Overlay {
        FlashMovie movie;FlashPlayer player;
        std::map<unsigned,Texture> textures;
        std::optional<unsigned> japanese_font;
        Overlay(const AssetDirectory& assets,const std::string& path,SDL_Renderer* renderer,const Font* font=nullptr):movie(assets.read(path),path),player(movie){
            if(font)japanese_font=font->add_to(movie);
            for(const auto& [id,image]:movie.textures){Texture t(SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,int(image.width),int(image.height)),SDL_DestroyTexture);checked(bool(t));checked(SDL_UpdateTexture(t.get(),nullptr,image.rgba.data(),int(image.width*4)));checked(SDL_SetTextureBlendMode(t.get(),SDL_BLENDMODE_BLEND));textures.emplace(id,std::move(t));}
        }
        void draw(SDL_Renderer* renderer,float x,float y)const{
            WorldOverlayViewport viewport(renderer);
            GeometryBatch geometry(renderer);for(const auto& batch:player.compose())geometry.append(batch.textured?textures.at(batch.texture).get():nullptr,batch,[&](const FlashVertex& v){return viewport.point(v.x+x,v.y+y);});geometry.flush();
        }
    };
    std::unique_ptr<Overlay> panel_label,panel_description;
    std::optional<Font> analysis_font;
    std::unique_ptr<Subtitles> subtitles;
    std::map<std::string,std::unique_ptr<Overlay>> analysis_markers;
    Interaction::View panel_view=Interaction::View::closed;
    TextLanguage panel_language=TextLanguage::english;
    std::uint64_t flash_generation=0,panel_revision=0;
    Impl(const AssetDirectory& a,SDL_Renderer* r,bool quiet,bool load_game,bool title,std::unique_ptr<GameSession> game={}):renderer(r),assets(a),hud(a,r),silent(quiet){
        if(!silent)checked(SDL_InitSubSystem(SDL_INIT_AUDIO));
        session=game?std::move(game):std::make_unique<GameSession>(assets,silent,
            title?GameSession::Entry::title:load_game?GameSession::Entry::load:GameSession::Entry::tutorial,
            user_config_path().parent_path(),std::nullopt,nullptr,app_config().voice_language);
        diary=std::make_unique<Diary>(*session);
        session->voice_language(app_config().voice_language);
        session->text_language(app_config().text_language);
        load_italian_texts(assets);find_english_rio(assets);
        scene_texture.reset(SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STREAMING,640,448));checked(bool(scene_texture));
        room_started=SDL_GetTicks();
    }
    // The subtitles of the language of the texts; read again when it changes.
    Subtitles& lines(){
        const std::string language=shown_text("it","en");
        if(!subtitles||subtitles->language()!=language)subtitles=std::make_unique<Subtitles>(assets,language);
        return *subtitles;
    }
    void heard(const std::string& text,bool understood){
        lines().heard(text,understood);
    }
    void confirm(){
      if(movie_confirm_event||(session->fullscreen_movie_visible()&&!session->pause().active()&&!settings)){movie_confirm_event=false;return;}
      if(settings)return; // The panel's fixed menu navigation owns this release.
      if(pad.take_script_confirmation())return;
      if(session->confirm()){
        if(!session->storage_menu()&&!session->frontend_menu())pad.consume(0x4000);
        microphone.cancel();if(speech_task)speech_task->cancel();sync_panel();
    }}
      void sync_panel(){
        if(!session)return;
        if(flash_generation!=session->flash_generation()){
            hud.microphone_assets(false);
            panel_label.reset();panel_description.reset();analysis_markers.clear();panel_view=Interaction::View::closed;
            flash_generation=session->flash_generation();
        }
        hud.microphone_assets(session->microphone_assets());
        const auto& interaction=session->interaction();
        if(interaction.view()==Interaction::View::closed){
            // The original analysis close/group teardown releases marker CFs.
            analysis_markers.clear();panel_view=interaction.view();return;
        }
          const auto& analysis=session->analysis_assets();
          const auto language=app_config().text_language;
          const auto& record=*interaction.active();
          const bool japanese=language==TextLanguage::japanese&&record.japanese;
          const auto regional_label=analysis.label_path(japanese),regional_description=analysis.description_path(japanese);
          const auto label=regional_label?*regional_label:analysis.label_path();
          const auto description=regional_description?*regional_description:analysis.description_path();
          if(japanese&&(!regional_label||!regional_description)&&!analysis_font&&Font::installed(assets)){
              analysis_font.emplace(assets);
              panel_label.reset();
          }
          if(!panel_label || panel_label->movie.name!=label || panel_description->movie.name!=description){
              const auto* font=analysis_font?&*analysis_font:nullptr;
              panel_label=std::make_unique<Overlay>(assets,label,renderer,regional_label?nullptr:font);
              panel_description=std::make_unique<Overlay>(assets,description,renderer,regional_description?nullptr:font);
              panel_view=Interaction::View::closed;
        }
          const bool new_selection=panel_view!=interaction.view()||panel_revision!=interaction.revision();
          if(new_selection){
            panel_label->player.seek(0);panel_description->player.seek(0);
          }
          if(new_selection||panel_language!=language){
            const bool japanese_label=japanese&&(regional_label||panel_label->japanese_font);
            const bool japanese_description=japanese&&(regional_description||panel_description->japanese_font);
            panel_label->player.set_text("text_N02",japanese_label?record.japanese->label:record.label,26,26,
                {.02734375f,.796875f,.796875f,.5f},FlashTextAlignment::left,japanese_label?panel_label->japanese_font:std::nullopt);
            // 147750..147794 sets the text and dimensions without a tint;
            // retain the CF text service's white default and inline colors.
            panel_description->player.set_text("text_02",japanese_description?record.japanese->description:record.description,26,26,
                {1,1,1,1},FlashTextAlignment::left,japanese_description?panel_description->japanese_font:std::nullopt);
        }
          // The authored off-panel hotspot expands tw_013's description.
          if(new_selection)panel_description->player.pointer(455.f,5.f,false);
          panel_language=language;
          panel_view=interaction.view();
          panel_revision=interaction.revision();
    }
    bool keep_free_utterance()const{
        return free_utterance&&SDL_GetTicks()-free_since<40000&&rio.here(*session)&&
            !session->combat_panel().active();
    }
    bool can_hold()const{
        return rio_enabled()&&!session->listening()&&!session->pause().active()&&!session->fullscreen_movie_visible()&&!session->tutorial_message()&&
            !session->frontend_menu()&&!session->storage_menu()&&!session->map_active()&&rio.within(*session);
    }
    // To the sentence before: that answer comes first.
    bool answering()const{return rio.waiting()||session->conversation().phase()!=Conversation::Phase::idle;}
    void throw_held(const char* why){
        std::cout<<"Speech held, thrown away: "<<why<<'\n';
        if(late_sentence)late_sentence.reset();
        else{microphone.cancel();microphone.discard_events();speech_utterance=0;free_utterance=false;if(speech_task)speech_task->cancel();}
        held={};
    }
    // Every update: a long line is shown in pieces, the question may be in any of them.
    void watch_question(){
        const auto* line=session->conversation().subtitle();if(!line){question.shown.clear();return;}if(*line==question.shown)return;
        question.shown=*line;
        const bool asks=line->find('?')!=std::string::npos,leaves=line->find("Esco")!=std::string::npos||line->find(" esco")!=std::string::npos||line->find(" esca")!=std::string::npos||line->find("uscire")!=std::string::npos;
        const bool going=rio_language()=="en"?english::speaks_of_leaving(*line):leaves;
        if(asks){question.open=true;question.leaving=going;}else if(going&&question.open)question.leaving=true;
    }
    // "C." after "Lo apro?" is a yes, "Eh si" may be "esci": the recognizer has
    // compared the sound with a few words and says so in its diagnostic. "Si'?" is
    // a yes to ask again. After "Esco?" both "eh si'" and "esci" mean yes.
    void short_answer(SpeechResult& result)const{
        static const std::string mark=" | answer: ";const auto at=result.diagnostic.rfind(mark);
        // In a guided dialogue it is the game that asks, and Rio waits for nothing.
        const bool asked=rio.asked()||(question.open&&session->conversation().guided());
        if(!asked||!result.free_speech||!result.error.empty()||at==std::string::npos)return;
        auto answer=result.diagnostic.substr(at+mark.size());answer.resize(std::min(answer.size(),answer.find(" | ")));
        if(answer=="Esci?"){if(question.leaving)return;answer="S\xc3\xac?";}
        // A clear "no" stops nothing but her question: it may be a little less sure.
        if(answer=="No.")result.letters=std::max(result.letters,.70);
        if(answer==result.raw_transcript)return;
        std::cout<<"Speech short answer: "<<result.raw_transcript<<" -> "<<answer<<'\n';result.raw_transcript=std::move(answer);
    }
    // Every update: what makes an old sentence worthless. A fight, a timed action and a
    // guided dialogue are contexts that the room does not have.
    void watch_held(){
        if(!held.on)return;
        const auto now=SDL_GetTicks();const auto* line=session->conversation().subtitle();
        if(session->combat_panel().active()||!rio.here(*session)||session->scene_number()!=held.scene)return throw_held("something else has begun");
        if(session->pause().active()||session->fullscreen_movie_visible())return throw_held("a pause or a film");
        // Said before the question, it cannot be the answer.
        if(line&&*line!=held.shown&&line->find('?')!=std::string::npos)return throw_held("Rio has asked something since");
        if(now-held.since>=40000||(!late_sentence&&!free_utterance))return throw_held(now-held.since>=40000?"too old":"not recorded");
        if(!late_sentence||!session->listening()||answering())held.listening=0;
        else if(!held.listening)held.listening=now;
        else if(now-held.listening>10000)throw_held("Rio has been listening for ten seconds");
    }
    void count_attempt(){if(uncounted_attempt){uncounted_attempt=false;session->speech_attempt();}}
    bool rio_enabled()const{
        return !silent&&!rio_language().empty();
    }
    bool speech_configuration_current() const {
        return session&&speech_task&&speech_revision==session->context().revision()&&command_language==app_config().command_language&&speech_language==listens_in()&&
            (speech_language.empty()||!italian_speech||italian_speech->room==rio.lists()); // The room has just been switched on or off.
    }
    void prepare_speech(){
        if(!session || silent)return;
        const auto& context=session->context();
        if(!context.ready())return;
        if(!speech_configuration_current()){
            if(keep_free_utterance())return;
            free_utterance=false;
            microphone.cancel();microphone.discard_events();if(speech_task)speech_task->cancel();
            if(!speech_normalization)speech_normalization=assets.read("speech/engine/normalization.bin");
            command_language=app_config().command_language;speech_language=listens_in();
            auto vocabulary=context.vocabulary();
            std::shared_ptr<const SpeechRecognizer> engine;
            if(command_language==CommandLanguage::japanese&&!context.authored_japanese()){
                try{
                    if(!japanese_commands)japanese_commands.emplace(assets);
                    if(const auto* pair=japanese_commands->find(context.installed_paths())){
                        if(!japanese_acoustics)japanese_acoustics=assets.read(japanese_command_acoustics);
                        const auto model=assets.read(pair->model);
                        auto translated=SpeechVocabulary(assets.read(pair->vocabulary));
                        auto japanese_engine=std::make_shared<SpeechRecognizer>(*japanese_acoustics,model,*speech_normalization,context.acceptance_threshold());
                        if(japanese_engine->word_count()!=translated.words().size())
                            throw std::runtime_error("Japanese context and vocabulary do not match");
                        engine=std::move(japanese_engine);
                        vocabulary=std::move(translated);
                    }
                }catch(const std::exception& error){std::cout<<"Japanese commands unavailable: "<<error.what()<<'\n';}
                std::cout<<"Command language: "<<(engine?"Japanese":"English (fallback)")<<" | "<<context.name()<<'\n';
            }
            std::shared_ptr<const ItalianSpeechFiles> italian;
            if(!speech_language.empty()){
                if(!italian_speech||italian_speech->language!=speech_language||italian_speech->scene!=session->scene_number()||italian_speech->room!=rio.lists()){
                    const auto* base=SDL_GetBasePath();const std::string text(base?base:"");
                    auto files=italian_speech_files(assets.resolve("resources.tsv").parent_path(),std::filesystem::path(std::u8string(text.begin(),text.end())),speech_language);
                    files.scene=session->scene_number();files.room=rio.lists();italian_speech=std::make_shared<ItalianSpeechFiles>(std::move(files));
                }
                if(italian_speech->covers(context.name()))italian=italian_speech;
                std::cout<<"Command language: "<<(speech_language=="en"?(italian?"English, free Rio":"English (original engine)"):italian?"Italian":"English (no Italian list yet)")<<" | "<<context.name()<<'\n';
            }
            if(!engine&&!italian){
                const auto* acoustics=context.acoustics();
                if(!acoustics){if(!speech_fallback)speech_fallback=assets.read("speech/engine/acoustics.bin");acoustics=&*speech_fallback;}
                engine=std::make_shared<SpeechRecognizer>(*acoustics,context.model(),*speech_normalization,context.acceptance_threshold());
            }
            ++speech_generation;
            if(speech_task)speech_task->configure_context(std::move(vocabulary),SpeechMode::commands,std::move(engine),context.grammar(),speech_generation,1,context.name(),italian);
            else speech_task=std::make_unique<SpeechTask>(std::move(vocabulary),SpeechMode::commands,std::move(engine),context.grammar(),speech_backend_configuration(),speech_generation,1,context.name(),italian);
            speech_revision=context.revision();speech_target_scope={};
        }
        const bool free=rio.within(*session)&&!speech_language.empty()&&italian_speech&&italian_speech->covers(context.name());
        const auto* guided=session->conversation().guided();speech_task->configure_free_speech(free,free&&guided&&guided->kind=='D');microphone.longest_capture(free?400000:160000);
        auto scope=battle_speech_target_scope(session->combat_targets(),session->combat_panel().active());
        if(!(scope==speech_target_scope)){
            // HUD hide/reveal and target updates must not cut off a held
            // utterance. The task retains its capture-time snapshot; this
            // scope is used by the next utterance.
            speech_task->configure_target_scope(scope);
            speech_target_scope=std::move(scope);
        }
    }
    void direction(int direction){
        const auto& control=session->control_panel();
        if((!control.active()||control.type()<=3)&&session->panel_direction(direction)){
            constexpr std::array<std::uint16_t,4> masks{0x10,0x40,0x80,0x20};
            pad.consume(masks[unsigned(direction)]);
        }
        sync_panel();
    }
    // F8 stops the game and opens a box: what the player writes about the moment
    // goes into the log. While it is open no key or button reaches the game.
    std::optional<std::string> writing;
    SDL_JoystickID input_pad=0;
    bool note_event(const SDL_Event& e){
        const bool key=e.type==SDL_EVENT_KEY_DOWN;const auto scan=key?e.key.scancode:SDL_SCANCODE_UNKNOWN;
        if(!writing){
            if(scan!=SDL_SCANCODE_F8||e.key.repeat||!session)return false;
            usable.clear();names_keys.reset();rio.mark(*session);writing.emplace();microphone.cancel();pad=ScriptPad{};session->hold_sounds(true);
            if(auto* window=SDL_GetRenderWindow(renderer))SDL_StartTextInput(window);
            return true;
        }
        if(e.type==SDL_EVENT_TEXT_INPUT){if(e.text.text&&writing->size()<600)*writing+=e.text.text;}
        else if(scan==SDL_SCANCODE_BACKSPACE){while(!writing->empty()){const auto last=static_cast<unsigned char>(writing->back());writing->pop_back();if((last&0xc0)!=0x80)break;}}
        else if(key&&!e.key.repeat&&(scan==SDL_SCANCODE_RETURN||scan==SDL_SCANCODE_KP_ENTER||scan==SDL_SCANCODE_ESCAPE)){
            rio.remark(scan==SDL_SCANCODE_ESCAPE?"(annullata)":*writing);writing.reset();
            if(auto* window=SDL_GetRenderWindow(renderer))SDL_StopTextInput(window);
            pad=ScriptPad{};session->hold_sounds(false);room_started=SDL_GetTicks();room_ticks=0;
        }
        else if(e.type==SDL_EVENT_WINDOW_FOCUS_LOST)focused=false;
        else if(e.type==SDL_EVENT_WINDOW_FOCUS_GAINED)focused=true;
        else return e.type!=SDL_EVENT_GAMEPAD_ADDED&&e.type!=SDL_EVENT_GAMEPAD_REMOVED;
        return true;
    }
    void event(const SDL_Event& e,SDL_JoystickID selected,bool native_directions=true) {
        audio_device_event(e);input_pad=selected;
        observe_prompt_input(e,selected);
        for(const auto edge:names_keys.event(e,selected))if(edge.action==InputAction::names&&!settings)usable.key(edge.down,*session);
        if(e.type==SDL_EVENT_WINDOW_FOCUS_LOST)usable.release();
        if(e.type==SDL_EVENT_WINDOW_FOCUS_LOST)focused=false;
        if(e.type==SDL_EVENT_WINDOW_FOCUS_GAINED)focused=true;
        sync_movie_skip(SDL_GetTicks());
        movie_confirm_event=movie_skip->event(e,selected,SDL_GetTicks());
        if(movie_confirm_event)return;
        if(settings){if(e.type==SDL_EVENT_WINDOW_FOCUS_LOST)focused=false;if(e.type==SDL_EVENT_WINDOW_FOCUS_GAINED)focused=true;settings->event(e);return;}
        if(title_exit&&title_exit->owns_input())return;
        const bool menu=session->frontend_menu()||session->storage_menu()||session->inventory_panel().active()||session->keyword_panel().active()||session->map_active()||session->control_panel().active()||session->interaction().view()!=Interaction::View::closed;
        const auto confirm=!session->pause().active()&&!menu&&session->tutorial_message()?std::uint16_t(0x8000):ScriptPad::confirmation(session->requested_buttons(),menu||session->listening(),session->pause().active());
        pad.event(e,selected,session->pause().active()||menu?0x2000:8,confirm,session->title_start_page());
        // MenuInput confirms on release. Consume Cross at key-down too, so
        // holding Enter cannot first send the script's action 5 (Cancel).
        // Storage owns its pad mapping and must still receive confirmation.
        if(!session->storage_menu()&&!session->frontend_menu())pad.consume(0x4000);
        // MenuInput combines sources and opposing directions. A suppressed
        // native move must still consume its physical script-pad copy.
        if(!native_directions&&session->native_panel_navigation())pad.consume(0xf0);
        {
            if(session){
                const int direction=pad.direction_edge();
                if(direction>=0){
                    // Exactly one owner receives a physical direction. Native
                    // inspection selection consumes its queued pad copy;
                    // keypad/choice, item, map and authored room menus return
                    // false and retain that copy for their script worker.
                    if(native_directions)this->direction(direction);
                    return;
                }
            }
            if(silent)return;
            if(e.type==SDL_EVENT_WINDOW_FOCUS_GAINED)focused=true;
            if(e.type==SDL_EVENT_WINDOW_FOCUS_LOST){focused=false;microphone.cancel();if(speech_task)speech_task->cancel();return;}
            if(focused && session){
                const bool hold=can_hold(),can_start=(session->listening()||hold)&&speech_configuration_current()&&speech_task->ready()&&!speech_task->busy();
                const bool recording=microphone.recording();microphone.event(e,selected,can_start);
                if(!recording && microphone.recording())utterance_begun(hold);
            }
            return;
        }
    }
    void utterance_begun(bool hold){
        count_attempt();
        free_utterance=rio.within(*session);free_since=SDL_GetTicks();
        held={};
        if(hold){
            const auto* line=session->conversation().subtitle();late_sentence.reset();
            held={true,0,free_since,0,session->scene_number(),line?*line:std::string{}};
        }
        if(free_utterance){uncounted_attempt=!hold;rio.pressed(*session);}else session->speech_attempt();
    }
    void sync_movie_skip(Uint64 now){
        const auto generation=session->fullscreen_movie_generation();
        const bool owns=session->fullscreen_movie_visible()&&!settings&&!session->pause().active();
        if(generation&&(generation!=seen_movie||(!movie_owned_input&&owns)))pad.suppress_confirmation();
        seen_movie=generation;movie_owned_input=generation&&owns;
        movie_skip->movie(generation,owns&&focused&&session->fullscreen_movie_skippable(),now,owns);
    }
    void sync_title_menu(){
        const bool start_ready=session->title_start_page();
        if(start_ready&&!title_start_reported)std::cout<<"Title input ready\n"<<std::flush;
        title_start_reported=start_ready;
        const bool visible=session->title_menu_visible();
        if(visible&&!title_exit)title_exit=std::make_unique<TitleExit>(assets,renderer);
        if(!title_exit){session->title_exit_selection(false);return;}
        title_exit->active(visible,session->title_initial_selection());
        if(title_exit->owns_input()){
            if(title_exit->back_requested()){if(session->title_menu_back())title_exit->committed();}
            else if(const auto choice=title_exit->original_request()){
                if(session->select_title_menu(*choice,true))title_exit->committed();
            }else if(!title_exit->committing())session->select_title_menu(title_exit->selection(),false,title_exit->dialog_open());
        }
        session->title_exit_selection(title_exit->quit_selected());
    }
    std::string status()const {
        const auto confirm=input_prompt(InputAction::confirm),back=input_prompt(InputAction::back),speak=input_prompt(InputAction::speak),navigate=navigation_prompt();
        if(settings)return "Settings | Arrows / Wheel: select | Enter: set | Escape: back";
        if(session->pause().active())return "Paused | "+navigate+": select | "+confirm+": confirm | "+back+": back / resume";
        if(session->storage_menu())return "Save / Load | "+navigate+": select | "+confirm+": confirm | "+back+": back";
        if(session->title_start_page())return "Press any button";
        if(session->tutorial_message())return "Tutorial | "+confirm+": continue | "+input_prompt(InputAction::pause)+": pause";
        if(session->frontend_menu())return "Main menu | "+navigate+": select | "+confirm+": confirm | "+back+": back";
        if(session->voice_panel_active()&&session->listening())return speech_task&&speech_task->busy()?"Recognizing...":"Voice Suite | Hold "+speak+": speak, then release";
        if(session->requested_buttons()&8)return "Press "+confirm+" to continue";
        if(session->inventory_panel().active())return "Items | "+input_prompt(InputAction::items)+": close | "+navigate+": select | "+back+": back";
        if(session->keyword_panel().active())return "Keywords | "+input_prompt(InputAction::keywords)+": close | "+navigate+": select | "+back+": back";
        if(session->map_active())return "Map | "+input_prompt(InputAction::map)+": close | "+back+": back | Hold "+speak+": speak";
        if(session->control_panel().active())return "Control panel | "+navigate+": select | "+confirm+": confirm | "+back+": back";
        if(session->interaction().view()!=Interaction::View::closed)return "Inspection | "+confirm+": operate | "+back+": back";
        if(speech_task&&speech_task->busy())return "Recognizing...";
        return session->listening()?"Hold "+speak+": speak, then release":confirm+": continue / confirm | "+input_prompt(InputAction::pause)+": pause";
    }
    void render() {
        if(session){
            sync_title_menu();
            sync_movie_skip(SDL_GetTicks());
            if(movie_skip->take_skip(SDL_GetTicks()))session->skip_fullscreen_movie(session->fullscreen_movie_generation());
            if(settings)settings->update();
            italian_texts(app_config().text_language==TextLanguage::italian);
            const bool resume=settings&&settings->closed();
            if(!settings||resume)session->voice_language(app_config().voice_language);
            session->text_language(app_config().text_language);
            if(resume){
                session->finish_settings();settings.reset();pad=ScriptPad{};room_started=SDL_GetTicks();room_ticks=0;
                std::cout<<"In-game Settings closed; gameplay resumed\n";
            }
            // Treat long loading/suspend time as a paused clock. Keep game
            // updates sequential, with at most eight ticks of catch-up debt.
            const auto now=SDL_GetTicks(),max_elapsed=(Uint64(room_ticks)+8)*1000/60;
            if(now-room_started>max_elapsed)room_started=now-max_elapsed;
            const auto target=std::min<Uint64>((now-room_started)*60/1000,Uint64(room_ticks)+4);
            session->player_talking(microphone.recording()||(speech_task&&speech_task->busy()));
            while(!writing&&room_ticks<target){
                hud.health(session->player_health());
                if(!session->pause().active())hud.advance();
                if(session){
                    session->microphone_state(microphone.device_state());
                    if(session->control_panel().active()&&session->control_panel().type()==5&&!silent){microphone.prepare();microphone.update();}
                    session->control_panel().microphone_sample(microphone.meter_sample());
                    const bool was_paused=session->pause().active();
                    const auto input=pad.sample_state();session->buttons(input.buttons,input.pause);session->microphone_sample(microphone.meter_sample());session->advance();
                    sync_title_menu();
                    sync_movie_skip(SDL_GetTicks());
                    if(!was_paused&&session->pause().active()){microphone.cancel();if(speech_task)speech_task->cancel();}
                    if(speech_task&&!speech_configuration_current()&&!keep_free_utterance()){
                        free_utterance=false;
                        microphone.cancel();microphone.discard_events();speech_task->cancel();
                    }
                    watch_held();watch_question();
                    sync_panel();
                }
                if(panel_view!=Interaction::View::closed&&!session->pause().active()){
                    panel_label->player.advance();panel_description->player.advance();
                    for(auto& [path,overlay]:analysis_markers)overlay->player.advance();
                }
                ++room_ticks;
            }
            if(!writing&&!session->pause().active())prepare_speech();
            if(!writing)rio.update(*session,*diary,rio_enabled(),italian_speech.get(),microphone.recording(),held.on||late_sentence||(speech_task&&speech_task->busy()));
            if(session->pause().settings_requested()&&!settings){settings=std::make_unique<SettingsOverlay>(assets,renderer);pad=ScriptPad{};std::cout<<"Opened in-game Settings over the full scene\n";}
            bool backdrop=false;
            for(unsigned slot=0;slot<12;++slot)if(const auto* panel=session->interface().instance(slot);panel&&panel->state!=3&&panel->projection==2&&panel->draw_order<4)backdrop=true;
            int drawable_width=0,drawable_height=0;
            checked(SDL_GetRenderOutputSize(renderer,&drawable_width,&drawable_height));
            if(drawable_width>0&&drawable_height>0){const auto size=scene_resolution(app_config(),unsigned(drawable_width),unsigned(drawable_height));set_scene_drawable_size(size.first,size.second);}
            session->render_into(scene_frame,backdrop&&session->interface().enabled(),true);const auto& picture=scene_frame;
            if(picture.width!=scene_width||picture.height!=scene_height){
                scene_texture.reset(SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STREAMING,int(picture.width),int(picture.height)));checked(bool(scene_texture));
                scene_width=picture.width;scene_height=picture.height;
            }
            const auto [output_width,output_height]=presentation_resolution(app_config(),unsigned(std::max(1,drawable_width)),unsigned(std::max(1,drawable_height)));
            if(!presentation||presentation_width!=output_width||presentation_height!=output_height){presentation=std::make_unique<PresentationDisplay>(renderer,output_width,output_height);presentation_width=output_width;presentation_height=output_height;}
            presentation->begin();
            checked(SDL_UpdateTexture(scene_texture.get(),nullptr,picture.rgba.data(),int(picture.width*4)));
            checked(SDL_SetRenderLogicalPresentation(renderer,640,448,SDL_LOGICAL_PRESENTATION_LETTERBOX));
            checked(SDL_SetRenderDrawColor(renderer,0,0,0,255));checked(SDL_RenderClear(renderer));
            if(!script_interface)script_interface=std::make_unique<ScriptInterfaceDisplay>(renderer,session->interface());
            script_interface->render(ScriptInterfaceDisplay::Layer::background);
            // The software scene stores premultiplied RGB, including translucent
            // surfaces. Composite it over CF bands preceding scene band four.
            checked(SDL_SetTextureBlendMode(scene_texture.get(),SDL_BLENDMODE_BLEND_PREMULTIPLIED));
            const float scene_scale=settings?1.f:std::min(session->inventory_panel().scene_scale(),session->keyword_panel().scene_scale());
            checked(SDL_SetRenderLogicalPresentation(renderer,int(output_width),int(output_height),SDL_LOGICAL_PRESENTATION_DISABLED));
            const auto source_viewport=menu_scene_viewport(picture.width,picture.height,scene_scale);
            const auto output_viewport=menu_scene_viewport(output_width,output_height,scene_scale);
            const SDL_FRect source_rect{source_viewport.source.x,source_viewport.source.y,source_viewport.source.w,source_viewport.source.h};
            const SDL_FRect scene_rect{output_viewport.destination.x,output_viewport.destination.y,output_viewport.destination.w,output_viewport.destination.h};
            checked(SDL_RenderTexture(renderer,scene_texture.get(),&source_rect,&scene_rect));
            // Retain the existing 640x448 HUD layout, independently of the
            // expanded 3D framebuffer. HUD redesign is deliberately separate.
            checked(SDL_SetRenderLogicalPresentation(renderer,640,448,SDL_LOGICAL_PRESENTATION_LETTERBOX));
            {
                if(!script_interface)script_interface=std::make_unique<ScriptInterfaceDisplay>(renderer,session->interface());
                script_interface->render_effects(session->live_effects());
                script_interface->render_combat(session->combat_panel(),session->camera());
                script_interface->render(ScriptInterfaceDisplay::Layer::foreground);
                if(title_exit)title_exit->render(app_config().text_language);
                const bool ready=focused && session && (session->listening()||can_hold()) && speech_configuration_current() && speech_task->ready() && !speech_task->busy();
                microphone.keep_before_press(italian_texts_enabled()||speech_language=="en"?4000:1280);
                if(ready)microphone.prepare();
                if(ready&&session->listening()&&!writing&&!session->pause().active()&&microphone.begin_refused(input_pad))utterance_begun(false);
                // A hit or dialogue can disable listening between press and
                // release. Drain the device and finish the release tail even
                // then, instead of extending one utterance across the stun.
                microphone.update();
                while(auto event=microphone.take_event()){
                    if(!speech_task)continue;
                    switch(event->type){
                    case MicrophoneUtteranceEvent::Type::begin:
                        held.id=speech_task->begin();speech_utterance=held.id?event->utterance:0;
                        free_utterance=speech_utterance&&(free_utterance||rio.within(*session));free_since=SDL_GetTicks();late_sentence.reset();
                        if(speech_utterance&&!event->samples.empty())speech_task->accept_audio(event->samples);
                        break;
                    case MicrophoneUtteranceEvent::Type::audio: if(event->utterance==speech_utterance)speech_task->accept_audio(event->samples);break;
                    case MicrophoneUtteranceEvent::Type::end: if(event->utterance==speech_utterance)speech_task->finish_input();break;
                    case MicrophoneUtteranceEvent::Type::cancel: speech_utterance=0;free_utterance=false;speech_task->cancel();count_attempt();rio.unheard(*session);break;
                    }
                }
                // Legacy callers can still consume a whole capture; the game
                // now uses ordered events, so discard its compatibility copy.
                microphone.take_capture();
                if(speech_task&&!session->pause().active())while(auto result=speech_task->take()){
                    if(held.on&&result->utterance_id==held.id){
                        free_utterance=false;
                        const bool said=result->error.empty()&&result->rejection!=SpeechRejection::silence,clear=said&&(result->accepted||result->letters>=.70);
                        std::cout<<"Speech held: "<<(clear?"":"not understood: ")<<result->raw_transcript<<result->error<<" | "<<session->context().name()<<'\n';
                        if(said)heard(result->raw_transcript,clear);
                        if(clear){late_since=SDL_GetTicks();late_sentence=std::move(result);}else held={};
                        continue;
                    }
                    short_answer(*result);
                    if(rio.doubtful(*session,*result)){
                        std::cout<<"Speech doubtful: "<<result->raw_transcript<<" | "<<result->normalized_transcript<<'\n';
                        result->accepted=false;result->rejection=SpeechRejection::no_word;result->components.clear();result->text.clear();result->word_id.reset();
                        result->pc_score=std::min(result->pc_score.value_or(0),1500);
                    }
                    const auto score=speech_score(*result);
                    const auto threshold=session->context().acceptance_threshold();
                    const bool current=speech_configuration_current()&&result->context_generation==speech_generation&&session->listening();
                    // Free conversation: the brain answers what is not an order
                    // of the list. Everything else goes on exactly as before.
                    const bool halt=result->accepted&&result->components.size()==1&&SDL_strcasecmp(result->components.front().c_str(),"stop")==0;
                    // The player may already be saying the next sentence.
                    const bool more=microphone.recording()||speech_task->busy();
                    if(result->free_speech&&(current?rio.settling(*session):!halt)&&keep_free_utterance()&&result->error.empty()&&result->rejection!=SpeechRejection::silence){
                        if(!more)free_utterance=false;late_since=SDL_GetTicks();late_sentence=std::move(result);continue;
                    }
                    if(!more)free_utterance=false;
                    const auto route=current&&result->free_speech?rio.route(*session,*result):RioLibera::Route::game;
                    if(route==RioLibera::Route::brain)uncounted_attempt=false;else count_attempt();
                    if(current&&score&&route==RioLibera::Route::game)session->recognition_score(std::uint16_t(*score),result->word_id.has_value() || !result->text.empty());
                    const bool accepted=result->status==SpeechResultStatus::final&&result->error.empty()&&result->rejection==SpeechRejection::none&&score&&*score>=threshold;
                    if(result->backend==SpeechBackendKind::italian){
                        // Text only, never audio: what was heard, to correct the phrase book.
                        std::ofstream log(user_config_path().parent_path()/"voce.log",std::ios::app);
                        log<<session->context().name()<<'\t'<<(accepted?"capito":"non capito")<<'\t'<<result->text<<'\t'<<score.value_or(0)<<'\t'<<result->diagnostic<<result->error<<'\n';
                    }
                    if(current&&result->backend==SpeechBackendKind::italian&&result->error.empty()&&result->rejection!=SpeechRejection::silence)
                        heard(accepted&&route==RioLibera::Route::game?result->normalized_transcript:result->raw_transcript,accepted||route==RioLibera::Route::brain);
                    if(route==RioLibera::Route::brain){question={false,false,question.shown};std::cout<<"Speech to Rio: "<<result->raw_transcript<<" | "<<session->context().name()<<'\n';continue;}
                    if(current&&accepted)question={false,false,question.shown};
                    if(current&&accepted)rio.ordered(*session,result->components.empty()?std::vector<std::string>{result->text}:result->components);
                    else rio.unheard(*session);
                    if(current&&accepted&&(result->components.empty()?session->respond(result->text):session->respond(result->components))){
                        std::cout<<"Speech: "<<result->text;
                        std::cout<<" | "<<session->context().name()<<" | "<<speech_backend_name(result->backend)
                                 <<(score?std::string(" score ")+std::to_string(*score):std::string(" accepted"))<<'\n';
                    }else {
                        // 1438f4: low confidence; 143954: invalid input;
                        // 143828: recognized sequence with no grammar rule.
                        // An unknown sentence stops a walk: free talk must not.
                        if(current&&route!=RioLibera::Route::nothing&&result->error.empty()&&!(result->free_speech&&session->conversation().walking()))session->recognition_failure(script_speech_failure(result->rejection,accepted));
                        std::cout<<(result->error.empty()?"Speech rejected: ":"Speech engine error: ")<<result->text<<" | "<<session->context().name()<<" | "<<(result->error.empty()?result->diagnostic:result->error)<<'\n';
                    }
                }
                if(held.on){
                    if(late_sentence&&rio.active(*session)&&!rio.settling(*session)&&!answering()){
                        auto sentence=std::move(*late_sentence);late_sentence.reset();const auto free=held.listening?SDL_GetTicks()-held.listening:0,said=SDL_GetTicks()-held.since;held={};
                        // The list has no say: known or not, still possible or not, the brain judges.
                        sentence.accepted=false;sentence.rejection=SpeechRejection::no_word;sentence.components.clear();sentence.text.clear();sentence.word_id.reset();
                        const bool sent=rio.route(*session,sentence)==RioLibera::Route::brain;
                        if(sent)question={false,false,question.shown};
                        heard(sentence.raw_transcript,sent);
                        std::cout<<"Speech held, "<<(sent?"to Rio: ":"not clear enough: ")<<sentence.raw_transcript<<" | "<<session->context().name()<<" | said "<<said<<" ms ago, listening for "<<free<<" ms\n";
                    }
                }else if(late_sentence&&rio.active(*session)&&!rio.settling(*session)){
                    const auto sentence=std::move(*late_sentence);late_sentence.reset();
                    const bool sent=rio.route(*session,sentence)==RioLibera::Route::brain;
                    const auto score=speech_score(sentence);
                    const bool order=!sent&&sentence.accepted&&score&&*score>=session->context().acceptance_threshold()&&session->conversation().valid(sentence.components);
                    if(sent){uncounted_attempt=false;question={false,false,question.shown};}else count_attempt();
                    heard(order?sentence.normalized_transcript:sentence.raw_transcript,sent||order);
                    if(order){
                        session->recognition_score(std::uint16_t(*score));rio.ordered(*session,sentence.components);
                        if(session->respond(sentence.components))std::cout<<"Speech: "<<sentence.text<<" | "<<session->context().name()<<" | after the change of view\n";
                    }
                }else if(late_sentence&&SDL_GetTicks()-late_since>10000){late_sentence.reset();count_attempt();}
                if(!microphone.recording()&&!(speech_task&&speech_task->busy())&&!rio.waiting()&&!late_sentence)rio.unheard(*session);
                const auto mic_display=held.on&&microphone.recording()?2:session->microphone_display();
                hud.vertical_offset(session->microphone_offset());hud.score(false,int(session->microphone_score()));
                hud.microphone(!session->microphone_visible()?MicrophoneDisplay::hidden:mic_display==1?MicrophoneDisplay::cannot_talk:mic_display==2?MicrophoneDisplay::talk_now:mic_display==3?MicrophoneDisplay::disconnected:MicrophoneDisplay::idle);
                hud.spectrum(microphone.spectrum());
                const bool inventory_hud=session->inventory_panel().active()||session->keyword_panel().active();
                if(!inventory_hud)hud.render();
                sync_panel();
                if(panel_view!=Interaction::View::closed){
                    auto& analysis=session->analysis_assets();const auto& selected=*session->interaction().active();
                    for(const auto* record:analysis.records())if(const auto position=analysis.position(*record,0,session->camera())){
                        for(unsigned layer=0;layer<(record==&selected?2u:1u);++layer){const auto path=analysis.marker_path(record->kind(),layer!=0);auto& overlay=analysis_markers[path];if(!overlay){overlay=std::make_unique<Overlay>(assets,path,renderer);overlay->player.looping(true);}overlay->draw(renderer,position->x,position->y);}
                    }
                    if(const auto position=analysis.position(selected,1,session->camera()))panel_label->draw(renderer,position->x,position->y);
                    if(panel_view==Interaction::View::description||panel_view==Interaction::View::controls)if(const auto position=analysis.position(selected,2,session->camera()))panel_description->draw(renderer,position->x,position->y);
                }
                script_interface->render_control(session->control_panel());
                script_interface->render_inventory(session->inventory_panel());script_interface->render_inventory(session->keyword_panel());
                // The list's band-8 black backing must precede the mic frame.
                if(inventory_hud)hud.render();
                const auto fade=std::clamp(session->fade().alpha/128.f,0.f,1.f);
                if(fade>0){
                    // Transition fades cover the extended backgrounds too.
                    checked(SDL_SetRenderLogicalPresentation(renderer,int(picture.width),int(picture.height),SDL_LOGICAL_PRESENTATION_DISABLED));
                    checked(SDL_SetRenderDrawBlendMode(renderer,SDL_BLENDMODE_BLEND));checked(SDL_SetRenderDrawColorFloat(renderer,0,0,0,fade));checked(SDL_RenderFillRect(renderer,nullptr));
                    checked(SDL_SetRenderLogicalPresentation(renderer,640,448,SDL_LOGICAL_PRESENTATION_LETTERBOX));
                }
            }
            presentation->finish(session?session->presentation_mode():0,session?session->display_offset()[0]:0,session?session->display_offset()[1]:0);
            // English lines only with the free Rio: without her the game has none, as always.
            if((app_config().text_language==TextLanguage::italian||rio_language()=="en")&&!settings&&!session->pause().active()){
                lines();
                std::optional<Subtitles::Cue> cue;
                if(const auto playing=session->playing_cue())cue=Subtitles::Cue{playing->id,playing->elapsed_ms,playing->duration_ms,playing->playback};
                const bool movie=session->fullscreen_movie_visible();
                // The other voice on the radio and the screens inside the room: not in the
                // game without the free Rio, which stays as it was.
                std::vector<OnAir::Item> around;
                if(app_config().rio_libera&&!movie){
                    around=OnAir::now();
                    if(session->fullscreen_movie_generation())std::erase_if(around,[&](const auto& item){return item.name==session->fullscreen_movie_name();}); // Loading, or not drawn yet.
                }
                subtitles->render(renderer,cue,movie?session->fullscreen_movie_name():std::string{},movie?session->fullscreen_movie_frame():0,
                    // Leave the battle target list readable.
                    session->combat_panel().active()?360.f:436.f,session->conversation().subtitle(),around);
                subtitles->render_heard(renderer,60.f+session->microphone_offset());
                subtitles->render_note(renderer,rio.note());
                usable.render(renderer,*session,output_width,output_height);
            }
            if(movie_skip->visible()){
                if(!movie_skip_display)movie_skip_display=std::make_unique<MovieSkipDisplay>(assets,renderer);
                movie_skip_display->render(movie_skip->progress(SDL_GetTicks()));
            }
            if(settings)settings->render();
            else if(session&&session->pause().active()){
                if(!pause_display)pause_display=std::make_unique<PauseDisplay>(assets,renderer);
                pause_display->render(session->pause(),app_config().text_language,usable.goal(*session));
            }else usable.forget_goals();
            if(writing)lines().render_entry(renderer,*writing);
            return;
        }
    }
};
SessionView::SessionView(const AssetDirectory& a,SDL_Renderer* r,bool silent,bool load_game,bool title):impl_(std::make_unique<Impl>(a,r,silent,load_game,title)){}
SessionView::SessionView(const AssetDirectory& a,SDL_Renderer* r,std::unique_ptr<GameSession> game,bool silent):impl_(std::make_unique<Impl>(a,r,silent,false,false,std::move(game))){}
SessionView::~SessionView()=default;
void SessionView::confirm(){impl_->confirm();}
bool SessionView::cancel(){if(impl_->settings)return true;if(impl_->session->cancel()){
    if(!impl_->session->storage_menu()&&!impl_->session->frontend_menu()&&!impl_->session->pause().active())impl_->pad.consume(0x2000);
    impl_->sync_panel();return true;
}return false;}
void SessionView::event(const SDL_Event& e,SDL_JoystickID id){impl_->event(e,id);}
void SessionView::event(const SDL_Event& e,MenuInput& input){
    if(impl_->note_event(e)){input.reset();return;}
    const bool title_owned=impl_->title_exit&&impl_->title_exit->owns_input();
    if(title_owned!=impl_->title_input_owned){input.reset();impl_->pad=ScriptPad{};impl_->title_input_owned=title_owned;}
    input.analog_navigation(title_owned);
    input.press_confirms(!impl_->settings&&!impl_->session->pause().active()&&impl_->session->control_panel().timed_switch());
    input.event(e,SDL_GetTicks());impl_->event(e,input.gamepad_id(),false);
    if(impl_->movie_confirm_event)input.discard_confirmation();
    // Deliver releases/Back before the next event changes native selection.
    for(const auto next:input.take(SDL_GetTicks())){
        const bool dialog=impl_->title_exit&&impl_->title_exit->dialog_open();
        action(next);
        if(dialog!=(impl_->title_exit&&impl_->title_exit->dialog_open())){
            // A held stick must not carry a repeated Down into a newly opened
            // confirmation and move its initial No selection straight to Quit.
            input.reset();impl_->pad=ScriptPad{};break;
        }
    }
}
void SessionView::action(MenuAction next){
    if(impl_->settings)return;
    if(impl_->title_exit&&impl_->title_exit->action(next)){impl_->pad=ScriptPad{};return;}
    if(next==MenuAction::confirm)confirm();
    else if(next==MenuAction::back||next==MenuAction::escape)cancel();
    else if(next>=MenuAction::up&&next<=MenuAction::right)impl_->direction(int(next));
}
std::string SessionView::status()const{return impl_->status();}
void SessionView::render(){impl_->render();}
void SessionView::heard(const std::string& text,bool understood){impl_->heard(text,understood);}
bool SessionView::speak(std::span<const std::int16_t> pcm){
    auto& i=*impl_;if(!i.speech_task||!i.session->listening()||!i.speech_configuration_current()||i.speech_task->busy())return false;
    i.count_attempt();if(i.rio.active(*i.session)){i.uncounted_attempt=true;i.rio.pressed(*i.session);}else i.session->speech_attempt();
    if(!i.speech_task->begin())return false;
    i.free_utterance=i.rio.active(*i.session);i.free_since=SDL_GetTicks();i.late_sentence.reset();i.held={};
    for(std::size_t at=0;at<pcm.size();at+=8000)i.speech_task->accept_audio(pcm.subspan(at,std::min<std::size_t>(8000,pcm.size()-at)));
    i.speech_task->finish_input();return true;
}
bool SessionView::say(const std::string& text){
    SpeechResult result;result.free_speech=true;result.raw_transcript=text;result.letters=1;result.rejection=SpeechRejection::no_word;result.pc_score=0;
    return impl_->rio.route(*impl_->session,result)==RioLibera::Route::brain;
}
bool SessionView::conversing()const{const auto& c=impl_->session->conversation();return impl_->rio.waiting()||impl_->late_sentence||c.phase()!=Conversation::Phase::idle||c.ordering()||(impl_->speech_task&&impl_->speech_task->busy());}
bool SessionView::rio_ready()const{return impl_->rio.active(*impl_->session);}
void SessionView::movie_skip_hold(std::shared_ptr<MovieSkipHold> hold){if(hold)impl_->movie_skip=std::move(hold);}
bool SessionView::return_to_title()const{return impl_->session->return_to_title();}
bool SessionView::options_requested()const{return impl_->session->options_menu();}
bool SessionView::quit_requested()const{return impl_->title_exit&&impl_->title_exit->requested();}
std::optional<unsigned> SessionView::title_selection()const{return impl_->title_exit&&impl_->title_exit->owns_input()?std::optional(impl_->title_exit->selection()):std::nullopt;}
bool SessionView::settings_open()const{return bool(impl_->settings);}
void SessionView::finish_options(){
    impl_->session->voice_language(app_config().voice_language);
    impl_->session->text_language(app_config().text_language);
    impl_->session->finish_options();
    impl_->pad=ScriptPad{};
    impl_->microphone.cancel();
    impl_->room_started=SDL_GetTicks();
    impl_->room_ticks=0;
}
}
