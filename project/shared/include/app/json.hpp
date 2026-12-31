#pragma once
#include <cstdint>
#include <map>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace lifeline::json {
// Just enough JSON for the local conversation service.
struct Value {
    enum class Type {null,boolean,number,string,array,object} type=Type::null;
    bool boolean=false;double number=0;std::string string;
    std::vector<Value> array;std::map<std::string,Value> object;
    const Value& operator[](const std::string& key)const{static const Value none;const auto found=object.find(key);return found==object.end()?none:found->second;}
    bool truth()const{return type==Type::boolean?boolean:type==Type::number&&number!=0;}
    std::string text()const{return type==Type::string?string:std::string{};}
    unsigned natural()const{return type==Type::number&&number>0&&number<4294967295.?unsigned(number):0;}
};
class Parser {
    std::string_view text_;std::size_t at_=0;unsigned depth_=0;
    [[noreturn]] static void fail(){throw std::runtime_error("Invalid JSON");}
    void space(){while(at_<text_.size()&&(text_[at_]==' '||text_[at_]=='\t'||text_[at_]=='\r'||text_[at_]=='\n'))++at_;}
    char peek(){space();if(at_>=text_.size())fail();return text_[at_];}
    void expect(std::string_view word){if(text_.substr(at_,word.size())!=word)fail();at_+=word.size();}
    unsigned hex(){
        if(at_+4>text_.size())fail();unsigned value=0;
        for(int i=0;i<4;++i){const char c=text_[at_++];value=value*16+(c>='0'&&c<='9'?unsigned(c-'0'):c>='a'&&c<='f'?unsigned(c-'a'+10):c>='A'&&c<='F'?unsigned(c-'A'+10):(fail(),0u));}
        return value;
    }
    static void utf8(std::string& out,unsigned c){
        if(c<0x80)out+=char(c);
        else if(c<0x800){out+=char(0xc0|c>>6);out+=char(0x80|(c&63));}
        else if(c<0x10000){out+=char(0xe0|c>>12);out+=char(0x80|((c>>6)&63));out+=char(0x80|(c&63));}
        else{out+=char(0xf0|c>>18);out+=char(0x80|((c>>12)&63));out+=char(0x80|((c>>6)&63));out+=char(0x80|(c&63));}
    }
    std::string string(){
        std::string result;++at_;
        for(;;){
            if(at_>=text_.size())fail();
            const char c=text_[at_++];if(c=='"')return result;
            if(c!='\\'){result+=c;continue;}
            if(at_>=text_.size())fail();
            switch(const char e=text_[at_++];e){
            case 'n':result+='\n';break;case 't':result+='\t';break;case 'r':result+='\r';break;case 'b':case 'f':result+=' ';break;
            case 'u':{auto value=hex();if(value>=0xd800&&value<0xdc00&&text_.substr(at_,2)=="\\u"){at_+=2;const auto low=hex();if(low>=0xdc00&&low<0xe000)value=0x10000+((value-0xd800)<<10)+(low-0xdc00);else value=0xfffd;}else if(value>=0xd800&&value<0xe000)value=0xfffd;utf8(result,value);break;}
            case '"':case '\\':case '/':result+=e;break;default:fail();
            }
        }
    }
    Value value(){
        if(++depth_>32)fail();
        Value result;const char c=peek();
        if(c=='{'){
            result.type=Value::Type::object;++at_;
            if(peek()=='}')++at_;
            else for(;;){if(peek()!='"')fail();auto key=string();if(peek()!=':')fail();++at_;result.object[std::move(key)]=value();const char next=peek();++at_;if(next=='}')break;if(next!=',')fail();}
        }else if(c=='['){
            result.type=Value::Type::array;++at_;
            if(peek()==']')++at_;
            else for(;;){result.array.push_back(value());const char next=peek();++at_;if(next==']')break;if(next!=',')fail();}
        }else if(c=='"'){result.type=Value::Type::string;result.string=string();}
        else if(c=='t'){expect("true");result.type=Value::Type::boolean;result.boolean=true;}
        else if(c=='f'){expect("false");result.type=Value::Type::boolean;}
        else if(c=='n')expect("null");
        else{
            const auto first=at_;while(at_<text_.size()&&std::string_view("+-0123456789.eE").find(text_[at_])!=std::string_view::npos)++at_;
            if(first==at_)fail();
            try{result.number=std::stod(std::string(text_.substr(first,at_-first)));}catch(const std::exception&){fail();}
            result.type=Value::Type::number;
        }
        --depth_;return result;
    }
public:
    static Value parse(std::string_view text){Parser p;p.text_=text;auto result=p.value();p.space();if(p.at_!=text.size())fail();return result;}
};
inline std::string quote(std::string_view text){
    std::string result="\"";
    for(const char c:text){const auto u=static_cast<unsigned char>(c);if(c=='"'||c=='\\'){result+='\\';result+=c;}else if(c=='\n')result+="\\n";else if(u<32)result+=' ';else result+=c;}
    return result+'"';
}
inline std::string words(const std::vector<std::string>& values){std::string r="[";for(const auto& v:values)r+=(r.size()>1?",":"")+quote(v);return r+"]";}
}
