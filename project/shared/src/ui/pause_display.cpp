#include "ui/pause_display.hpp"
#include "ui/font.hpp"
#include "ui/menu_text.hpp"
#include "platform/text_raster.hpp"
#include <SDL3/SDL.h>
#include <algorithm>
#include <array>
#include <vector>
namespace lifeline {
namespace {void check(bool b){if(!b)throw std::runtime_error(SDL_GetError());}}
struct PauseDisplay::Impl {
    SDL_Renderer* renderer;
    using Texture=std::unique_ptr<SDL_Texture,decltype(&SDL_DestroyTexture)>;
    using Surface=std::unique_ptr<SDL_Surface,decltype(&SDL_DestroySurface)>;
    std::vector<Texture> textures;
    std::vector<Texture> japanese;
    Texture settings{nullptr,SDL_DestroyTexture};
    Texture japanese_settings{nullptr,SDL_DestroyTexture};
    // Italian sheets: the authored frames enlarged, with captions drawn on top.
    static constexpr int detail=3;
    std::vector<Texture> italian;
    Texture italian_settings{nullptr,SDL_DestroyTexture};
    Texture texture(SDL_Surface* image){
        Texture result(SDL_CreateTextureFromSurface(renderer,image),SDL_DestroyTexture);check(bool(result));
        check(SDL_SetTextureBlendMode(result.get(),SDL_BLENDMODE_BLEND));check(SDL_SetTextureScaleMode(result.get(),SDL_SCALEMODE_LINEAR));return result;
    }
    void settings_row(SDL_Surface* original){
        // Reuse the authored Continue frame and glyphs at their original size,
        // baseline and spacing. This also preserves their teal and dark shadow.
        Surface row(SDL_CreateSurface(250,21,SDL_PIXELFORMAT_RGBA32),SDL_DestroySurface);check(bool(row));
        check(SDL_SetSurfaceBlendMode(original,SDL_BLENDMODE_NONE));
        SDL_Rect frame{37,36,250,21};check(SDL_BlitSurface(original,&frame,row.get(),nullptr));
        SDL_Rect caption{73,3,104,16};check(SDL_FillSurfaceRect(row.get(),&caption,0));

        // The pause captions contain E, T, I, N and G, but no S. Extend their
        // 11x15, two-pixel stroke alphabet with S and the same one-pixel shadow.
        constexpr std::array<const char*,15> s{
            "  #######  "," ######### ","###     ###","##       ##",
            "##         ","###        "," ########  ","  ######## ",
            "        ###","         ##","         ##","##       ##",
            "###     ###"," ######### ","  #######  "};
        Surface letter(SDL_CreateSurface(12,16,SDL_PIXELFORMAT_RGBA32),SDL_DestroySurface);check(bool(letter));
        check(SDL_FillSurfaceRect(letter.get(),nullptr,0));check(SDL_SetSurfaceBlendMode(letter.get(),SDL_BLENDMODE_NONE));
        const auto pixel=[](SDL_Surface* image,int x,int y){return static_cast<unsigned char*>(image->pixels)+y*image->pitch+x*4;};
        for(int y=0;y<15;++y)for(int x=0;x<11;++x)if(s[y][x]=='#')std::copy_n(pixel(original,213,40),4,pixel(letter.get(),x+1,y+1));
        for(int y=0;y<15;++y)for(int x=0;x<11;++x)if(s[y][x]=='#')std::copy_n(pixel(original,202,39),4,pixel(letter.get(),x,y));

        constexpr std::array<SDL_Rect,8> glyphs{{
            {0,0,12,16},{202,39,12,16},{152,39,12,16},{152,39,12,16},
            {166,39,6,16},{138,39,12,16},{72,77,12,16},{0,0,12,16}}};
        int x=73;
        for(unsigned i=0;i<glyphs.size();++i){
            SDL_Rect destination{x,3,0,0};
            check(SDL_BlitSurface(i==0 || i==7?letter.get():original,&glyphs[i],row.get(),&destination));
            x+=glyphs[i].w+2;
        }
        settings=texture(row.get());
    }
    void paint_label(SDL_Surface* surface,const Font& font,const char* english,SDL_Rect bounds){
        const auto image=font.label(japanese_menu_text(english),unsigned(bounds.w),unsigned(bounds.h),{62,196,178});
        Surface glyphs(SDL_CreateSurfaceFrom(bounds.w,bounds.h,SDL_PIXELFORMAT_RGBA32,
                                              const_cast<unsigned char*>(image.rgba.data()),bounds.w*4),SDL_DestroySurface);
        check(bool(glyphs));
        check(SDL_SetSurfaceBlendMode(glyphs.get(),SDL_BLENDMODE_NONE));
        check(SDL_BlitSurface(glyphs.get(),nullptr,surface,&bounds));
    }
    void localized_pause(SDL_Surface* original,unsigned image,const Font& font){
        Surface sheet(SDL_ConvertSurface(original,SDL_PIXELFORMAT_RGBA32),SDL_DestroySurface);
        check(bool(sheet));
        if(image==1){
            paint_label(sheet.get(),font,"Operating system is suspending now.",{0,3,320,24});
            paint_label(sheet.get(),font,"CONTINUE",{64,37,192,19});
            paint_label(sheet.get(),font,"RETURN TO TITLE",{64,75,192,19});
            Surface row(SDL_CreateSurface(250,21,SDL_PIXELFORMAT_RGBA32),SDL_DestroySurface);check(bool(row));
            SDL_Rect frame{37,36,250,21};
            check(SDL_SetSurfaceBlendMode(sheet.get(),SDL_BLENDMODE_NONE));
            check(SDL_BlitSurface(sheet.get(),&frame,row.get(),nullptr));
            paint_label(row.get(),font,"SETTINGS",{27,1,192,19});
            japanese_settings=texture(row.get());
        }else{
            paint_label(sheet.get(),font,"INFORMATION",{67,14,111,22});
            paint_label(sheet.get(),font,"Return to title?",{60,44,280,24});
            paint_label(sheet.get(),font,"All unsaved data will be lost.",{60,68,280,25});
            paint_label(sheet.get(),font,"OK",{54,105,108,19});
            paint_label(sheet.get(),font,"CANCEL",{224,105,105,19});
        }
        japanese.push_back(texture(sheet.get()));
    }
    void paint_italian(SDL_Surface* surface,const char* text,SDL_Rect bounds){
        bounds={bounds.x*detail,bounds.y*detail,bounds.w*detail,bounds.h*detail};
        check(SDL_FillSurfaceRect(surface,&bounds,0));
        auto image=platform::rasterize_text(text,float(bounds.h)*.86f,4000,0x3ec4b2);
        const float fit=std::min({1.f,float(bounds.w)/float(image.width),float(bounds.h)/float(image.height)});
        Surface glyphs(SDL_CreateSurfaceFrom(int(image.width),int(image.height),SDL_PIXELFORMAT_RGBA32,image.rgba.data(),int(image.width)*4),SDL_DestroySurface);check(bool(glyphs));
        check(SDL_SetSurfaceBlendMode(glyphs.get(),SDL_BLENDMODE_NONE));
        SDL_Rect place{0,0,int(float(image.width)*fit),int(float(image.height)*fit)};
        place.x=bounds.x+(bounds.w-place.w)/2;place.y=bounds.y+(bounds.h-place.h)/2;
        check(SDL_BlitSurfaceScaled(glyphs.get(),nullptr,surface,&place,SDL_SCALEMODE_LINEAR));
    }
    void italian_pause(SDL_Surface* original,unsigned image){
        Surface sheet(SDL_ScaleSurface(original,original->w*detail,original->h*detail,SDL_SCALEMODE_LINEAR),SDL_DestroySurface);check(bool(sheet));
        if(image==1){
            paint_italian(sheet.get(),"Gioco in pausa",{0,3,320,24});
            paint_italian(sheet.get(),"CONTINUA",{64,37,192,19});
            Surface row(SDL_CreateSurface(250*detail,21*detail,SDL_PIXELFORMAT_RGBA32),SDL_DestroySurface);check(bool(row));
            SDL_Rect frame{37*detail,36*detail,250*detail,21*detail};
            check(SDL_SetSurfaceBlendMode(sheet.get(),SDL_BLENDMODE_NONE));check(SDL_BlitSurface(sheet.get(),&frame,row.get(),nullptr));
            paint_italian(row.get(),"IMPOSTAZIONI",{27,1,192,19});italian_settings=texture(row.get());
            paint_italian(sheet.get(),"TORNA AL TITOLO",{64,75,192,19});
        }else{
            paint_italian(sheet.get(),"ATTENZIONE",{67,14,111,22});
            paint_italian(sheet.get(),"Tornare al titolo?",{60,44,280,24});
            paint_italian(sheet.get(),"I dati non salvati andranno persi.",{60,68,280,25});
            paint_italian(sheet.get(),"OK",{54,105,108,19});
            paint_italian(sheet.get(),"ANNULLA",{224,105,105,19});
        }
        italian.push_back(texture(sheet.get()));
    }
    Impl(const AssetDirectory& assets,SDL_Renderer* r):renderer(r){
        const auto font=Font::installed(assets)?std::make_unique<Font>(assets):nullptr;
        for(unsigned i=1;i<=4;++i){
            const auto bytes=assets.read("ui/pause/pause0"+std::to_string(i)+".bmp");
            auto* io=SDL_IOFromConstMem(bytes.data(),bytes.size());check(bool(io));
            std::unique_ptr<SDL_Surface,decltype(&SDL_DestroySurface)> raw(SDL_LoadBMP_IO(io,true),SDL_DestroySurface);check(bool(raw));
            std::unique_ptr<SDL_Surface,decltype(&SDL_DestroySurface)> image(SDL_ConvertSurface(raw.get(),SDL_PIXELFORMAT_RGBA32),SDL_DestroySurface);check(bool(image));
            for(int y=0;y<image->h;++y)for(int x=0;x<image->w;++x){auto* pixel=static_cast<unsigned char*>(image->pixels)+y*image->pitch+x*4;pixel[3]=static_cast<unsigned char>(std::min(255u,unsigned(pixel[3])*2));}
            if(i==1)settings_row(image.get());
            if(i<=2)italian_pause(image.get(),i);
            if(font&&i<=2)localized_pause(image.get(),i,*font);
            textures.push_back(texture(image.get()));
        }
    }
    Texture goal_image{nullptr,SDL_DestroyTexture};std::string goal_text;float goal_size=0;int goal_width=0,goal_height=0;
    void goal(const std::string& text){
        // In output pixels, as the subtitles: sharp in any window. It ends just above the panel.
        int w=0,h=0;check(SDL_SetRenderLogicalPresentation(renderer,0,0,SDL_LOGICAL_PRESENTATION_DISABLED));check(SDL_GetRenderOutputSize(renderer,&w,&h));
        const float scale=std::min(w/640.f,h/448.f),size=std::max(12.f,16.f*scale);
        if(w>0&&h>0&&(!goal_image||goal_text!=text||goal_size!=size)){
            const auto image=platform::rasterize_text(text,size,unsigned(520*scale),0xa8c8c0);
            goal_image.reset(SDL_CreateTexture(renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,int(image.width),int(image.height)));check(bool(goal_image));
            check(SDL_UpdateTexture(goal_image.get(),nullptr,image.rgba.data(),int(image.width*4)));check(SDL_SetTextureBlendMode(goal_image.get(),SDL_BLENDMODE_BLEND));
            goal_text=text;goal_size=size;goal_width=int(image.width);goal_height=int(image.height);
        }
        const SDL_FRect target{(w-goal_width)*.5f,std::max(0.f,h*.5f+(96-224)*scale-goal_height),float(goal_width),float(goal_height)};
        if(goal_image)check(SDL_RenderTexture(renderer,goal_image.get(),nullptr,&target));
        check(SDL_SetRenderLogicalPresentation(renderer,640,448,SDL_LOGICAL_PRESENTATION_LETTERBOX));
    }
    void sprite(unsigned image,SDL_FRect source,SDL_FRect destination,float alpha=1,bool localize=false,bool in_italian=false){
        in_italian=in_italian&&image<italian.size();
        auto* selected=(in_italian?italian[image]:localize&&image<japanese.size()?japanese[image]:textures[image]).get();
        if(in_italian)source={source.x*detail,source.y*detail,source.w*detail,source.h*detail};
        check(SDL_SetTextureAlphaModFloat(selected,std::clamp(alpha,0.f,1.f)));
        check(SDL_RenderTexture(renderer,selected,&source,&destination));
    }
};
PauseDisplay::PauseDisplay(const AssetDirectory& a,SDL_Renderer* r):impl_(std::make_unique<Impl>(a,r)){}
PauseDisplay::~PauseDisplay()=default;
void PauseDisplay::render(const Pause& p,TextLanguage language,const std::string& goal){
    if(!p.active())return;auto& d=*impl_;
    int width=0,height=0;SDL_RendererLogicalPresentation mode;
    check(SDL_GetRenderLogicalPresentation(d.renderer,&width,&height,&mode));
    // Presentation leaves the renderer in output-pixel coordinates. Dim the
    // complete output, then draw authored sprites in the centered HUD space.
    check(SDL_SetRenderLogicalPresentation(d.renderer,0,0,SDL_LOGICAL_PRESENTATION_DISABLED));
    check(SDL_SetRenderDrawBlendMode(d.renderer,SDL_BLENDMODE_BLEND));check(SDL_SetRenderDrawColor(d.renderer,0,0,0,128));check(SDL_RenderFillRect(d.renderer,nullptr));
    check(SDL_SetRenderLogicalPresentation(d.renderer,640,448,SDL_LOGICAL_PRESENTATION_LETTERBOX));
    const bool localize=language==TextLanguage::japanese&&!d.japanese.empty(),italian=language==TextLanguage::italian;
    d.sprite(0,{0,0,320,63},{160,104,320,63},1,localize,italian);
    d.sprite(0,{0,63,320,33},{160,205,320,33},1,localize,italian);
    if(!goal.empty())d.goal((italian?"Obiettivo: ":"Objective: ")+goal);
    SDL_FRect settings{197,178,250,21};
    check(SDL_RenderTexture(d.renderer,(italian?d.italian_settings:localize?d.japanese_settings:d.settings).get(),nullptr,&settings));
    if(p.state()==1)d.sprite(1,{0,0,384,128},{128,244,384,128},1,localize,italian);
    d.sprite(2,{0,0,256,16},{192,130+38.f*p.selection(),256,32},p.state()==1?1:p.pulse());
    if(p.state()==1)d.sprite(3,{0,0,160,32},{156+168.f*p.confirmation(),342,160,32},p.pulse());
    check(SDL_SetRenderLogicalPresentation(d.renderer,width,height,mode));
}
}
