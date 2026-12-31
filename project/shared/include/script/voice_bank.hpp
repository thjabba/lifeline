#pragma once
#include "script/runtime.hpp"
#include "assets/resources.hpp"
#include "game/animation.hpp"
#include "media/audio_output.hpp"
#include "media/dialogue_map.hpp"
#include "media/voice_language.hpp"
#include <SDL3/SDL.h>
#include <array>

namespace lifeline::script {
// Selected installed recordings, retaining their authored numeric cue IDs.
class VoiceBank {
    Resources& resources_;
    std::string name_,archive_;
    std::map<unsigned,ResourceFile> recordings_;
    std::map<std::string,std::string> japanese_;
    VoiceCallPaths regional_calls_;
    DialogueMap dialogue_map_;
    const ResourceFile* english_cue(unsigned id)const;
    std::shared_ptr<const Bytes> installed_recording(const std::string& path)const;
    VoiceLanguage language_=VoiceLanguage::english;
    struct Playback {
        AudioStream stream;
        std::uint64_t silent_samples=0;
        unsigned source_bytes=0,rate=0;
        bool active=false;
    };
    std::array<Playback,4> channels_;
    std::optional<unsigned> current_;
    std::optional<unsigned> face_channel_;
    unsigned voice_=0;
    std::uint64_t playback_=0;
    bool silent_=false;
    struct FaceKey {unsigned base=0,pose=0,ticks=0;float weight=0;};
    std::vector<FaceKey> face_keys_;
    unsigned face_blend_=0,face_key_=0,face_tick_=0,face_end_=0;
    std::optional<FacialExpression> face_;
    unsigned mime_ticks_=0;
    std::optional<unsigned> reply_channel_;
    bool select_face(std::span<const std::uint8_t> wav);
    void advance_face();
    bool playing(const Playback&)const;
    void release(Playback&);
public:
#ifdef LIFELINE_DEV_SCENE_PROBE
    void debug_enable_audio(){enable_output();}
    void debug_set_face_tick(unsigned tick){face_tick_=tick;}
    unsigned debug_source_samples()const{return current_?channels_[*current_].source_bytes/2:0;}
#endif
    // A mouth without a recording, using the poses of the authored tracks.
    struct MimeKey {unsigned base=0,pose=0,ticks=0;float weight=0;};
    void mime(const std::vector<MimeKey>& keys,unsigned blend);
    void mime_stop(){mime_ticks_=0;}
    bool miming()const{return mime_ticks_!=0;}
    // Plays one installed line outside the scripts; returns its playback
    // number, or 0 when the current bank does not have it.
    std::uint64_t reply(unsigned id);
    void reply_stop();
    explicit VoiceBank(Resources& resources,bool silent=false);
    void enable_output(){stop();silent_=false;}
    void language(VoiceLanguage value){language_=value;}
    Bindings bindings();
    void select(const std::string& member);
    std::shared_ptr<const Bytes> recording(unsigned id,const Invocation* call=nullptr)const;
    const std::string& name()const{return name_;}
    std::size_t size()const{return recordings_.size();}
    void play(unsigned,const Invocation* call=nullptr);
    void stop();
    void reset();
    void advance();
    void pause(bool);
    unsigned active_channels()const;
    bool speaking()const;
    unsigned voice()const{return voice_;}
    struct PlayingCue {unsigned id=0;std::uint64_t elapsed_ms=0,duration_ms=0,playback=0;};
    // The audible cue and its consumed position, for synchronized subtitles.
    std::optional<PlayingCue> playing_cue()const;
    const std::optional<FacialExpression>& facial_expression()const{return face_;}
};
}
