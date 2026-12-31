#pragma once
#include <functional>
#include <optional>
#include <string>
#include <utility>
#include <vector>
namespace lifeline {
// Recordings and films under way right now, by installed name. Each tells its
// own position, so that subtitles can follow those without a voice cue: the
// other voice on the radio, a screen inside the room. Main thread only.
class OnAir {
public:
    struct Item {std::string name;double seconds=0;};
    using Position=std::function<std::optional<double>()>; // Nothing while paused or without sound.
private:
    std::string name_;
    Position position_;
    static std::vector<const OnAir*>& all(){static std::vector<const OnAir*> value;return value;}
public:
    OnAir(std::string name,Position position):name_(std::move(name)),position_(std::move(position)){all().push_back(this);}
    ~OnAir(){std::erase(all(),this);}
    OnAir(const OnAir&)=delete;
    OnAir& operator=(const OnAir&)=delete;
    static std::vector<Item> now(){
        std::vector<Item> result;for(const auto* one:all())if(const auto at=one->position_())result.push_back({one->name_,*at});return result;
    }
};
}
