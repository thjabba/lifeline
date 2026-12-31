#include "ui/navigator.hpp"
#include "script/memory.hpp"
#include "platform/text_raster.hpp"
#include <charconv>
#include <iostream>
#include <algorithm>
#include <execution>
#include <numeric>
#include <sstream>
namespace lifeline {
namespace {
std::shared_ptr<const AssetImage> map_image(const std::string& name,const Bytes& bytes){
    if(bytes.size()<122||bytes[0]!='B'||bytes[1]!='M'||le16(bytes.data()+28)!=32||le32(bytes.data()+30)!=3)
        throw std::runtime_error("Invalid installed map bitmap: "+name);
    const unsigned w=le32(bytes.data()+18),h=le32(bytes.data()+22),offset=le32(bytes.data()+10);
    if(!w||!h||w>4096||h>4096||std::uint64_t(offset)+std::uint64_t(w)*h*4>bytes.size())
        throw std::runtime_error("Invalid map extent: "+name);
    auto out=std::make_shared<AssetImage>(AssetImage{name,w,h,Bytes(std::size_t(w)*h*4)});
    for(unsigned y=0;y<h;++y)for(unsigned x=0;x<w;++x){
        auto* d=out->rgba.data()+(y*w+x)*4;
        const auto* s=bytes.data()+offset+((h-y-1)*w+x)*4;
        d[0]=s[2];d[1]=s[1];d[2]=s[0];d[3]=s[3];
    }
    return out;
}
}
void Navigator::load_italian_labels(){
    constexpr auto path="italian/mappe.tsv";const auto& assets=resources_.asset_directory();
    if(!assets.file_exists(path))return;
    const auto bytes=assets.read(path);std::istringstream input(std::string(bytes.begin(),bytes.end()));std::string row;
    while(std::getline(input,row)){
        if(!row.empty()&&row.back()=='\r')row.pop_back();
        if(row.empty()||row.front()=='#')continue;
        std::vector<std::string> fields;std::istringstream split(row);for(std::string field;std::getline(split,field,'\t');)fields.push_back(field);
        MapLabel label;const auto numbers=[](const std::string& text,std::span<int> out){
            const auto* at=text.data();const auto* end=at+text.size();
            for(auto& value:out){const auto parsed=std::from_chars(at,end,value);if(parsed.ec!=std::errc{})return false;at=parsed.ptr;if(at!=end)++at;}
            return true;
        };
        if(fields.size()<4||!numbers(fields[1],label.box)){std::cout<<"Map label row ignored: "<<row<<'\n';continue;}
        if(fields[2]!="-"&&numbers(fields[2],label.line))label.underlined=true;
        label.align=fields[3].empty()?'c':fields[3].front();
        if(fields.size()>4){label.text=fields[4];std::replace(label.text.begin(),label.text.end(),'/','\n');}
        italian_labels_[fields[0]].push_back(std::move(label));
    }
}
// Rebuilds a label sheet at three times the authored resolution: the pointer
// lines are enlarged, the English names erased and the Italian ones drawn.
std::shared_ptr<const AssetImage> Navigator::italian_sheet(const std::string& path,const AssetImage& source){
    const auto found=italian_labels_.find(path);if(found==italian_labels_.end())return {};
    constexpr int k=int(italian_detail);const int w=int(source.width),h=int(source.height);
    auto base=source;std::vector<unsigned> colors;
    for(const auto& label:found->second){
        unsigned best=0,color=0xf8f8f8;
        const int x0=std::clamp(label.box[0],0,w),x1=std::clamp(label.box[2],0,w),y0=std::clamp(label.box[1],0,h),y1=std::clamp(label.box[3],0,h);
        for(int y=y0;y<y1;++y)for(int x=x0;x<x1;++x){
            const auto* pixel=source.rgba.data()+(std::size_t(y)*w+x)*4;const unsigned tone=pixel[0]+pixel[1]+pixel[2];
            if(pixel[3]>=64&&tone>best){best=tone;color=unsigned(pixel[0])<<16|unsigned(pixel[1])<<8|pixel[2];}
        }
        colors.push_back(color);
    }
    for(const auto& label:found->second)
        for(int y=std::max(0,label.box[1]);y<std::min(h,label.box[3]);++y){
            if(label.underlined&&y>=label.line[2])break;
            for(int x=std::max(0,label.box[0]);x<std::min(w,label.box[2]);++x)base.rgba[(std::size_t(y)*w+x)*4+3]=0;
        }
    auto out=std::make_shared<AssetImage>(AssetImage{source.name,unsigned(w*k),unsigned(h*k),Bytes(std::size_t(w)*h*k*k*4)});
    for(int y=0;y<h*k;++y)for(int x=0;x<w*k;++x){
        const float fx=(x+.5f)/k-.5f,fy=(y+.5f)/k-.5f;const int x0=int(std::floor(fx)),y0=int(std::floor(fy));float sum[4]{};
        for(int j=0;j<2;++j)for(int i=0;i<2;++i){
            const auto* pixel=base.rgba.data()+(std::size_t(std::clamp(y0+j,0,h-1))*w+std::clamp(x0+i,0,w-1))*4;
            const float weight=(i?fx-x0:1-fx+x0)*(j?fy-y0:1-fy+y0)*pixel[3];
            for(int c=0;c<3;++c)sum[c]+=pixel[c]*weight;sum[3]+=weight;
        }
        auto* pixel=out->rgba.data()+(std::size_t(y)*w*k+x)*4;
        if(sum[3]>0){for(int c=0;c<3;++c)pixel[c]=static_cast<unsigned char>(std::clamp(sum[c]/sum[3],0.f,255.f));pixel[3]=static_cast<unsigned char>(std::min(255.f,sum[3]));}
    }
    for(std::size_t index=0;index<found->second.size();++index){
        const auto& label=found->second[index];if(label.text.empty())continue;
        const auto lines=1+std::count(label.text.begin(),label.text.end(),'\n');
        const float box_width=float(label.box[2]-label.box[0]),box_height=float(label.box[3]-label.box[1]);
        const float limit=(label.underlined?std::max(box_width,float(label.line[1]-label.box[0])):label.align=='c'?std::max(box_width*1.4f,95.f):std::max(box_width,94.f));
        float size=std::min(17.f,lines>1?std::max(box_height/lines*.85f,14.f):std::max(14.f,box_height*.85f));
        auto text=platform::rasterize_text(label.text,size*k,4000,colors[index]);
        if(float(text.width)>limit*k&&limit>10){size*=std::max(.72f,limit*k/float(text.width));text=platform::rasterize_text(label.text,size*k,4000,colors[index]);}
        // A name that is still too wide is condensed, never cut.
        const float squeeze=std::min(1.f,limit*k/float(text.width));const int width=int(float(text.width)*squeeze);
        const float center=(label.box[0]+label.box[2])*.5f*k;
        int left=label.align=='s'?label.box[0]*k-k:int(center-width*.5f);
        left=std::clamp(left,0,std::max(0,w*k-width));
        const int top=label.underlined?label.line[2]*k-int(text.height)-1:int((label.box[1]+label.box[3])*.5f*k-text.height*.5f);
        if(label.align=='r') // Panel rows: open the ruled line around the name.
            for(int y=label.box[1]*k;y<std::min(h*k,label.box[3]*k);++y)for(int x=std::max(0,left-3*k);x<std::min(w*k,left+width+3*k);++x)out->rgba[(std::size_t(y)*w*k+x)*4+3]=0;
        for(int y=0;y<int(text.height);++y)for(int x=0;x<width;++x){
            const int tx=left+x,ty=top+y;if(tx<0||ty<0||tx>=w*k||ty>=h*k)continue;
            const auto* ink=text.rgba.data()+(std::size_t(y)*text.width+std::min(int(text.width)-1,int((x+.5f)/squeeze)))*4;
            // Stored alpha follows the disc convention: 128 is opaque.
            const float a=ink[3]/255.f;if(a<=0)continue;auto* pixel=out->rgba.data()+(std::size_t(ty)*w*k+tx)*4;
            const float under=std::min(1.f,pixel[3]/128.f)*(1-a),total=a+under;
            for(int c=0;c<3;++c)pixel[c]=static_cast<unsigned char>((ink[c]*a+pixel[c]*under)/total);
            pixel[3]=static_cast<unsigned char>(std::min(255.f,total*128));
        }
    }
    return out;
}
void Navigator::preview_italian(const std::function<void(const std::string&,const AssetImage&,const AssetImage&)>& show){
    for(const auto& [path,labels]:italian_labels_){
        const auto source=map_image(path,resources_.asset_directory().read(path));
        if(const auto sheet=italian_sheet(path,*source))show(path,*source,*sheet);
    }
}
Navigator::Navigator(Resources& resources,std::function<void(int,int,int)> post)
    :resources_(resources),post_(std::move(post)){
    load_italian_labels();
    const auto& assets=resources_.asset_directory();
    constexpr auto catalog="ui/maps/japanese/labels.tsv";
    if(!assets.file_exists(catalog))return;
    const auto bytes=assets.read(catalog);
    std::istringstream input(std::string(bytes.begin(),bytes.end()));
    std::string line;
    if(!std::getline(input,line)||line!="LIFELINE_MAP_LABELS\t1")
        throw std::runtime_error("Invalid map label catalog");
    while(std::getline(input,line)){
        std::istringstream row(line);
        std::string member;
        std::array<std::string,2> paths;
        if(!std::getline(row,member,'\t')||!std::getline(row,paths[0],'\t')||
           !std::getline(row,paths[1],'\t')||!row.eof()||!member.starts_with("map_")||member.size()>16||
           paths[0].empty()||paths[1].empty()||!label_paths_.emplace(member,std::move(paths)).second)
            throw std::runtime_error("Invalid map label catalog entry");
    }
}
std::shared_ptr<const AssetImage> Navigator::image(const std::string& name){
    // The original member lookup walks loaded archive slots in load order.
    // Room archives intentionally repeat the shared map ring, so requiring a
    // globally unique member makes an ordinary room transition ambiguous.
    const auto* files=resources_.first_loaded_files(name);if(!files)return {};
    for(const auto& file:*files)if(file.conversion=="rgba-bitmap-v1"||file.conversion=="map-bitmap-v1"){
        image_paths_[name]=file.path;return map_image(name,*file.bytes);
    }
    throw std::runtime_error("Map resource needs installed bitmap conversion: "+name);
}
void Navigator::load(const script::Invocation& c){
    decltype(images_) next{},japanese{};
    const auto& assets=resources_.asset_directory();
    const auto load_label=[&](unsigned slot,const std::string& name){
        if(name.empty())return;
        const auto paths=label_paths_.find(name.substr(0,16));
        if(paths!=label_paths_.end()){
            if(assets.file_exists(paths->second[0]))next[slot]=map_image(name,assets.read(paths->second[0]));
            if(assets.file_exists(paths->second[1]))japanese[slot]=map_image(name,assets.read(paths->second[1]));
        }
        if(!next[slot])next[slot]=image(name);
    };
    constexpr unsigned slots[]{0,1,5,6,7,8};
    for(unsigned i=0;i<6;++i){
        const auto name=script::read_script_string(c,std::trunc(c.arguments[i])*4.f);
        if(slots[i]==5)load_label(slots[i],name);
        else if(!name.empty())next[slots[i]]=image(name);
    }
    load_label(2,"map_01.raw");
    next[3]=image("map_02.raw");
    load_label(4,"map_03.raw");
    images_=std::move(next);
    japanese_labels_=std::move(japanese);
    continuation_.fill({});italian_continuation_={};
    for(std::size_t slot=0;slot<images_.size();++slot)italian_images_[slot]=images_[slot]?italian_sheet(image_paths_[images_[slot]->name],*images_[slot]):nullptr;
    // The guest-ring hall has two authored map sheets. The escape worker
    // continues beyond sheet one's bounds without executing the other
    // branch's 1028 (entry_068 681ec). Retain that original continuation,
    // rather than plotting the second section beyond the first sheet.
    if(images_[0]&&images_[0]->name=="67rouka_02.raw"){
        continuation_[0]=image("67rouka_04.raw");
        continuation_[1]=image("67rouka_03.raw");
        if(continuation_[1])italian_continuation_=italian_sheet(image_paths_[continuation_[1]->name],*continuation_[1]);
    }
}
void Navigator::layout(std::span<const float> values){
    for(float v:values)if(!std::isfinite(v))throw std::runtime_error("Invalid map layout");
    for(unsigned i=0;i<4;++i)if(values[i]<=0||values[i]>4096)throw std::runtime_error("Invalid map dimensions");
    if(values[6]==0)throw std::runtime_error("Invalid map world scale");
    std::copy_n(values.begin(),7,layout_.begin());
}
void Navigator::visible(bool enabled){
    if(enabled){pulse_=.3f;pulse_step_=.025f;state_=2;active_=true;}else state_=3;
}
void Navigator::message(int code){
    if(code==34003){queue_.clear();opacity_=timer_=0;pulse_=.3f;pulse_step_=.025f;state_=0;active_=false;return;}
    if(code==34000||code==34001){if(queue_.size()<16)queue_.push_back(code);}
    // 1665b8 ignores input and the other command-manager broadcasts.
}
bool Navigator::advance(){
    while(!queue_.empty()){visible(queue_.front()==34000);queue_.pop_front();}
    if(state_==0)opacity_=0;
    else if(state_==1)opacity_=1;
    else if(state_==2){opacity_+=.1f;if(opacity_>=1){opacity_=1;state_=1;active_=true;post_(34007,5,1);}}
    else if(state_==3){opacity_-=.1f;if(opacity_<=0){opacity_=0;state_=0;active_=false;}}
    if(state_){pulse_+=pulse_step_;if(pulse_>=1){pulse_=1;pulse_step_=-.025f;}if(pulse_<=.3f){pulse_=.3f;pulse_step_=.025f;}}
    timer_+=1;if(timer_>10)timer_=0;
    return active_;
}
script::Bindings Navigator::bindings(){
    using namespace script;Bindings result;
    result.emplace(1028,Binding{13,0,[this](const Invocation& c){layout(c.arguments.subspan(6));load(c);message(34003);return Reply{false,0};}});
    result.emplace(1029,Binding{7,0,[this](const Invocation& c){layout(c.arguments);return Reply{false,0};}});
    result.emplace(1030,Binding{6,0,[this](const Invocation& c){load(c);return Reply{false,0};}});
    result.emplace(1031,Binding{0,0,[this](const Invocation&){images_.fill({});japanese_labels_.fill({});italian_images_.fill({});continuation_.fill({});opacity_=0;visible(false);return Reply{false,0};}});
    result.emplace(1032,Binding{1,0,[this](const Invocation& c){visible(c.arguments[0]!=0);return Reply{false,0};}});
    result.emplace(1033,Binding{0,0,[this](const Invocation&){return Reply{false,float(state_)};}});
    return result;
}
void Navigator::render(AssetImage& target,math::Vector4 actor)const{
    if(!state_)return;
    if(continuation_[0]&&continuation_[1]&&actor.z>layout_[5]+layout_[1]*layout_[6]/10.f){
        auto next=*this;next.images_[0]=continuation_[0];next.images_[1]=continuation_[1];next.italian_images_[1]=italian_continuation_;next.italian_images_[0]={};next.continuation_.fill({});
        // World mapping from 681ec; use the complete installed label sheet,
        // not that unused branch's smaller label crop.
        next.layout_={109,350,float(continuation_[1]->width),float(continuation_[1]->height),-150,1088.600341796875f,30};
        next.render(target,actor);return;
    }
    for(unsigned i:{0u,1u,2u,3u,4u,5u,6u,8u})if(!images_[i])return;
    if(layout_[0]<=0||layout_[1]<=0||layout_[6]==0)throw std::runtime_error("Map layout has not been initialized");
    const float scale=frame_scale(target);
    const float offset_x=(float(target.width)-640.f*scale)*.5f;
    const float offset_y=(float(target.height)-448.f*scale)*.5f;
    std::vector<int> rows(target.height);std::iota(rows.begin(),rows.end(),0);
    static const auto brightness=[](){std::array<float,256> values{};for(unsigned i=0;i<values.size();++i)values[i]=float(i*76/128);return values;}();
    const auto texture=[&](unsigned index)->const std::shared_ptr<const AssetImage>&{
        if(text_language_==TextLanguage::italian&&italian_images_[index])return italian_images_[index];
        return text_language_==TextLanguage::japanese&&japanese_labels_[index]?japanese_labels_[index]:images_[index];
    };
    const auto sprite=[&](unsigned index,float cx,float cy,float w,float h,float alpha){
        const auto& source=texture(index);
        if(!source)return;
        const float detail=source==italian_images_[index]?float(italian_detail):1.f;
        // A display rectangle may crop the texture or extend beyond its last
        // stored scanline (the authored 80S2rouka map is one row shorter).
        // Only stored texels contribute to the overlay.
        const float left=cx-w*.5f+offset_x/scale,top=cy-h*.5f+offset_y/scale;
        const int x0=std::max(0,int(std::ceil(left*scale))),x1=std::min(int(target.width),int(std::ceil((left+w)*scale)));
        const int y0=std::max(0,int(std::ceil(top*scale))),y1=std::min(int(target.height),int(std::ceil((top+h)*scale)));
        if(x0>=x1||y0>=y1)return;
        std::vector<unsigned> columns;columns.reserve(x1-x0);for(int x=x0;x<x1;++x)columns.push_back(unsigned(std::clamp((float(x)/scale-left)*detail,0.f,w*detail-1)));
        std::array<float,256> opacity;for(unsigned i=0;i<opacity.size();++i)opacity[i]=std::clamp(float(i)/128.f*alpha,0.f,1.f);
        const auto raster_row=[&](int y){const auto sy=unsigned(std::clamp((float(y)/scale-top)*detail,0.f,h*detail-1));if(sy>=source->height)return;
            const auto* input=source->rgba.data()+std::size_t(sy)*source->width*4;auto* output=target.rgba.data()+std::size_t(y)*target.width*4;
            for(int x=x0;x<x1;++x){const auto sx=columns[x-x0];if(sx>=source->width)continue;const auto* s=input+sx*4;const float a=opacity[s[3]];if(a==0)continue;auto* d=output+x*4;
                for(unsigned k=0;k<3;++k)d[k]=static_cast<unsigned char>(std::clamp(float(d[k])+(brightness[s[k]]-d[k])*a,0.f,255.f));
            }
        };
        // Finish each layer before the next; independent rows keep overlap and
        // byte-domain blending identical while sharing the work across cores.
        if(std::size_t(x1-x0)*(y1-y0)>=65536)std::for_each(std::execution::par,rows.begin()+y0,rows.begin()+y1,raster_row);
        else for(int y=y0;y<y1;++y)raster_row(y);
    };
    // The Italian names are meant to be read and spoken: show them brighter.
    sprite(0,402,252,layout_[0],layout_[1],opacity_*(text_language_==TextLanguage::italian&&italian_images_[0]?.9f:.5f));
    sprite(1,402,252,std::trunc(layout_[2]),std::trunc(layout_[3]),opacity_*(text_language_==TextLanguage::italian&&italian_images_[1]?.9f:.5f));
    // Eight-sector additive marker, centered on Rio's authored world position.
    const float px=402-layout_[0]*.5f+(actor.x-layout_[4])*10/layout_[6]+offset_x/scale,py=252-layout_[1]*.5f+(actor.z-layout_[5])*10/layout_[6]+offset_y/scale;
    const float center_alpha=(timer_/10*.5f+.5f)*opacity_;
    for(int y=std::max(0,int(std::floor((py-10)*scale)));y<std::min(int(target.height),int(std::ceil((py+10)*scale)));++y)for(int x=std::max(0,int(std::floor((px-10)*scale)));x<std::min(int(target.width),int(std::ceil((px+10)*scale)));++x){
        const float dx=std::abs(float(x)/scale-px),dy=std::abs(float(y)/scale-py),radius=std::max(dx,dy)+.41421356237f*std::min(dx,dy);
        if(radius>=10)continue;const float a=(1-radius/10)*center_alpha;auto* d=target.rgba.data()+(y*target.width+x)*4;
        for(unsigned k=0;k<3;++k){const float color=128.f+(k==2?(25.f-128.f)*(radius/10):0.f);d[k]=static_cast<unsigned char>(std::min(255.f,d[k]+color*a));}
    }
    sprite(2,106,249,140,367,opacity_);sprite(3,427,16,412,19,opacity_);sprite(4,498,45,272,29,opacity_);
    sprite(5,536,45,float(images_[5]->width),float(images_[5]->height),opacity_*.5f);
    sprite(7,89,159,94,92,opacity_*.5f);sprite(6,89,159,94,92,opacity_*.5f*pulse_);sprite(8,106,304,109,103,opacity_*.5f);
}
}
