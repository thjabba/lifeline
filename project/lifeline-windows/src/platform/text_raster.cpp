#include "platform/text_raster.hpp"
#define NOMINMAX
#include <windows.h>
#include <objidl.h>
#include <algorithm>
#include <memory>
#include <stdexcept>
namespace Gdiplus {using std::max;using std::min;}
#include <gdiplus.h>

namespace lifeline::platform {
namespace {
struct Library {
    ULONG_PTR token=0;
    Library(){Gdiplus::GdiplusStartupInput input;if(Gdiplus::GdiplusStartup(&token,&input,nullptr)!=Gdiplus::Ok)throw std::runtime_error("Cannot start the text rasterizer");}
};
std::wstring wide(std::string_view text){
    if(text.empty())return {};
    const int size=MultiByteToWideChar(CP_UTF8,0,text.data(),int(text.size()),nullptr,0);
    std::wstring result(std::size_t(size),0);MultiByteToWideChar(CP_UTF8,0,text.data(),int(text.size()),result.data(),size);return result;
}
}
AssetImage rasterize_text(std::string_view utf8,float pixel_size,unsigned max_width,unsigned rgb){
    using namespace Gdiplus;
    // Process lifetime: GDI+ objects are only created inside this function.
    static Library library;
    const auto text=wide(utf8);
    std::unique_ptr<FontFamily> family;
    for(const auto* name:{L"Segoe UI Semibold",L"Segoe UI",L"Arial"}){family=std::make_unique<FontFamily>(name);if(family->IsAvailable())break;}
    StringFormat format(StringFormat::GenericTypographic());
    format.SetAlignment(StringAlignmentCenter);format.SetFormatFlags(format.GetFormatFlags()&~StringFormatFlagsNoWrap);
    const float outline=std::max(2.f,pixel_size*.17f),margin=outline+1;
    GraphicsPath path;
    path.AddString(text.c_str(),int(text.size()),family.get(),FontStyleRegular,pixel_size,RectF(margin,margin,float(max_width)-2*margin,pixel_size*8),&format);
    RectF bounds;path.GetBounds(&bounds);
    const auto width=unsigned(std::max(1.f,std::ceil(bounds.Width+2*margin))),height=unsigned(std::max(1.f,std::ceil(bounds.Height+2*margin)));
    Matrix move;move.Translate(margin-bounds.X,margin-bounds.Y);path.Transform(&move);
    AssetImage image{"text",width,height,Bytes(std::size_t(width)*height*4)};
    Bitmap bitmap(int(width),int(height),PixelFormat32bppARGB);
    {
        Graphics graphics(&bitmap);graphics.SetSmoothingMode(SmoothingModeAntiAlias);graphics.Clear(Color(0,0,0,0));
        Pen pen(Color(235,0,0,0),outline*2);pen.SetLineJoin(LineJoinRound);graphics.DrawPath(&pen,&path);
        SolidBrush brush(Color(255,BYTE(rgb>>16),BYTE(rgb>>8),BYTE(rgb)));graphics.FillPath(&brush,&path);
    }
    BitmapData data{};Rect area(0,0,int(width),int(height));
    if(bitmap.LockBits(&area,ImageLockModeRead,PixelFormat32bppARGB,&data)!=Ok)throw std::runtime_error("Cannot read rasterized text");
    for(unsigned y=0;y<height;++y){
        const auto* source=static_cast<const unsigned char*>(data.Scan0)+std::ptrdiff_t(y)*data.Stride;auto* target=image.rgba.data()+std::size_t(y)*width*4;
        for(unsigned x=0;x<width;++x){target[x*4]=source[x*4+2];target[x*4+1]=source[x*4+1];target[x*4+2]=source[x*4];target[x*4+3]=source[x*4+3];}
    }
    bitmap.UnlockBits(&data);
    return image;
}
}
