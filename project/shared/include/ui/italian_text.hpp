#pragma once
#include "assets/asset_directory.hpp"
#include "rendering/image.hpp"
#include <span>
#include <string>
#include <string_view>

namespace lifeline {
class FlashMovie;
// Italian replacements for the texts the game draws. The table is a UTF-8 file
// (data/italian/texts.tsv: English, Italian; "\n" marks a line break).
void load_italian_texts(const AssetDirectory&);
void italian_texts(bool enabled);
bool italian_texts_enabled();
// Exact replacement in the game's single-byte encoding, or empty.
std::string italian_text(std::string_view english);
// Same lookup regardless of the active language (the settings pages preview it).
std::string italian_table_text(std::string_view english);
// Inventory and keyword names: translated and fitted to the list boxes.
std::string italian_list_name(const std::string& label);
// The tutorial types its messages out: translate finished and partial lines.
std::string italian_typed_text(const std::string& english);
// UTF-8 to the encoding used by the game fonts (accents take 0xA1..0xAC).
std::string italian_encoding(std::string_view utf8);
// Italian picture for an authored texture record, or null (data/italian/art.bin).
const AssetImage* italian_art(std::span<const unsigned char> record);
// Adds the accented letters missing from the authored fonts.
void add_italian_glyphs(FlashMovie&);
}
