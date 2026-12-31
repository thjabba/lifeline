#pragma once
#include <cstdint>
#include <filesystem>
#include <memory>
#include <span>
#include <vector>

namespace lifeline {
// Italian acoustic model (NVIDIA FastConformer, CTC output) run on the CPU
// through ONNX Runtime. It turns speech into letter-piece probabilities; the
// phrase search over the commands of the current scene is a separate step.
class ItalianModel {
    struct Impl;
    std::unique_ptr<Impl> impl_;
public:
    ItalianModel(const std::filesystem::path& runtime,const std::filesystem::path& model,int threads);
    ~ItalianModel();
    // Natural-log probabilities, pieces() values for each 80 ms frame.
    std::vector<float> run(std::span<const float> samples16000,int& frames)const;
    // The same, from ready-made log-mel bands (80 rows of columns values).
    std::vector<float> run_bands(std::vector<float> bands80,int columns,int& frames)const;
    int pieces()const;
};
// 80 normalized log-mel bands (band-major) for every 10 ms, as in NVIDIA NeMo.
std::vector<float> italian_log_mel(std::span<const float> samples16000,int& frames);
}
