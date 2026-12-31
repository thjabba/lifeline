#include "speech/italian_model.hpp"
#include <algorithm>
#include <array>
#include <cmath>
#include <complex>
#include <numbers>
#include <stdexcept>
#include <string>
#ifdef _WIN32
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <dlfcn.h>
#endif
#include "onnxruntime_c_api.h"

namespace lifeline {
namespace {
constexpr int transform=512,window=400,hop=160,bands=80,bins=transform/2+1;
struct Tables {
    std::array<double,transform> hann{};
    std::vector<std::array<float,bins>> filters=std::vector<std::array<float,bins>>(bands);
    std::array<std::complex<double>,transform/2> turns;
    std::array<int,transform> order{};
    Tables(){
        for(int i=0;i<window;++i)hann[(transform-window)/2+i]=.5-.5*std::cos(2*std::numbers::pi*i/(window-1));
        // Slaney mel scale: linear below 1 kHz, logarithmic above.
        const auto mel=[](double f){return f<1000?f*3/200:15+std::log(f/1000)*27/std::log(6.4);};
        const auto hertz=[](double m){return m<15?m*200/3:1000*std::exp((m-15)*std::log(6.4)/27);};
        std::array<double,bands+2> point{};for(int i=0;i<bands+2;++i)point[i]=hertz(mel(8000)*i/(bands+1));
        for(int b=0;b<bands;++b)for(int k=0;k<bins;++k){
            const double f=8000.*k/(bins-1),up=(f-point[b])/(point[b+1]-point[b]),down=(point[b+2]-f)/(point[b+2]-point[b+1]);
            filters[b][k]=float(std::max(0.,std::min(up,down))*2/(point[b+2]-point[b]));
        }
        for(int i=0;i<transform/2;++i)turns[i]=std::polar(1.,-2*std::numbers::pi*i/transform);
        for(int i=1,j=0;i<transform;++i){int bit=transform>>1;for(;j&bit;bit>>=1)j^=bit;j^=bit;order[i]=j;}
    }
};
void fourier(std::array<std::complex<double>,transform>& x,const Tables& tables){
    for(int i=1;i<transform;++i)if(i<tables.order[i])std::swap(x[i],x[tables.order[i]]);
    for(int size=2;size<=transform;size<<=1)for(int first=0;first<transform;first+=size)for(int k=0;k<size/2;++k){
        const auto a=x[first+k],b=x[first+k+size/2]*tables.turns[k*(transform/size)];x[first+k]=a+b;x[first+k+size/2]=a-b;
    }
}
}
std::vector<float> italian_log_mel(std::span<const float> input,int& frames){
    static const Tables tables;
    frames=int(input.size())/hop;if(frames<2)throw std::runtime_error("Speech capture is too short");
    std::vector<double> samples(input.size()+transform,0.);
    for(std::size_t i=0;i<input.size();++i)samples[i+transform/2]=input[i]-(i?.97*input[i-1]:0.);
    std::vector<float> result(std::size_t(bands)*frames);
    std::array<std::complex<double>,transform> x;std::array<float,bins> power{};
    for(int t=0;t<frames;++t){
        for(int i=0;i<transform;++i)x[i]=samples[std::size_t(t)*hop+i]*tables.hann[i];
        fourier(x,tables);for(int k=0;k<bins;++k)power[k]=float(std::norm(x[k]));
        for(int b=0;b<bands;++b){double sum=0;for(int k=0;k<bins;++k)sum+=double(power[k])*tables.filters[b][k];result[std::size_t(b)*frames+t]=float(std::log(sum+std::pow(2.,-24)));}
    }
    for(int b=0;b<bands;++b){
        auto* row=result.data()+std::size_t(b)*frames;double mean=0,spread=0;
        for(int t=0;t<frames;++t)mean+=row[t];mean/=frames;
        for(int t=0;t<frames;++t)spread+=(row[t]-mean)*(row[t]-mean);spread=std::sqrt(spread/(frames-1))+1e-5;
        for(int t=0;t<frames;++t)row[t]=float((row[t]-mean)/spread);
    }
    return result;
}
struct ItalianModel::Impl {
    void* library=nullptr;const OrtApi* api=nullptr;
    OrtEnv* environment=nullptr;OrtSession* session=nullptr;OrtMemoryInfo* memory=nullptr;
    int pieces=0;
    void check(OrtStatus* status)const{
        if(!status)return;
        const std::string message=api->GetErrorMessage(status);api->ReleaseStatus(status);
        throw std::runtime_error("Italian speech model: "+message);
    }
    ~Impl(){
        if(api){if(session)api->ReleaseSession(session);if(memory)api->ReleaseMemoryInfo(memory);if(environment)api->ReleaseEnv(environment);}
        // The runtime keeps worker threads alive: leave its library loaded.
    }
};
ItalianModel::ItalianModel(const std::filesystem::path& runtime,const std::filesystem::path& model,int threads):impl_(std::make_unique<Impl>()){
    using Entry=const OrtApiBase*(ORT_API_CALL*)();Entry entry=nullptr;
#ifdef _WIN32
    // Always the copy beside the game, never another one found on the PC.
    const auto library=LoadLibraryExW(std::filesystem::absolute(runtime).c_str(),nullptr,LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR|LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);
    if(library)entry=reinterpret_cast<Entry>(reinterpret_cast<void*>(GetProcAddress(library,"OrtGetApiBase")));
    impl_->library=library;
#else
    impl_->library=dlopen(std::filesystem::absolute(runtime).c_str(),RTLD_NOW);
    if(impl_->library)entry=reinterpret_cast<Entry>(dlsym(impl_->library,"OrtGetApiBase"));
#endif
    if(!entry)throw std::runtime_error("Italian speech runtime not found: "+runtime.filename().string());
    auto& self=*impl_;self.api=entry()->GetApi(ORT_API_VERSION);
    if(!self.api)throw std::runtime_error("Italian speech runtime version mismatch");
    self.check(self.api->CreateEnv(ORT_LOGGING_LEVEL_ERROR,"lifeline",&self.environment));
    self.check(self.api->DisableTelemetryEvents(self.environment));
    OrtSessionOptions* options=nullptr;self.check(self.api->CreateSessionOptions(&options));
    struct Release {const OrtApi* api;OrtSessionOptions* value;~Release(){api->ReleaseSessionOptions(value);}}release{self.api,options};
    self.check(self.api->SetIntraOpNumThreads(options,threads));self.check(self.api->SetInterOpNumThreads(options,1));
    // Idle workers must not spin: the game needs those cores between commands.
    self.check(self.api->AddSessionConfigEntry(options,"session.intra_op.allow_spinning","0"));
    self.check(self.api->SetSessionGraphOptimizationLevel(options,ORT_ENABLE_ALL));
    self.check(self.api->CreateSession(self.environment,model.c_str(),options,&self.session));
    self.check(self.api->CreateCpuMemoryInfo(OrtArenaAllocator,OrtMemTypeDefault,&self.memory));
}
ItalianModel::~ItalianModel()=default;
int ItalianModel::pieces()const{return impl_->pieces;}
std::vector<float> ItalianModel::run(std::span<const float> samples,int& frames)const{
    int columns=0;auto features=italian_log_mel(samples,columns);return run_bands(std::move(features),columns,frames);
}
std::vector<float> ItalianModel::run_bands(std::vector<float> features,int columns,int& frames)const{
    auto& self=*impl_;const auto* api=self.api;
    const std::array<std::int64_t,3> shape{1,bands,columns};const std::array<std::int64_t,1> one{1};std::int64_t length=columns;
    struct Value {const OrtApi* api;OrtValue* value=nullptr;~Value(){if(value)api->ReleaseValue(value);}}audio{api},size{api},output{api};
    self.check(api->CreateTensorWithDataAsOrtValue(self.memory,features.data(),features.size()*sizeof(float),shape.data(),shape.size(),ONNX_TENSOR_ELEMENT_DATA_TYPE_FLOAT,&audio.value));
    self.check(api->CreateTensorWithDataAsOrtValue(self.memory,&length,sizeof(length),one.data(),one.size(),ONNX_TENSOR_ELEMENT_DATA_TYPE_INT64,&size.value));
    const char* inputs[]{"audio_signal","length"};const char* outputs[]{"logprobs"};const OrtValue* values[]{audio.value,size.value};
    self.check(api->Run(self.session,nullptr,inputs,values,2,outputs,1,&output.value));
    OrtTensorTypeAndShapeInfo* info=nullptr;self.check(api->GetTensorTypeAndShape(output.value,&info));
    std::array<std::int64_t,3> dimensions{};std::size_t rank=0;auto* status=api->GetDimensionsCount(info,&rank);
    if(!status&&rank==3)status=api->GetDimensions(info,dimensions.data(),3);
    api->ReleaseTensorTypeAndShapeInfo(info);self.check(status);
    if(rank!=3||dimensions[0]!=1||dimensions[1]<=0||dimensions[2]<=0)throw std::runtime_error("Italian speech model: unexpected output");
    float* data=nullptr;self.check(api->GetTensorMutableData(output.value,reinterpret_cast<void**>(&data)));
    frames=int(dimensions[1]);self.pieces=int(dimensions[2]);
    return {data,data+std::size_t(frames)*std::size_t(self.pieces)};
}
}
