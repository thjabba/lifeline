#include "app/spoken.hpp"
#include "game/room.hpp"
#include <algorithm>
#include <initializer_list>
#include <regex>
#include <set>
#include <string_view>
#include <vector>

namespace lifeline {
namespace {
using Words=std::vector<std::string>;
Words split(std::string_view text){
    Words r;std::size_t at=0;
    while(at<text.size()){const auto end=text.find(' ',at);if(end!=at)r.emplace_back(text.substr(at,end-at));if(end==std::string_view::npos)break;at=end+1;}
    return r;
}
std::vector<Words> phrases(std::initializer_list<const char*> list){std::vector<Words> r;for(const auto* p:list)r.push_back(split(p));return r;}
std::set<std::string> set_of(const char* list){const auto w=split(list);return {w.begin(),w.end()};}
// These, before and after, change nothing.
const std::vector<Words>& heads(){static const auto r=phrases({"per favore","per piacere","per cortesia","va bene","rio","ehi","ok","okay","allora","dai","forza","adesso","ora","bene","senti","ascolta","intanto","beh","su","vabbe","perfetto","scusa","eh","ehm","ah","oh","e","poi","si"});return r;}
const std::vector<Words>& tails(){static const auto r=phrases({"per favore","per piacere","per cortesia","rio","adesso","ora","subito","dai","grazie","va bene","forza","su","un attimo","un momento"});return r;}
// The list also has bare names ("il giornale", "la cella"): only if he said
// that and nothing else. "E poi la cella." is no order.
bool name(const std::string& word){static const auto r=set_of("il lo la l i gli le un una quel quella quello questo al all allo alla ai agli alle a in nel nell nello nella nei negli nelle sul sull sullo sulla sui sugli sulle di da con foglio foglietto biglietto appunto appunti cella celle primo secondo terzo quarto ultimo penultimo prima seconda terza quarta ultima tavolo tavolino scrivania scrivanie armadio armadi armadietto armadietti distributore distributori macchinetta macchinette macchina macchine computer pc monitor schermo schermi terminale terminali tastiera tastiere giornale giornali rivista riviste quotidiano quaderno diario taccuino agenda libro libri carta carte fogli documento documenti rapporto relazione resoconto verbale registro bicchiere bicchierino tazza tazzina sedia sedie sportello sportellino sportelli vano buca buco foro fessura apertura bocchetta gettoniera vaschetta resto bibita bibite bevanda bevande lattina lattine succo succhi caffe corridoio porta fuori salvataggio save punto postazione blocco nota promemoria messaggio pezzo vassoio piatto tablet tavoletta tele televisione televisore tv tasti vending");return r.contains(word)||Room::now().names.contains(word);}
const std::vector<Words>& name_heads(){static const auto r=phrases({"per favore","per piacere","per cortesia","va bene","rio","ehi","ok","okay","si"});return r;}
const std::vector<Words>& name_tails(){static const auto r=phrases({"per favore","per piacere","per cortesia","rio","grazie"});return r;}
const std::set<std::string>& linking(){static const auto r=set_of("e ma poi allora o dai beh eh cioe quindi tipo su forza ecco");return r;}
// These turn an order into a question, a denial, a supposition, a tale.
const std::set<std::string>& turning(){static const auto r=set_of("non no nono se chi che cosa come dove quando quanto quanta quanti quante quale quali qual perche mai sempre gia hai ho ha abbiamo hanno avete sei sono era eri io lui lei noi loro voi forse magari chissa cioe secondo vuoi vuole potresti puoi posso devo dobbiamo invece prima dopo mentre finche senza");return r;}
// These say WHICH thing: they must be the same.
const std::set<std::string>& telling(){static const auto r=set_of("destra destro sinistra sinistro centro centrale mezzo primo prima secondo seconda terzo terza quarto quarta due tre ultimo ultima penultimo sotto dietro dentro sopra");return r;}
// How the recognizer writes "vai" on a bad day.
const std::set<std::string>& misheard_go(){static const auto r=set_of("mai hai ai ahi bai baia by vi va iy be ma v vay veal vado vari");return r;}
// Orders that move the story on: "mai", "hai", "va" nella cella uno are other sentences.
const std::set<std::string>& misheard_go_only(){static const auto r=set_of("bai baia by vi iy v vay veal");return r;}
const std::set<std::string>& towards(){static const auto r=set_of("a ai al alla alle agli nel nella verso");return r;}
// Another person or tense ("leggo", "leggevi", "leggeresti") is no command.
bool other_verb(const std::string& word){
    static const std::regex r("(?:[aei]v(?:o|i|a|amo|ano|ate)|[aei]r(?:ei|esti|ebbe|emmo|ebbero|emo|ete|anno)|(?:a|e|i)ss(?:i|e|imo|ero)|[aiu]t[oaie]|[^s]o|ndo)$");
    return std::regex_search(word,r);
}
// How the recognizer really writes some verbs. A closed list, and only of words
// that do not exist: "legge", "colpisce", "guardi", "controllai" do, and there
// the brain decides, because it can ask.
const std::string& mended(const std::string& word){
    static const std::vector<std::pair<std::string,std::string>> list{{"quurati","curati"},{"leggie","leggi"},{"bai","vai"},{"vay","vai"},{"rcontrolla","ricontrolla"},{"rontrolla","ricontrolla"},{"rcontrollare","ricontrollare"},{"apiamo","apriamo"},{"perquisis","perquisisci"}};
    for(const auto& [wrong,right]:list)if(word==wrong)return right;
    static const std::string none;return none;
}
// Before "guarda", "torna", "apr\xc3\xac" these begin a tale: "e poi guarda la televisione".
bool telling_tale(const std::string& word){return word=="e"||word=="poi"||word=="si";}
bool one_of(const std::string& word,std::initializer_list<const char*> list){return std::any_of(list.begin(),list.end(),[&](const char* x){return word==x;});}
bool away(const std::string& x){return one_of(x,{"da","dal","dallo","dalla","dai","dagli","dalle","dall"});}
bool to(const std::string& x){return one_of(x,{"a","al","allo","alla","ai","agli","alle","all","verso"});}
unsigned places(const Words& words){
    static const std::vector<std::pair<const char*,unsigned>> list{{"tavol",1},{"scrivani",2},{"armadi",4},{"distribut",8},{"macchinett",8},{"vending",8},{"cell",16},{"corridoi",32},{"port",32}};
    unsigned r=0;for(const auto& x:words)for(const auto& [root,bit]:list)if(x.starts_with(root))r|=bit;return r;
}
std::size_t edits(std::string_view a,std::string_view b){
    std::vector<std::size_t> row(b.size()+1);for(std::size_t j=0;j<row.size();++j)row[j]=j;
    for(std::size_t i=1;i<=a.size();++i){
        auto corner=row[0];row[0]=i;
        for(std::size_t j=1;j<=b.size();++j){const auto up=row[j];row[j]=std::min({row[j]+1,row[j-1]+1,corner+(a[i-1]!=b[j-1])});corner=up;}
    }
    return row.back();
}
bool begins(const Words& w,const Words& t){return w.size()>=t.size()&&std::equal(t.begin(),t.end(),w.begin());}
bool ends(const Words& w,const Words& t){return w.size()>=t.size()&&std::equal(t.begin(),t.end(),w.end()-std::ptrdiff_t(t.size()));}
// What is left, and the word taken away just before it.
Words peel(Words w,const Words& f,std::string& before){
    const bool bare=!f.empty()&&name(f[0]);
    for(bool changed=true;changed;){
        changed=false;
        for(const auto& t:bare?name_heads():heads())if(w.size()>t.size()&&begins(w,t)&&!begins(f,t)){before=t.back();w.erase(w.begin(),w.begin()+std::ptrdiff_t(t.size()));changed=true;}
        for(const auto& t:bare?name_tails():tails())if(w.size()>t.size()&&ends(w,t)&&!ends(f,t)){w.resize(w.size()-t.size());changed=true;}
    }
    return w;
}
// "PC" is said "pici".
Words spell(Words w){for(auto& x:w)if(x=="pici"||x=="picci"||x=="pci")x="pc";return w;}
bool article(const std::string& word){static const auto r=set_of("il lo la l i gli le un uno una quel quella quello quell quei quegli quelle");return r.contains(word);}
Words rest(const Words& words,std::size_t from){return {words.begin()+std::ptrdiff_t(std::min(from,words.size())),words.end()};}
std::string joined(const Words& words){std::string r;for(const auto& w:words)r+=w;return r;}
bool has(const Words& words,const std::string& word){return std::find(words.begin(),words.end(),word)!=words.end();}
// Does this word end with an accent in the text as it was heard?
bool accented(const std::string& heard,const std::string& word){
    if(word.empty())return false;
    std::string low;for(std::size_t i=0;i<heard.size();++i){const auto c=static_cast<unsigned char>(heard[i]);low+=c>='A'&&c<='Z'?char(c+32):c>=0x80&&i&&static_cast<unsigned char>(heard[i-1])==0xc3&&c<0x9f?char(c+32):char(c);}
    const auto stem=word.substr(0,word.size()-1);const char last=word.back();
    const auto find=[&](const char* a,const char* b){return low.find(stem+a)!=std::string::npos||low.find(stem+b)!=std::string::npos;};
    return last=='a'?find("\xc3\xa0","\xc3\xa1"):last=='e'?find("\xc3\xa8","\xc3\xa9"):last=='i'?find("\xc3\xac","\xc3\xad"):last=='o'?find("\xc3\xb2","\xc3\xb3"):last=='u'&&find("\xc3\xb9","\xc3\xba");
}
// The very same verb, but for a slip of the ear that leaves person and tense alone.
bool same_verb(const std::string& x,const std::string& v){
    if(x==v||mended(x)==v||x==v+v.back())return true;
    if(v.ends_with("re"))return false; // "aprre il primo armadietto" was "apre", not "aprire"
    return v.size()>=5&&x.size()>=2&&x.substr(x.size()-2)==v.substr(v.size()-2)&&edits(x,v)<=(v.size()<9?1u:2u);
}
// Another place, or "alle scrivanie" for "dalla scrivania".
bool elsewhere(const Words& w,const Words& f){
    const auto a=places(w),b=places(f);if(a&&b&&!(a&b))return true;
    const bool to_w=std::any_of(w.begin(),w.end(),to),to_f=std::any_of(f.begin(),f.end(),to),away_w=std::any_of(w.begin(),w.end(),away),away_f=std::any_of(f.begin(),f.end(),away);
    bool leaving=false;for(const char* root:{"spost","allontan","togli","lev","muov"})leaving=leaving||f[0].starts_with(root);
    return (away_f&&to_w&&!away_w)||(leaving&&to_f&&away_w&&!to_w);
}
// "La due" for "la uno": each of the two says something the other does not. One
// word in common is not enough: "area A uno" is not "area C uno".
bool another_one(const Words& w,const Words& f){
    bool said=false,listed=false;
    for(const auto& same:distinct_words()){
        const auto any=[&](const Words& words){return std::any_of(words.begin(),words.end(),[&](const auto& x){return same.contains(x);});};
        const bool a=any(w),b=any(f);said=said||(a&&!b);listed=listed||(b&&!a);
    }
    return said&&listed;
}
// "La camera" for "la camera uno": the list has a number and he gave none, not even a misheard one. The brain asks which.
bool no_number(const Words& w,const Words& f){
    Words listed;for(const auto& same:distinct_words()){
        if(std::none_of(same.begin(),same.end(),[](const std::string& x){return !x.empty()&&x.find_first_not_of("0123456789")==std::string::npos;}))continue;
        for(const auto& x:w)if(same.contains(x))return false;
        for(const auto& x:f)if(same.contains(x))listed.push_back(x);}
    for(const auto& x:w)if(x.size()>1&&!article(x)&&std::find(f.begin(),f.end(),x)==f.end())for(const auto& y:listed)if(edits(x,y)<=(y.size()<5?1u:2u))return false;
    return !listed.empty();}
// A bare name ("il giornale", "nella cella") counts only as it is, article included.
bool same_name(const Words& w,const Words& f){
    if(joined(w)==joined(f))return true;if(w.size()!=f.size())return false;
    for(std::size_t i=0;i<w.size();++i)if(w[i]!=f[i]&&!(f[i].size()>=6&&w[i][0]==f[i][0]&&edits(w[i],f[i])<=1))return false;
    return true;
}
}
Distinct& distinct_words(){static Distinct words;return words;}
std::string plain_text(const std::string& text){
    std::string r;const auto space=[&]{if(!r.empty()&&r.back()!=' ')r+=' ';};
    for(std::size_t i=0;i<text.size();++i){
        const auto c=static_cast<unsigned char>(text[i]);
        if(c<0x80){if((c>='a'&&c<='z')||(c>='0'&&c<='9'))r+=char(c);else if(c>='A'&&c<='Z')r+=char(c+32);else space();}
        else if(c==0xc3&&i+1<text.size()){const auto d=static_cast<unsigned char>(text[++i])|0x20u;r+=d<=0xa5?'a':d>=0xa8&&d<=0xab?'e':d>=0xac&&d<=0xaf?'i':d>=0xb2&&d<=0xb6?'o':d>=0xb9&&d<=0xbc?'u':' ';}
        else if((c&0xc0)!=0x80)space();
    }
    while(!r.empty()&&r.back()==' ')r.pop_back();return r;
}
// "saracinescatre": the number stuck to its noun. Only when the list has the two words in a row.
static bool numeral(const std::string& x){
    for(const auto& same:distinct_words())if(same.contains(x)&&std::any_of(same.begin(),same.end(),[](const std::string& y){return !y.empty()&&y.find_first_not_of("0123456789")==std::string::npos;}))return true;
    return false;}
static Words unstick(const Words& w,const Words& f){
    Words r;for(const auto& x:w){std::size_t k=0;while(k+1<f.size()&&!(f[k].size()>=5&&x==f[k]+f[k+1]&&numeral(f[k+1])))++k;
        if(k+1<f.size()){r.push_back(f[k]);r.push_back(f[k+1]);}else r.push_back(x);}
    return r;}
bool spoken_as_listed(const std::string& heard,const std::string& phrase,bool strict){
    if(heard.find('?')!=std::string::npos)return false;
    const auto f=split(plain_text(phrase));std::string before;auto w=peel(unstick(spell(split(plain_text(heard))),f),f,before);
    if(w.empty()||f.empty())return false;
    if(f[0]=="vai"&&w.size()>1&&(strict?misheard_go_only():misheard_go()).contains(w[0])&&towards().contains(w[1]))w[0]="vai";
    for(const auto& x:w)if((turning().contains(x)||(name(f[0])&&linking().contains(x)))&&!has(f,x))return false;
    if(w[0]!=f[0]&&mended(w[0]).empty()&&w[0].substr(0,3)==f[0].substr(0,3)&&other_verb(w[0])&&!other_verb(f[0]))return false;
    if(elsewhere(w,f)||another_one(w,f)||no_number(w,f))return false;
    if(!strict)return true;
    for(const auto& x:w)if(telling().contains(x)&&!has(f,x))return false;
    for(const auto& x:f)if(telling().contains(x)&&!has(w,x)&&std::none_of(w.begin(),w.end(),[&](const auto& y){return edits(x,y)<=2;}))return false;
    if(name(f[0]))return same_name(w,f);
    if(telling_tale(before)&&!(before=="si"&&accented(heard,"si"))&&(w[0]!=f[0]||f[0].back()=='a'||f[0].ends_with("re")||accented(heard,f[0])))return false;
    if(!same_verb(w[0],f[0])){
        if(w.size()<2||w[0].size()>2||!same_verb(w[0]+w[1],f[0]))return false; // "ri controlla"
        w.erase(w.begin());w[0]=f[0];
    }
    if(f.size()==1)return w.size()==1&&(w[0]==f[0]||mended(w[0])==f[0]||w[0]==f[0]+f[0].back());
    if((one_of(w.back(),{"e","eh","o","te"})&&f.back()!=w.back())||(has(w,"tu")&&!has(f,"tu")))return false;
    const auto a=joined({w.begin()+1,w.end()}),b=joined({f.begin()+1,f.end()});
    if(w.size()==2&&w[1]=="pc"&&f.size()==3&&f[2]=="pc")return true; // "accendi PC"
    // "Bevi caff\xc3\xa8", "leggi riviste": without the article he is asking about her tastes.
    if(w.size()<f.size()&&article(f[1])&&rest(w,1)==rest(f,2))return false;
    return edits(a,b)<=(f[0].ends_with("re")?1:std::min<std::size_t>(5,std::max<std::size_t>(1,b.size()/4)));
}
}
