#include "speech/italian_backend.hpp"
#include "assets/asset_directory.hpp"
#include "speech/italian_model.hpp"
#include "speech/task.hpp"
#include "frasi_ctc.h"
#include "frasi_ctc_nuovo.h"
#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <initializer_list>
#include <iostream>
#include <iterator>
#include <map>
#include <sstream>
#include <stdexcept>
#include <thread>

namespace lifeline {
std::filesystem::path ItalianSpeechFiles::list(const std::string& context)const{
    const auto name=context.substr(0,context.rfind('.'))+".tsv";std::error_code error;
    if(!room.empty()&&std::filesystem::is_regular_file(room/name,error))return room/name;
    if(scene>0){auto number=std::to_string(scene);while(number.size()<3)number='0'+number;if(auto own=commands/(number+"-"+name);std::filesystem::is_regular_file(own,error))return own;}
    return commands/name;
}
bool ItalianSpeechFiles::installed()const{
    std::error_code error;
    return std::filesystem::is_regular_file(runtime,error)&&std::filesystem::is_regular_file(model,error)&&std::filesystem::is_regular_file(pieces,error);
}
bool ItalianSpeechFiles::covers(const std::string& context)const{
    std::error_code error;return !context.empty()&&installed()&&std::filesystem::is_regular_file(list(context),error);
}
ItalianSpeechFiles italian_speech_files(const std::filesystem::path& data,const std::filesystem::path& application,std::string language){
    if(const char* set=std::getenv("LIFELINE_ASCOLTO"))language=set; // Only for the tests: "en" or "it".
    auto root=italian_folder(data);if(language=="en")root=root.parent_path()/"english";
    return {application/"onnxruntime.dll",root/"voice"/"model.int8.onnx",root/"voice"/"vocab.txt",root/"commands",{},0,language};
}
namespace {
// Small letters and apostrophes only, one word at a time: "Don't open it." -> don't open it
std::vector<std::string> english_words(const std::string& text){
    std::vector<std::string> words;std::string word;
    for(const char c:text+' '){
        if((c>='a'&&c<='z')||c=='\'')word+=c;else if(c>='A'&&c<='Z')word+=char(c+32);else if(!word.empty()){words.push_back(word);word.clear();}
    }
    return words;
}
bool one_of(const std::string& word,std::initializer_list<const char*> list){return std::any_of(list.begin(),list.end(),[&](const char* w){return word==w;});}
}
// The English order looks like many other things: "read the magazine" is one, "you
// read the magazine", "to read the magazine" and "Gino read the magazine" are not, and
// a short word more costs little to the phrase search. So the words before and after
// the phrase must be those that go with an order (the P, M, S and C rows of the lists).
bool english_not_an_order(const std::string& heard,const std::string& phrase,double sound){
    const auto words=english_words(heard),wanted=english_words(phrase);if(words.empty()||wanted.empty())return false;
    std::size_t at=0;const auto word=[&](std::size_t i){return i<words.size()?words[i]:std::string();};
    const auto starts=[&](std::size_t i){for(std::size_t k=0;k<wanted.size()&&k<2;++k)if(word(i+k)!=wanted[k])return false;return true;};
    while(at<words.size()&&!starts(at)){
        const auto w=words[at],next=word(at+1);
        if(one_of(w,{"rio","hey","hi","hello","ok","okay","please","yes","yeah","yep","sure","no","so","then","now","alright","well","sorry","but","and","thanks","first","quick","quickly","hurry","uh","um","oh","ah","great","good","perfect","fine","just","listen","wait","actually","maybe"}))++at;
        else if((w=="come"&&next=="on")||(w=="all"&&next=="right")||(w=="thank"&&next=="you")||(w=="of"&&next=="course")||(w=="try"&&(next=="to"||next=="and"))||(w=="excuse"&&next=="me")||(w=="i'm"&&next=="sorry")||(w=="go"&&(next=="ahead"||next=="and"))||(w=="right"&&next=="now"))at+=2;
        else if(one_of(w,{"can","could","would","will"})&&next=="you")at+=2;
        else if(w=="you"&&one_of(next,{"must","should"}))at+=2;
        else if(w=="you"&&one_of(next,{"have","need"})&&word(at+2)=="to")at+=3;
        else break;
    }
    if(at>=words.size())return false;
    if(!starts(at)){
        const auto w=words[at];
        // A teller, a question or a "don't" that the phrase does not have.
        if(w!=wanted[0]&&one_of(w,{"you","u","i","we","he","she","they","it","who","whom","whose","what","why","how","when","where","which","did","do","does","don't","didn't","doesn't","never","not","to","if","is","are","was","were","am","should","shall","can","could","would","will","can't","couldn't","won't","wouldn't","shouldn't","must","has","had","have","having","i'm","i'll","i've","i'd","you're","you'll","you've","you'd","we're","we'll","we've","we'd","he's","she's","they're","it's","that's","there's","what's","who's","where's","how's","isn't","aren't","wasn't","weren't","haven't","hasn't","my","his","her","their","our","someone","somebody","nobody","everyone","everybody","anyone","people","gino","naomi","allen","helen","tanaka","powers","because","after","before","while","since","until","unless","as","or","than","without"}))return true;
        // The phrase is there, but later on: "somebody opened... to open the door".
        // One unknown word before a phrase that sounds right is "Rio" or "okay" badly written.
        for(std::size_t i=at+1;i<words.size();++i)if(!(sound>=-12&&i==at+1&&at==0)&&words[i]==wanted[0]&&(wanted.size()<2||starts(i)))return true;
        // Badly written: a longer transcript has words that the phrase has not ("Di Geno spprint to emergency panel").
        std::size_t extra=0,own=0;for(std::size_t i=at;i<words.size();++i)extra+=words[i].size();for(const auto& one:wanted)own+=one.size();
        return sound<-6&&extra>=own+4;
    }
    // After the phrase only small words: "open the door please", not "open the door is what she said".
    std::size_t k=0;for(;k<wanted.size()&&word(at+k)==wanted[k];++k);
    if(k<wanted.size())return false;
    for(std::size_t i=at+k;i<words.size();++i)
        if(!one_of(words[i],{"please","rio","now","again","quickly","fast","quick","hurry","right","away","for","me","ok","okay","then","there","here","first","too","once","more","carefully","slowly","come","on","if","you","can","could","would","and","after","that","up","down","it","over","thanks","thank","alright","one","last","time","just","real","very","a","bit","go"}))return true;
    return false;
}
namespace {
std::string file_text(const std::filesystem::path& path){
    std::ifstream input(path,std::ios::binary);if(!input)throw std::runtime_error("Cannot read "+path.filename().string());
    return {std::istreambuf_iterator<char>(input),{}};
}
std::vector<std::string> split(const std::string& text,char separator){
    std::vector<std::string> result;std::istringstream input(text);for(std::string part;std::getline(input,part,separator);)result.push_back(part);return result;
}
struct Commands {
    std::vector<std::string> spoken;
    std::vector<std::vector<std::string>> canonical;
    bool battle=false; // Several orders in one breath.
    std::unique_ptr<ctc::Contesto> search;
    Commands(const ctc::Vocabolario& pieces,const std::string& text){
        std::istringstream input(text);
        for(std::string row;std::getline(input,row);){
            if(!row.empty()&&row.back()=='\r')row.pop_back();
            if(!row.starts_with("F\t")){battle=battle||row=="B"||row.starts_with("B\t");continue;}
            const auto fields=split(row,'\t');if(fields.size()<8)throw std::runtime_error("Italian command list row is incomplete");
            canonical.push_back(split(fields[6],'|'));spoken.push_back(fields[7]);
        }
        if(spoken.empty())throw std::runtime_error("Italian command list is empty");
        search=std::make_unique<ctc::Contesto>(pieces,text,ctc::Opzioni{});
    }
};
// The same lists for the free conversation, with the newer search whose
// thresholds were measured in intelligenza/ascolto (ascolto.md).
struct FreeCommands {
    std::vector<std::string> spoken;
    std::vector<std::vector<std::string>> canonical;
    std::unique_ptr<ctc2::Contesto> search;
    FreeCommands(const ctc2::Vocabolario& pieces,const std::string& text){
        std::istringstream input(text);
        for(std::string row;std::getline(input,row);){
            if(!row.empty()&&row.back()=='\r')row.pop_back();
            if(!row.starts_with("F\t"))continue;
            const auto fields=split(row,'\t');if(fields.size()<8)throw std::runtime_error("Italian command list row is incomplete");
            canonical.push_back(split(fields[6],'|'));spoken.push_back(fields[7]);
        }
        if(spoken.empty())throw std::runtime_error("Italian command list is empty");
        search=std::make_unique<ctc2::Contesto>(pieces,text,ctc2::Opzioni{});
    }
};
unsigned letter_count(const std::string& text){ // Letters only; accented ones count once.
    unsigned count=0;
    for(std::size_t i=0;i<text.size();++i){const auto c=static_cast<unsigned char>(text[i]);count+=(c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||(c>=0xc3&&c<0xe0);}
    return count;
}
// "Si'" and "no" alone are too short for the free transcript: "si'" is also
// written "C." or "Eh", and "esci" is written "Eh si". The sound is compared
// with these few words only, each measured from the best free reading.
struct ShortAnswers {
    enum Kind {yes,letter,no,out,near,other}; // letter: "si'" written as the English C; out: "eh si'" and "esci" sound the same.
    std::vector<Kind> kinds;
    std::unique_ptr<ctc2::Contesto> search;
    explicit ShortAnswers(const ctc2::Vocabolario& pieces){
        const std::pair<Kind,std::vector<std::string>> words[]={{yes,{"si","si_si"}},{letter,{"c"}},{no,{"no","eh_no","no_no"}},{out,{"eh_si","esci"}},{near,{"ci"}},
            {other,{"chi","chi_e","c'e","ci_sei","se","sei","sette","qui","li","e_li","cosi","scusa","senti","sai","si_sente","si_apre","eh","ah","e"}}};
        std::string rows;
        for(const auto& [kind,list]:words)for(const auto& word:list){rows+="F\t_"+word+'\t'+std::to_string(kinds.size())+"\t1\t0\t0\n";kinds.push_back(kind);}
        ctc2::Opzioni options;options.lettera=0;search=std::make_unique<ctc2::Contesto>(pieces,rows,options);
    }
    // Small letters and spaces only: "Si'." is "si", "Si e'." is "si E", any other accent is '?'.
    static std::vector<std::string> plain(const std::string& heard){
        std::string text;
        for(std::size_t i=0;i<heard.size();++i){
            const auto c=static_cast<unsigned char>(heard[i]);
            if(c==0xc3&&i+1<heard.size()){const auto next=static_cast<unsigned char>(heard[++i]);text+=next==0xac||next==0x8c?'i':next==0xa8||next==0x88?'E':'?';}
            else text+=c>='A'&&c<='Z'?char(c+32):(c>='a'&&c<='z')?char(c):' ';
        }
        std::istringstream in(text);std::vector<std::string> words;
        for(std::string word;in>>word;)words.push_back(word);
        return words;
    }
    // The transcript alone would pass for a yes: "Eh si.", "Ma si'", "C."
    static bool reads_yes(const std::string& heard){
        bool yes=false;
        for(const auto& word:plain(heard)){
            if(word=="si"||word=="sii"||word=="siii"||word=="c")yes=true;
            else if(word!="e"&&word!="eh"&&word!="ah"&&word!="oh"&&word!="ma"&&word!="beh")return false;
        }
        return yes;
    }
    // The transcript is a "si'" and nothing else: exactly "Si'.", or a slip of the
    // pen that no other phrase gives ("Si.", "Sii'.", "Shi'.", "Si e'.").
    enum Written {nothing,slip,plain_yes};
    static Written writes_yes(const std::string& heard){
        const auto words=plain(heard);
        if(words.empty()||words.size()>2||words[0]!="si")return words.size()==1&&(words[0]=="sii"||words[0]=="shi"||words[0]=="ssi")?slip:nothing;
        if(words.size()==2)return words[1]=="si"?plain_yes:words[1]=="E"?slip:nothing;
        return heard.find("\xc3\xac")!=std::string::npos||heard.find("\xc3\x8c")!=std::string::npos?plain_yes:slip;
    }
    // What to understand after a question of Rio's: "Si'." and "No." when nothing
    // else comes near, "Si'?" when it is most likely a yes (the brain believes it, but
    // before a door of no return), "Eh si'?" when it may as well be "esci" or a "no"
    // (after "Esco?" a yes, after any other question she asks again), nothing otherwise. A yes must never be made up: thresholds and
    // counts are in piano/consegne/SEN-09.md.
    const char* judge(const ctc2::Suono& sound,const std::string& heard,double sure,std::ostream& log)const{
        if(sure<.60||letter_count(heard)>6||heard.find('?')!=std::string::npos)return "";
        double best[6]={-99,-99,-99,-99,-99,-99};
        for(const auto& r:search->cerca(sound,int(kinds.size()))){auto& b=best[kinds[std::size_t(r.frasi.front())]];b=std::max(b,r.puro);}
        // In voce.log: the real voice of the player, to correct the thresholds.
        const char* names[]={" | si ","; c ","; no ","; eh si, esci ","; ci ","; other "};
        for(int i=0;i<6;++i)log<<names[i]<<std::round(best[i]*10)/10;
        const double rest=std::max({best[no],best[out],best[other]});
        if(sure>=.80&&best[yes]>=-2&&best[yes]-rest>=9&&best[yes]-best[near]>=6)return "S\xc3\xac.";
        // Written "Si'." it is believed as it was before, the more easily the surer it
        // is; the strict judgement above and below is for "C.", "S.", "Ci e'", "Eh si'".
        // Only "Se." and "Sei li'?" are ever written "Si'." too: hence the two margins.
        const auto written=writes_yes(heard);
        if(written==plain_yes&&(sure>=.998||(sure>=.95&&best[yes]-rest>=8&&best[yes]-best[near]>=5)))return "S\xc3\xac.";
        if(written==slip&&sure>=.80&&best[yes]>=-7.5&&best[yes]-rest>=2.5)return "S\xc3\xac.";
        if(sure>=.95&&best[letter]>=-2&&best[letter]-rest>=7&&best[letter]-best[near]>=3.5)return "S\xc3\xac.";
        if(best[no]>=-4&&best[no]-std::max({best[yes],best[letter],best[out],best[near],best[other]})>=3)return "No.";
        if(sure<.70||(std::max({best[yes],best[letter],best[out]})<-5&&!reads_yes(heard)))return "";
        // All the 24 "Si'?" of the player's games (26 and 31/12) were yes, with "no" at -18
        // or less: only a sound as near to "no" or to "esci" as to "si'" is asked again.
        const double yes_sound=std::max(best[yes],best[letter]);
        return best[out]>yes_sound||best[no]>=yes_sound-3?"Eh s\xc3\xac?":"S\xc3\xac?";
    }
};
// The same for English, with the same three outcomes: "Yes.", "Yes?" and "No.".
struct EnglishAnswers {
    enum Kind {yes,assent,no,near,other}; // assent: "sure", "okay": a yes, but only when it is written so.
    std::vector<Kind> kinds;
    std::unique_ptr<ctc2::Contesto> search;
    explicit EnglishAnswers(const ctc2::Vocabolario& pieces){
        const std::pair<Kind,std::vector<std::string>> words[]={{yes,{"yes","yeah","yep","yup","yes_yes"}},{assent,{"sure","ok","okay"}},{no,{"no","nope","nah","no_no"}},{near,{"guess","yours"}},
            {other,{"hey","hi","hello","go","so","oh","ah","uh","eh","know","now","not","nose","low","who","what","where","why","here","there","there's","stop","wait","left","right","rio","open","out","us","less","chess","is","this","shoe","she","show","rope","nice","yellow","exit","guest"}}};
        std::string rows;
        for(const auto& [kind,list]:words)for(const auto& word:list){rows+="F\t_"+word+'\t'+std::to_string(kinds.size())+"\t1\t0\t0\n";kinds.push_back(kind);}
        ctc2::Opzioni options;options.lettera=0;search=std::make_unique<ctc2::Contesto>(pieces,rows,options);
    }
    // What is written, if it is only a yes or only a no. Slips of the pen seen in the
    // tests ("Yet." and "Yeb." for "yep", "Oky." for "okay") are worth less.
    struct Written {int kind=-1;bool slip=false;};
    static Written reads(const std::string& heard){
        const auto words=english_words(heard);Written found;if(words.empty()||words.size()>3)return found;
        for(const auto& word:words){
            Written one;
            if(one_of(word,{"yes","yeah","yep","yup","yea","yeh"}))one={yes,false};
            else if(one_of(word,{"yet","yeab","yeb","yub","yab","ya","yas","yek","yp","ye"}))one={yes,true};
            else if(one_of(word,{"sure","ok","okay"}))one={assent,false};
            else if(one_of(word,{"oka","oky","oay","ooky","okey","shore"}))one={assent,true};
            else if(one_of(word,{"no","nope","nah"}))one={no,false};
            else if(one_of(word,{"nop","nob","note"}))one={no,true};
            else if(one_of(word,{"oh","ah","uh","um","well","please"}))continue;
            else return {};
            if(found.kind>=0&&(one.kind==no)!=(found.kind==no))return {};
            if(found.kind!=yes)found=one;
        }
        return found;
    }
    // The thresholds come from 525 short answers and words of Zira, Cosimo and Elsa
    // (lingua_V/prova, piano/consegne/V.md). "Yes." is only for a clear one.
    const char* judge(const ctc2::Suono& sound,const std::string& heard,double sure,std::ostream& log)const{
        if(sure<.50||letter_count(heard)>12)return "";
        double best[5]={-99,-99,-99,-99,-99};
        for(const auto& r:search->cerca(sound,int(kinds.size()))){auto& b=best[kinds[std::size_t(r.frasi.front())]];b=std::max(b,r.puro);}
        const char* names[]={" | yes ","; sure ","; no ","; near ","; other "};
        for(int i=0;i<5;++i)log<<names[i]<<std::round(best[i]*10)/10;
        const auto written=reads(heard);const bool asks=heard.find('?')!=std::string::npos;
        const double rest=std::max(best[near],best[other]);
        if(written.kind==yes&&!written.slip)
            return !asks&&sure>=.80&&best[yes]>=-1.5&&best[yes]-rest>=4&&best[yes]-best[no]>=6?"Yes.":best[yes]-std::max(rest,best[no])>=1?"Yes?":"";
        if(written.kind==yes)return !asks&&sure>=.60&&best[yes]>=-7&&best[yes]-rest>=3&&best[yes]-best[no]>=5?"Yes?":"";
        if(written.kind==assent){
            const double far=best[assent]-std::max(rest,best[no]);
            return !asks&&!written.slip&&sure>=.80&&best[assent]>=-1.5&&far>=5?"Yes.":best[assent]>=-1.5&&far>=3?"Yes?":"";
        }
        if(written.kind==no){
            const double far=best[no]-std::max(best[yes],best[assent]);
            if(!written.slip)return best[no]>=-2&&best[no]-rest>=1&&far>=5?"No.":"";
            return sure>=.75&&best[no]>=-3.5&&best[no]-rest>=1.5&&far>=8?"No.":"";
        }
        return "";
    }
};
class ItalianBackend final:public SpeechBackend {
    std::unique_ptr<ItalianModel> model_;
    std::unique_ptr<ctc::Vocabolario> pieces_;
    std::unique_ptr<ctc2::Vocabolario> free_pieces_;
    std::map<std::filesystem::path,std::unique_ptr<FreeCommands>> free_lists_;
    std::unique_ptr<ShortAnswers> answers_;
    std::unique_ptr<EnglishAnswers> english_answers_;
    std::filesystem::path loaded_;
    std::map<std::filesystem::path,std::unique_ptr<Commands>> lists_;
    std::shared_ptr<const SpeechContextSnapshot> context_;
    std::vector<std::int16_t> audio_;
    std::optional<SpeechResult> result_;
    std::uint64_t utterance_=0;
    void load(const ItalianSpeechFiles& files){
        if(model_&&files.model==loaded_)return;
        // Another language: everything below points to the letters of the old one.
        lists_.clear();free_lists_.clear();answers_.reset();english_answers_.reset();free_pieces_.reset();pieces_.reset();model_.reset();
        const auto threads=std::clamp(int(std::thread::hardware_concurrency())/4,1,4);
        auto pieces=std::make_unique<ctc::Vocabolario>(file_text(files.pieces));
        model_=std::make_unique<ItalianModel>(files.runtime,files.model,threads);pieces_=std::move(pieces);
        // The first run allocates the working memory; do it before the player speaks.
        int frames=0;model_->run(std::vector<float>(16000),frames);
        if(model_->pieces()!=pieces_->pezzi())throw std::runtime_error("Italian speech model and letter table do not match");
        loaded_=files.model;
    }
    const Commands& commands(const SpeechContextSnapshot& context){
        const auto path=context.italian->list(context.name);auto& entry=lists_[path];
        if(!entry)entry=std::make_unique<Commands>(*pieces_,file_text(path));
        return *entry;
    }
    const FreeCommands& free_commands(const SpeechContextSnapshot& context){
        if(!free_pieces_)free_pieces_=std::make_unique<ctc2::Vocabolario>(file_text(context.italian->pieces));
        const auto path=context.italian->list(context.name);auto& entry=free_lists_[path];
        if(!entry)entry=std::make_unique<FreeCommands>(*free_pieces_,file_text(path));
        return *entry;
    }
    // Orders first, then free text. The thresholds are those of ascolto.md:
    // below 0.70 nothing was understood; an order starts from -22 (short ones
    // from -6); up to -40 the closest phrase is only a hint for the brain.
    void recognize_free(SpeechResult& result){
        result.free_speech=true;
        double energy=0;for(const auto sample:audio_)energy+=double(sample)*sample;
        const auto level=audio_.empty()?0.:std::sqrt(energy/double(audio_.size()));
        if(audio_.size()<16000*3/20||level<12){result.rejection=SpeechRejection::silence;result.diagnostic="Italian: no sound";return;}
        std::vector<float> samples(audio_.size());std::transform(audio_.begin(),audio_.end(),samples.begin(),[](std::int16_t v){return float(v)/32768.f;});
        const auto& list=free_commands(*context_);
        auto bands=ctc2::logmel(samples.data(),int(samples.size()));const int columns=int(bands.size()/80);
        int frames=0;const auto letters=model_->run_bands(std::move(bands),columns,frames);
        const int pieces=free_pieces_->pezzi(),blank=free_pieces_->vuoto();double sure=0;int voiced=0;
        for(int t=0;t<frames;++t){const auto* row=letters.data()+std::size_t(t)*pieces;const auto best=std::max_element(row,row+pieces)-row;if(best!=blank){sure+=std::exp(double(row[best]));++voiced;}}
        result.letters=voiced?sure/voiced:0;
        result.raw_transcript=free_pieces_->ingordo(letters.data(),frames);
        const ctc2::Suono sound(*free_pieces_,letters.data(),frames);
        const auto found=list.search->cerca(sound,4);
        std::ostringstream log;log<<"Italian: heard \""<<result.raw_transcript<<"\" sure "<<std::round(result.letters*100)/100;
        for(const auto& candidate:found)log<<" | "<<list.spoken.at(std::size_t(candidate.frasi.front()))<<' '<<std::round(candidate.puro*10)/10;
        // Read by SessionView::short_answer(), only while a question of Rio's is open.
        // LIFELINE_SI_NO=0: no judgement, the transcript goes to the brain as it is.
        static const bool judged=[]{const char* set=std::getenv("LIFELINE_SI_NO");return !set||std::string(set)!="0";}();
        const bool english=context_->italian->language=="en";
        if(judged&&english&&!english_answers_)english_answers_=std::make_unique<EnglishAnswers>(*free_pieces_);
        if(judged&&!english&&!answers_)answers_=std::make_unique<ShortAnswers>(*free_pieces_);
        if(const std::string answer=!judged?"":english?english_answers_->judge(sound,result.raw_transcript,result.letters,log):answers_->judge(sound,result.raw_transcript,result.letters,log);!answer.empty())log<<" | answer: "<<answer;
        result.diagnostic=log.str();
        // A strong accent (Italian voices reading English) leaves the letters unsure, but the
        // sound is near one order only: then the order is taken from 0.45 up.
        const bool only=[&]{
            if(!english||found.empty())return false;
            const double near=found.front().puro,ahead=found.size()<2?30:near-found[1].puro;
            if(letter_count(list.spoken.at(std::size_t(found.front().frasi.front())))<=6)return result.letters>=.60&&near>=-.5&&ahead>=8; // "Wait.", "Dash."
            return result.letters>=.45&&near>=-14&&ahead>=5;
        }();
        const bool understood=(result.letters>=.70||only)&&!result.raw_transcript.empty();
        if(found.empty()||!understood||ctc2::fiducia(found,sound)<=0){
            result.rejection=result.raw_transcript.empty()?SpeechRejection::silence:SpeechRejection::no_word;result.pc_score=0;return;
        }
        const auto& best=found.front();const auto phrase=std::size_t(best.frasi.front());
        const auto length=letter_count(list.spoken.at(phrase));const bool brief=length<=6;
        SpeechResult::Near near_phrase{list.spoken.at(phrase),list.canonical.at(phrase),best.puro};
        // Music and voices from the speakers are both unsure and far from the phrase:
        // there the brain judges (1 real order in 175 takes that road too).
        const bool story=english&&english_not_an_order(result.raw_transcript,near_phrase.spoken,best.puro);
        // In English the accent brings the wrong phrases near -22: the others must be behind.
        const double ahead=found.size()<2?30:best.puro-found[1].puro;
        const bool alone=!english||best.puro>=-4||(ahead>=2&&best.puro>=(ahead>=15?-20:-16));
        const bool order=!story&&alone&&best.puro>=(brief?-6:-22)&&(only||!(result.letters<.80&&best.puro<-10));
        if(order||(best.puro>=-40&&!brief&&!story))result.near_phrase=near_phrase;
        const double confidence=1/(1+std::exp(-(best.puro+18)/2.5));
        if(!order){result.rejection=SpeechRejection::no_word;result.pc_score=std::min(1500,int(std::lround(confidence*10000)));return;}
        result.pc_score=std::clamp(6100+int(std::lround(confidence*3800)),6100,9900);
        result.normalized_transcript=near_phrase.spoken;result.components=near_phrase.components;
        for(const auto& word:result.components)result.text+=(result.text.empty()?"":" ")+word;
        result.accepted=true;
    }
    void recognize(SpeechResult& result){
        // Loudness check first: a pressed and released button is not a command.
        double energy=0;for(const auto sample:audio_)energy+=double(sample)*sample;
        const auto level=audio_.empty()?0.:std::sqrt(energy/double(audio_.size()));
        if(audio_.size()<16000*3/20||level<12){result.rejection=SpeechRejection::silence;result.diagnostic="Italian: no sound";return;}
        std::vector<float> samples(audio_.size());std::transform(audio_.begin(),audio_.end(),samples.begin(),[](std::int16_t v){return float(v)/32768.f;});
        int frames=0;const auto letters=model_->run(samples,frames);
        result.raw_transcript=pieces_->ingordo(letters.data(),frames);
        const ctc::Suono sound(*pieces_,letters.data(),frames);
        const auto& list=commands(*context_);
        const auto found=list.search->cerca(sound,8);
        const auto components=[&](const ctc::Risultato& candidate){
            std::vector<std::string> words;for(const int phrase:candidate.frasi)for(const auto& word:list.canonical.at(std::size_t(phrase)))words.push_back(word);return words;
        };
        std::ostringstream log;log<<"Italian: heard \""<<result.raw_transcript<<'"';
        // Targets the enemy no longer offers are passed on as spoken: the scripts
        // answer them ("is there no better target?") better than a refusal.
        const ctc::Risultato* best=nullptr;const ctc::Risultato* second=nullptr;std::vector<std::string> words;
        if(!found.empty()){
            // "Schiva a sinistra" is one order, not "schiva" followed by "a
            // sinistra": prefer the reading made of fewer phrases on a tie.
            best=&found.front();for(const auto& candidate:found)if(candidate.punti>found.front().punti-1&&candidate.frasi.size()<best->frasi.size())best=&candidate;
            words=components(*best);
        }
        for(const auto& candidate:found){
            const auto parts=components(candidate);std::string text;for(const int phrase:candidate.frasi)text+=(text.empty()?"":" ")+list.spoken.at(std::size_t(phrase));
            log<<" | "<<text<<' '<<std::round(candidate.punti*10)/10;
            if(&candidate==best)result.normalized_transcript=text;
            else if(!second&&parts!=words&&(candidate.frasi.size()<=best->frasi.size()||candidate.punti<best->punti-1))second=&candidate;
        }
        result.diagnostic=log.str();
        if(!best){result.rejection=result.raw_transcript.empty()?SpeechRejection::silence:SpeechRejection::no_word;return;}
        // punti: log-likelihood relative to the unconstrained best reading (0 = identical).
        const double fit=best->punti,margin=second?best->punti-second->punti:20;
        const double confidence=1/(1+std::exp(-(fit+rejection_fit)/2.5))*std::clamp(.55+margin*.15,.55,1.);
        result.pc_score=int(std::lround(std::clamp(confidence,0.,1.)*10000));
        if(fit<-rejection_fit||(context_->italian->language=="en"&&!list.battle&&english_not_an_order(result.raw_transcript,result.normalized_transcript,fit))){
            result.rejection=result.raw_transcript.empty()?SpeechRejection::silence:SpeechRejection::no_word;
            result.pc_score=std::min(*result.pc_score,1500);return;
        }
        // Scripts ask for up to 6000 points; an accepted phrase always passes,
        // and the remaining range still rewards a clear pronunciation.
        result.pc_score=std::clamp(6100+int(std::lround(confidence*3800)),6100,9900);
        for(const auto& word:words)result.text+=(result.text.empty()?"":" ")+word;
        result.components=std::move(words);result.accepted=true;
    }
    static constexpr double rejection_fit=18;
public:
    SpeechBackendKind kind()const override{return SpeechBackendKind::italian;}
    std::string identity()const override{return "italian-fastconformer-ctc";}
    void prepare(const SpeechBackendConfiguration&)override{}
    void warm(const SpeechContextSnapshot& context)override{if(context.italian){load(*context.italian);commands(context);if(context.free_speech)free_commands(context);}}
    void begin(std::uint64_t utterance,std::shared_ptr<const SpeechContextSnapshot> context)override{
        if(!context||!context->italian)throw std::runtime_error("Italian speech files are not installed");
        utterance_=utterance;context_=std::move(context);audio_.clear();result_.reset();
    }
    void accept_audio(std::span<const std::int16_t> samples)override{
        if(!context_)return;
        audio_.insert(audio_.end(),samples.begin(),samples.end());
        if(audio_.size()>(context_->free_speech?400000u:160000u))throw std::runtime_error(context_->free_speech?"Speech capture exceeded 25 seconds":"Speech capture exceeded 10 seconds");
    }
    void finish_input()override{
        if(!context_)return;
        const auto started=std::chrono::steady_clock::now();
        SpeechResult result;
        load(*context_->italian);if(!context_->free_speech||context_->riddle)recognize(result);
        if(context_->free_speech&&result.accepted)result.free_speech=true;
        else if(context_->free_speech){
            result={};recognize_free(result);
            if(context_->riddle&&result.accepted){result.accepted=false;result.rejection=SpeechRejection::no_word;result.text.clear();result.components.clear();result.normalized_transcript.clear();result.pc_score=0;}
        }
        if(context_->italian->language=="en"){ // The English pieces put a space before the punctuation ("Yes ."): on screen it does not belong.
            auto& t=result.raw_transcript;for(std::size_t i=1;i<t.size();)if(t[i-1]==' '&&std::string(".,?!;:").find(t[i])!=std::string::npos)t.erase(i-1,1);else ++i;
        }
        result.utterance_id=utterance_;result.context_generation=context_->generation;result.session=context_->session;
        result.backend=SpeechBackendKind::italian;result.backend_identity=identity();result.model_identity=context_->name;
        result.capture_duration=std::chrono::microseconds(audio_.size()*1000000/16000);
        result.decode_duration=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-started);
        result.diagnostic+=" | "+std::to_string(result.decode_duration.count()/1000)+" ms";
        result_=std::move(result);audio_.clear();context_.reset();
    }
    std::optional<SpeechResult> poll_result()override{auto result=std::move(result_);result_.reset();return result;}
    void cancel(std::uint64_t utterance)override{if(!utterance||utterance==utterance_){audio_.clear();context_.reset();result_.reset();}}
};
}
std::unique_ptr<SpeechBackend> make_italian_speech_backend(){return std::make_unique<ItalianBackend>();}
}
