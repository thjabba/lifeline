#pragma once
#include "rendering/image.hpp"
#include <string_view>

namespace lifeline::platform {
// Rasterizes centred UTF-8 lines with an outline using a system font.
// The RGBA result is straight alpha and only as large as the visible text.
AssetImage rasterize_text(std::string_view utf8,float pixel_size,unsigned max_width,unsigned rgb=0xf5f5f0);
}
