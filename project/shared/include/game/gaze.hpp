#pragma once
#include "game/animation.hpp"
#include <array>
namespace lifeline {
// Native body/head/eye aiming layered onto an animated skeleton.
class Gaze {
    struct Joint {int mode=-1;math::Vector4 direction{},target{};bool initialized=false;};
    std::array<Joint,6> joints_;
    int body_mode_=-1;
    math::Vector4 body_target_{},body_direction_{};
    unsigned requested_modes_=0;
    math::Vector4 target_{0,0,1,1};
    bool relative_=false;
    float speed_=1;
public:
    void speed(float);
    float speed()const{return speed_;}
    void modes(int eyes,int head,int body=0);
    unsigned modes()const;
    int head_mode()const{return joints_[3].mode;}
    // The current request, so that a temporary look can be undone.
    struct Aim {
        int eyes=0,head=0,body=0;math::Vector4 target{};bool relative=false;float speed=1;
        bool operator==(const Aim& o)const{return eyes==o.eyes&&head==o.head&&body==o.body&&target.x==o.target.x&&target.y==o.target.y&&target.z==o.target.z&&relative==o.relative&&speed==o.speed;}
    };
    Aim aim()const{const auto mode=[&](int value,unsigned bit){return requested_modes_&bit?value:0;};return {mode(joints_[4].mode,1),mode(joints_[2].mode,2),mode(body_mode_,4),target_,relative_,speed_};}
    void aim(const Aim& value){modes(value.eyes,value.head,value.body);target_=value.target;relative_=value.relative;speed_=value.speed;}
    void target(math::Vector4,bool direction=false);
    void apply(const Skeleton&,std::span<math::Matrix4> world_pose);
};
}
