#include "ui/menus.hpp"
#include "ui/settings_typography.hpp"
#include "ui/menu_text.hpp"
#include "ui/italian_text.hpp"

namespace lifeline {
namespace {
std::string short_device(std::string value){
    if(value.size()<=32)return value;
    std::size_t end=29;while(end&&((static_cast<unsigned char>(value[end])&0xc0)==0x80))--end;
    return value.substr(0,end)+"...";
}
}
std::string OptionsController::italian_label(std::string text)const{
    if(pending_graphics_.text_language!=TextLanguage::italian)return text;
    if(auto exact=italian_table_text(text);!exact.empty())return exact;
    if(text.starts_with("< ")&&text.ends_with(" >"))
        if(const auto inner=italian_table_text(std::string_view(text).substr(2,text.size()-4));!inner.empty())return "< "+inner+" >";
    return text;
}
std::optional<unsigned> OptionsController::localized_font(std::string& text)const{
    if(!japanese_font_||pending_graphics_.text_language!=TextLanguage::japanese)return {};
    if(auto localized=japanese_menu_text(text);!localized.empty()){
        text=std::move(localized);
        return japanese_font_;
    }
    return {};
}
std::pair<std::string,std::optional<unsigned>> OptionsController::settings_message(std::string_view authored_help,float width,float size,unsigned lines)const{
    const auto& font=ui_.fonts.at(body_font_);
    const auto translated_help=italian_label(std::string(authored_help));const std::string_view help=translated_help;
    if(japanese_font_&&pending_graphics_.text_language==TextLanguage::japanese){
        if(!notice_.empty()){
            if(auto translated=japanese_menu_text(notice_);!translated.empty())
                return {wrap_japanese_menu_text(translated,width,size,lines),japanese_font_};
        }else if(page_==Page::microphone&&!microphone_error_.empty()){
            return {japanese_menu_text("Microphone unavailable"),japanese_font_};
        }else if(row_==0&&(page_==Page::sound||page_==Page::microphone)){
            return {wrap_japanese_menu_text(wide_menu_text(help),width,size,lines-1)+
                '\n'+japanese_menu_text("Left / Right: choose device."),japanese_font_};
        }else if(auto translated=japanese_menu_text(help);!translated.empty()){
            return {wrap_japanese_menu_text(translated,width,size,lines),japanese_font_};
        }
    }
    if(!notice_.empty())return {wrap_settings_message(italian_label(notice_),font,width,size,lines),{}};
    if(page_==Page::microphone&&!microphone_error_.empty())
        return {wrap_settings_message("Microphone unavailable: "+microphone_error_,font,width,size,lines),{}};
    if(row_==0&&(page_==Page::sound||page_==Page::microphone))
        return {wrap_settings_message(help,font,width,size,lines-1)+"\n"+italian_label("Left / Right: choose device."),{}};
    return {wrap_settings_message(help,font,width,size,lines),{}};
}
std::vector<OptionsController::SettingsRow> OptionsController::settings_rows()const{
    const bool panel=layout_==Layout::side_panel;
    const auto back=panel?"Return to Settings.":"Return to Options.";
    if(page_==Page::main)return {
        {"AUDIO",{},"Choose the playback device and sound volumes.\nSet stereo or mono output."},
        {"CONTROLS",{},"Set keyboard and joystick inputs.\nChanges save immediately."},
        {"DISPLAY",{},platform::profile().fullscreen_only?"Set resolution, VSync and aspect.\nChanges apply immediately.":"Set display mode, resolution and aspect.\nChanges apply immediately."},
        {"GRAPHICS",{},"Balance image quality and performance.\nCompare changes in the scene."},
        {"MICROPHONE",{},"Choose your microphone and check its live level.\nAdjust gain while speaking normally."},
        {panel?"RETURN TO GAME":"BACK",{},panel?"Close Settings and resume the game.":"Return to the title screen."}};
    const bool in_italian=pending_graphics_.text_language==TextLanguage::italian;
    if(page_==Page::display){std::vector<SettingsRow> rows{
        {"DISPLAY MODE",pending_graphics_.mode==WindowMode::windowed?"Windowed":pending_graphics_.mode==WindowMode::borderless?"Borderless":"Fullscreen","Windowed, Borderless or Fullscreen.\nChanges apply and save immediately."},
        {"RESOLUTION",std::to_string(pending_graphics_.width)+" x "+std::to_string(pending_graphics_.height),(pending_graphics_.mode==WindowMode::borderless||(pending_graphics_.mode==WindowMode::fullscreen&&platform::profile().fullscreen_render_resolution))?"Choose the game's rendering resolution.\nThe game fills the display.":"Choose a resolution for this monitor.\nChanges apply immediately."},
        {"VSYNC",pending_graphics_.vsync?"On":"Off","Match the monitor's refresh timing.\nOff allows uncapped presentation."},
        {"ASPECT RATIO",pending_graphics_.aspect_ratio==AspectRatio::automatic?"Auto":aspect_ratio_name(pending_graphics_.aspect_ratio),"4:3, 16:9 or match the display.\nBlack bars preserve the selected view."},
        {"RESTORE DEFAULTS",{},"Restore display settings only.\nGraphics quality stays unchanged."},
        {"BACK",{},back}};
        if(japanese_font_)rows.insert(rows.begin()+4,{"TEXT LANGUAGE",pending_graphics_.text_language==TextLanguage::japanese?"Japanese":pending_graphics_.text_language==TextLanguage::italian?"Italiano":"English",
            pending_graphics_.text_language==TextLanguage::italian?"Testi, sottotitoli e comandi vocali\nin italiano.":
            pending_graphics_.text_language==TextLanguage::english&&pending_graphics_.rio_libera&&english_rio_installed()?"Menus, subtitles, voice commands and Rio.\nThe spoken voice is set under Audio.":
            "Choose the language of menus and prompts.\nVoice and command languages are separate."});
        if(japanese_font_)rows.insert(rows.begin()+5,{in_italian?"RIO LIBERA":"FREE RIO",pending_graphics_.rio_libera?"On":"Off",
            pending_graphics_.text_language==TextLanguage::italian?"Parla con Rio con parole tue.\nNo: il gioco com'era.":
            !english_rio_installed()?"Its English files are missing:\nthe game stays the original one.":
            pending_graphics_.text_language!=TextLanguage::english||pending_graphics_.command_language!=CommandLanguage::english?"Talk to Rio in your own words.\nIt needs English texts and commands.":
            "Talk to Rio in your own words.\nOff: the original game."});
        if(japanese_font_)rows.insert(rows.begin()+6,{in_italian?"RIO PARLA DA SOLA":"RIO SPEAKS FIRST",pending_graphics_.rio_iniziativa?"On":"Off",
            pending_graphics_.text_language==TextLanguage::italian?"Ogni tanto, se taci, comincia lei.\nNo: parla solo se le parli.":
            "If you are silent, Rio may speak first.\nOff: only when spoken to."});
        if(names_offered())rows.insert(rows.begin()+7,{in_italian?"NOMI DELLE COSE":"NAMES OF THINGS",pending_graphics_.rio_nomi?"On":"Off",
            (in_italian?"Tieni premuto ":"Hold ")+binding_label(settings_->bindings.keyboard[unsigned(InputAction::names)])+(in_italian?": i nomi delle cose\nche puoi usare da qui. No: mai.":": the names of the things\nyou can use from here. Off: never.")});
        if(platform::profile().fullscreen_only)rows.erase(rows.begin());
        return rows;
    }
    if(page_==Page::graphics){
        constexpr const char* presets[]{"Low","Medium","High","Ultra","Custom"};
        constexpr const char* textures[]{"Low","Medium","High"};
        constexpr const char* shadows[]{"Off","Low","Medium","High","Ultra"};
        constexpr const char* styles[]{"Original","Faithful","Balanced","Modern","Enhanced"};
        constexpr const char* style_help[]{"Current colors and image detail.\nNo additional image processing.","Subtle texture clarity.\nKeeps the original colors and atmosphere.","Crisper detail and gentle color grading.\nPreserves dark areas and skin tones.","Stronger detail, contrast and color.\nNo added lights or higher resolution.","Character lighting and surface depth.\nAdds ambient shading and contact detail."};
        return {
            {"QUALITY PRESET",presets[graphics_preset(pending_graphics_)],"Low favors speed; Ultra favors detail.\nIndividual changes select Custom."},
            {"RENDER SCALE",std::to_string(pending_graphics_.render_scale)+"%",platform::profile().max_render_scale==100?"Set the 3D rendering resolution.\nUp to 100% of the selected output.\nMenus and HUD keep their usual size.":"Set the 3D rendering resolution.\nAbove 100% adds supersampling.\nMenus and HUD keep their usual size."},

            {"ANTI-ALIASING",pending_graphics_.quality.anti_aliasing?"FXAA":"Off","Smooth jagged edges in the 3D scene.\nMenus and HUD remain sharp."},
            {"TEXTURE QUALITY",textures[pending_graphics_.quality.texture_quality],"High keeps all source texture detail.\nMedium uses half, Low quarter size."},
            {"TEXTURE FILTERING",pending_graphics_.texture_filter==0?"Original / sharp":pending_graphics_.texture_filter==1?"Nearest":"Linear","Choose sharp or smooth texture sampling.\nChanges are visible immediately."},
            {"SHADOW QUALITY",shadows[pending_graphics_.quality.shadow_quality],"Off, Low 256, Medium 512.\nHigh 1024, Ultra 2048.\nHigher values sharpen shadow detail."},
            {"REFLECTIONS",pending_graphics_.quality.reflections==1?"High":pending_graphics_.quality.reflections==2?"Low":"Off","High: smooth reflection sampling. Low: faster sampling.\nOff removes mirror copies; essential refraction uses Low."},
            {"VISUAL STYLE",styles[pending_graphics_.quality.visual_style],style_help[pending_graphics_.quality.visual_style]},
            {"RESTORE DEFAULTS",{},"Restore graphics quality only.\nDisplay settings stay unchanged."},
            {"BACK",{},back}};
    }
    if(page_==Page::sound){
        const auto device=audio_device_label(playback_devices_,pending_graphics_.devices.playback);
        std::vector<SettingsRow> rows{
        {"PLAYBACK DEVICE",short_device(device),device},
        {"OUTPUT MODE",settings_->sound?"Mono":"Stereo","Choose stereo or mono sound.\nChanges apply and save immediately."},
        {"FMV VOLUME",std::to_string(pending_graphics_.audio.fmv)+"%","Adjust the complete movie soundtrack.\nLeft / Right: 5% steps. 0%: mute.\nA movie sample previews the level."},
        {"DIALOGUE VOLUME",std::to_string(pending_graphics_.audio.dialogue)+"%","Adjust spoken dialogue and narration.\nLeft / Right: 5% steps. 0%: mute.\nA spoken line previews the level."},
        {"MUSIC VOLUME",std::to_string(pending_graphics_.audio.music)+"%","Adjust streamed and sequenced music.\nLeft / Right: 5% steps. 0%: mute.\nA music sample previews the level."}};
        if(japanese_voices_)
            rows.push_back({"VOICE LANGUAGE",pending_graphics_.voice_language==VoiceLanguage::japanese?"Japanese":"English",
                original_japanese_scenes_?"New recordings use this choice.\nNew scenes load the matching script.":
                std::to_string(japanese_voices_)+" cues have Japanese audio.\nUnmatched dialogue is silent."});
        rows.push_back({"RESTORE DEFAULTS",{},"Restore default audio settings."});
        rows.push_back({"BACK",{},back});
        return rows;
    }
    if(page_==Page::microphone){
        const auto device=audio_device_label(microphone_devices_,pending_graphics_.devices.microphone);
        std::vector<SettingsRow> rows{
        {"MICROPHONE DEVICE",short_device(device),device},
        {"MICROPHONE GAIN",std::to_string(pending_graphics_.devices.microphone_gain)+"%","Speak normally and watch Input Level.\nLeft / Right: gain in 5% steps. 100%: normal.\nLower gain if the meter says Too Loud."}};
        if(japanese_commands_)
            rows.push_back({"COMMAND LANGUAGE",pending_graphics_.command_language==CommandLanguage::japanese?"Japanese":pending_graphics_.command_language==CommandLanguage::italian?"Italiano":"English",
                "Choose the language you speak.\nEnglish is used in unsupported scenes."});
        rows.push_back({"RESTORE DEFAULTS",{},"Restore the microphone and command language."});
        rows.push_back({"BACK",{},back});
        return rows;
    }
    return {};
}
}
