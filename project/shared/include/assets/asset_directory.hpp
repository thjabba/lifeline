#pragma once
#include "core/bytes.hpp"
#include <filesystem>
#include <string_view>

namespace lifeline {
// The Italian texts and voice lists: this trial copy's own (../italian, next to
// cervello and stanze) if there, otherwise those of the installed game.
std::filesystem::path italian_folder(const std::filesystem::path& data);
// The same for the English lines and voice lists of the free Rio: ../english or data/english.
std::filesystem::path english_folder(const std::filesystem::path& data);
// Individual external files. Manifest provenance is separate from runtime data;
// artists and developers can replace files without rebuilding the executable.
class AssetDirectory {
    std::filesystem::path root_,italian_,english_;
    std::filesystem::path location(const std::string&)const;
public:
    explicit AssetDirectory(const std::filesystem::path&);
    std::filesystem::path resolve(const std::string& logical_path) const;
    bool file_exists(const std::string& logical_path)const;
    Bytes read(const std::string& logical_path) const;
    std::size_t verify_readable() const;
};
}
