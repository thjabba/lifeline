#pragma once
#include "assets/resources.hpp"
#include "rendering/image.hpp"
#include "script/runtime.hpp"
#include "core/math.hpp"
#include "ui/text_language.hpp"
#include <array>
#include <deque>
namespace lifeline {
class Navigator {
    Resources& resources_;
    std::function<void(int,int,int)> post_;
    std::array<std::shared_ptr<const AssetImage>,9> images_;
    std::array<float,7> layout_{};
    std::array<std::shared_ptr<const AssetImage>,2> continuation_;
    std::array<std::shared_ptr<const AssetImage>,9> japanese_labels_;
    std::map<std::string,std::array<std::string,2>> label_paths_;
    // Italian names are drawn from data/italian/mappe.tsv when a map is loaded.
    struct MapLabel {std::array<int,4> box{};std::array<int,3> line{};bool underlined=false;char align='c';std::string text;};
    static constexpr unsigned italian_detail=3;
    std::map<std::string,std::vector<MapLabel>> italian_labels_;
    std::map<std::string,std::string> image_paths_;
    std::array<std::shared_ptr<const AssetImage>,9> italian_images_;
    std::shared_ptr<const AssetImage> italian_continuation_;
    void load_italian_labels();
    std::shared_ptr<const AssetImage> italian_sheet(const std::string& path,const AssetImage& source);
    TextLanguage text_language_=TextLanguage::english;
    float opacity_=0,pulse_=.3f,pulse_step_=.025f,timer_=0;
    int state_=0;
    bool active_=false;
    std::deque<int> queue_;
    std::shared_ptr<const AssetImage> image(const std::string&);
    void load(const script::Invocation&);
    void layout(std::span<const float>);
    void visible(bool);
public:
    void reset(){message(34003);images_.fill({});japanese_labels_.fill({});italian_images_.fill({});continuation_.fill({});}
    bool available()const{return bool(images_[0])&&bool(images_[1]);}
    void text_language(TextLanguage language){text_language_=language;}
    Navigator(Resources& resources,std::function<void(int,int,int)> post);
    script::Bindings bindings();
    void message(int code);
    bool advance();
    void render(AssetImage&,math::Vector4 actor)const;
    int state()const{return state_;}
    // Every sheet with Italian names, for the rehearsal tool.
    void preview_italian(const std::function<void(const std::string&,const AssetImage&,const AssetImage&)>& show);
    bool active()const{return active_;}
#ifdef LIFELINE_DEV_SCENE_PROBE
    std::string debug_description()const{
        std::string out="map "+std::to_string(state_);
        for(auto& image:images_)out+=' '+(image?image->name:"none");
        for(float v:layout_)out+=' '+std::to_string(v);
        return out;
    }
#endif
};
}
