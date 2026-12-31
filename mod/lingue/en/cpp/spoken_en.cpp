// The English twin of spoken.cpp: same signatures, English rules. The same
// thing, line by line, is in lingue/en/file/cervello/detto.py: change both.
// In English the order looks like the present tense, so what matters is what
// stands BEFORE the verb: "read the magazine" is an order; "you read", "to
// read", "do you read", "Gino read", "just read" are not.
#include "app/spoken.hpp"
#include "game/room.hpp"
#include <algorithm>
#include <initializer_list>
#include <map>
#include <set>
#include <string>
#include <string_view>
#include <vector>

namespace lifeline::english {
// To be declared in app/spoken.hpp.
bool spoken_as_listed(const std::string& heard,const std::string& phrase,bool strict=true);
Distinct& distinct_words();
std::string plain_text(const std::string&);
std::string contractions(const std::string&);
namespace {
using Words=std::vector<std::string>;
using Set=std::set<std::string>;
using Map=std::map<std::string,std::string>;
using Pairs=std::vector<std::pair<std::string,std::string>>;
Words split(std::string_view text){
    Words r;std::size_t at=0;
    while(at<text.size()){const auto end=text.find(' ',at);if(end!=at)r.emplace_back(text.substr(at,end-at));if(end==std::string_view::npos)break;at=end+1;}
    return r;
}
std::vector<Words> phrases(std::initializer_list<const char*> list){std::vector<Words> r;for(const auto* p:list)r.push_back(split(p));return r;}
Set set_of(const char* list){const auto w=split(list);return {w.begin(),w.end()};}
bool has(const Words& words,const std::string& word){return std::find(words.begin(),words.end(),word)!=words.end();}
bool letter(char c){return c>='a'&&c<='z';}
char low(char c){return c>='A'&&c<='Z'?char(c+32):c;}

const Map& whole(){static const Map r{{"can't","can not"},{"cannot","can not"},{"won't","will not"},{"shan't","shall not"},{"ain't","is not"},{"let's","let us"},{"gonna","going to"},{"wanna","want to"},{"gotta","got to"},{"gimme","give me"},{"lemme","let me"},{"kinda","kind of"},{"sorta","sort of"},{"outta","out of"},{"lotta","lot of"},{"hafta","have to"},{"oughta","ought to"},{"dunno","do not know"},{"whatcha","what are you"},{"c'mon","come on"},{"y'all","you all"},{"ma'am","maam"},{"o'clock","oclock"},{"coulda","could have"},{"woulda","would have"},{"shoulda","should have"},{"cuz","because"},{"'cause","because"},{"'em","them"},{"'bout","about"},{"'til","until"},{"dont","do not"},{"cant","can not"},{"wont","will not"},{"didnt","did not"},{"doesnt","does not"},{"isnt","is not"},{"arent","are not"},{"wasnt","was not"},{"werent","were not"},{"havent","have not"},{"hasnt","has not"},{"hadnt","had not"},{"couldnt","could not"},{"wouldnt","would not"},{"shouldnt","should not"},{"im","i am"},{"ive","i have"},{"youre","you are"},{"youve","you have"},{"theyre","they are"},{"thats","that is"},{"whats","what is"},{"wheres","where is"},{"whos","who is"},{"hows","how is"},{"theres","there is"},{"heres","here is"},{"lets","let us"},{"doin","doing"},{"goin","going"},{"lookin","looking"},{"talkin","talking"},{"nothin","nothing"},{"somethin","something"},{"kiddin","kidding"},{"feelin","feeling"},{"thinkin","thinking"},{"tryin","trying"},{"comin","coming"},{"workin","working"},{"gettin","getting"},{"runnin","running"},{"hidin","hiding"},{"waitin","waiting"},{"sayin","saying"},{"makin","making"},{"takin","taking"}};return r;}
const Set& is_after(){static const auto r=set_of("everybody everyone everything he here how it nobody nothing she somebody someone something that there this what when where who why");return r;}
// Harmless at the head and at the tail.
const std::vector<Words>& heads(){static const auto r=phrases({"please","rio","hey","ok","okay","all right","alright","come on","now","well","so","then","and","listen","good","great","perfect","fine","sorry","excuse me","oh","ah","uh","um","er","eh","hm","hmm","yeah","yes","yep","just","quick","quickly","for now","meanwhile","go ahead and","go ahead","go and","let us"});return r;}
const std::vector<Words>& tails(){static const auto r=phrases({"please","rio","right now","right away","now","then","thanks","thank you","ok","okay","all right","alright","come on","quick","quickly","real quick","for me","for a second","for a sec","for a moment","for a minute","a second","a sec","a moment","a minute"});return r;}
// The list has bare names too ("the magazine"): they count only said like that and nothing else.
// The room adds its own, but never a verb: "head to the desk" is an order.
bool name(const std::string& word){static const auto r=set_of("a an area at bathroom bed bedroom beds behind black blue body book books bookshelf bottom box boxes branches button buttons cabinet cabinets camera can candy cans card cards cargo case cell cells center centre chair chairs chest closet closets coffee compartment computer computers control controls corpse corridor couch cup desk desks diary dispenser dispensers document documents door doors doorway drawer drawers dresser drinks eight elevator elevators emergency equipment experiment eye fifth file files first five floor four fourth from galley gap gate glass green guest hall hallway hatch her hind his holding hole horn in infirmary inner inside into journal juice juices keyboard keyboards kitchen ladies last launcher leaf left living locker lockers machine machines magazine magazines memo men message middle mirror monitor monitors mouth mug my newspaper newspapers nine note notebook notes number of on one opening outside page pages painting panel panels paper papers pc picture pictures piece plate point poster receiving record red report right room root save savepoint saving screen screens seat second section security seven sheet sheets shelf shelves shower shutter sink six slot soda sofa spot stall stalls station stomach storage suite table tables tablet tail television ten terminal terminals that the these third this those three to toilet tongue top toward towards tray tv two under vending vines vip wall white window with yellow your"),verbs=set_of("activate advance approach ask bash blast break check clean climb close come continue dash destroy dodge drink drop eat enter examine exit fetch fire flush follow get give go grab have head heal help hide hold hurry inspect investigate jump keep kick knock leave let look make move observe open operate peek pick press proceed pull push put read recover reload return run rush save search see shift shoot shut sit slide smash speak sprint stand start stay step stop switch take talk tell throw touch try turn use wait walk wash watch wipe");return r.contains(word)||(Room::now().names.contains(word)&&!verbs.contains(word));}
const std::vector<Words>& name_heads(){static const auto r=phrases({"please","rio","hey","ok","okay","all right","alright","yeah","yes"});return r;}
const std::vector<Words>& name_tails(){static const auto r=phrases({"please","rio","thanks","thank you"});return r;}
const Set& linking(){static const auto r=set_of("also and but just like maybe oh or plus so then well");return r;}
// These turn an order into a question, a denial, a supposition, a tale.
const Set& turning(){static const auto r=set_of("after already although always am anybody anyone are be because been before being bet but can could did do does done ever everybody everyone except going guess had has have having he heard hell hope how i if instead is may maybe might must need needed needs never no nobody none nope not or ought people perhaps possibly said say says shall she should since somebody someone still suppose supposed tell tells than they think thinks though thought told unless until want wanted wants was we were what when where whether which while who whose why will wish without wonder would yet you");return r;}
// These say WHICH thing: they must be the same.
const Set& telling(){static const auto r=set_of("another behind black blue bottom brown center centre eight fifth first five four fourth front gray green grey inside last left middle next nine orange other pink purple red right second seven six ten third three top two under underneath white yellow");return r;}
const Set& misheard_go(){static const auto r=set_of("goat");return r;}
const Set& misheard_go_only(){static const auto r=set_of("goat");return r;}
const Set& towards(){static const auto r=set_of("in into to toward towards");return r;}
const Map& past(){static const Map r{{"took","take"},{"taken","take"},{"went","go"},{"gone","go"},{"ran","run"},{"broke","break"},{"broken","break"},{"shot","shoot"},{"hid","hide"},{"hidden","hide"},{"sat","sit"},{"got","get"},{"gotten","get"},{"drank","drink"},{"drunk","drink"},{"ate","eat"},{"eaten","eat"},{"stood","stand"},{"came","come"},{"spoke","speak"},{"spoken","speak"},{"gave","give"},{"given","give"},{"threw","throw"},{"thrown","throw"},{"spun","spin"},{"found","find"},{"told","tell"},{"said","say"},{"saw","see"},{"seen","see"},{"woke","wake"},{"slept","sleep"},{"chose","choose"},{"kept","keep"},{"made","make"},{"left","leave"}};return r;}
const Set& same_past(){static const auto r=set_of("cut hit let put read set shut");return r;}
const Set& tale(){static const auto r=set_of("and just so then");return r;}
const Map& misheard(){static const Map r{{"reed","read"},{"reid","read"},{"chek","check"},{"czech","check"},{"cheque","check"},{"clothes","close"},{"goat","go"},{"opin","open"},{"serch","search"}};return r;}
const Map& spelled(){static const Map r{{"0","zero"},{"1","one"},{"2","two"},{"3","three"},{"4","four"},{"5","five"},{"6","six"},{"7","seven"},{"8","eight"},{"9","nine"},{"10","ten"},{"1st","first"},{"2nd","second"},{"3rd","third"},{"4th","fourth"}};return r;}
const Map& same_sound(){static const Map r{{"to","two"},{"for","four"},{"won","one"},{"ate","eight"}};return r;}
bool article(const std::string& word){static const auto r=set_of("a an her his my some that the these this those your");return r.contains(word);}
const std::vector<std::pair<Words,Words>>& ways(){
    static const auto r=[]{std::vector<std::pair<Words,Words>> x;for(const auto& [a,b]:Pairs{{"take a look inside","look inside"},{"have a look inside","look inside"},{"take a look in","look in"},{"have a look in","look in"},{"take a look under","look under"},{"take a look behind","look behind"},{"take a look around","look around"},{"have a look around","look around"},{"take a look at","look at"},{"have a look at","look at"},{"get a look at","look at"},{"lock at","look at"},{"luck at","look at"},{"check out","check"},{"open up","open"},{"search through","search"},{"look inside","look in"},{"look into","look in"},{"go over to","go to"},{"go up to","go to"},{"walk over to","walk to"},{"walk up to","walk to"},{"run over to","run to"},{"go on back","go back"},{"go on","go"}})x.emplace_back(split(a),split(b));return x;}();return r;}
const Set& particles(){static const auto r=set_of("around away back down off on out over through up");return r;}
const Set& loose(){static const auto r=set_of("away back down off on out over up");return r;}
const Pairs& opposites(){static const Pairs r{{"on","off"},{"up","down"},{"in","out"},{"inside","outside"},{"left","right"},{"front","back"},{"forward","back"},{"forward","backward"},{"forward","backwards"},{"top","bottom"},{"open","close"},{"open","shut"},{"men","ladies"},{"men","women"},{"upper","lower"},{"possible","impossible"}};return r;}
const Set& no_tail(){static const auto r=set_of("and eh either huh right");return r;}
bool away(const std::string& x){static const auto r=set_of("away from off");return r.contains(x);}
bool to(const std::string& x){static const auto r=set_of("into to toward towards");return r.contains(x);}
const Set& leaving(){static const auto r=set_of("back get go move run step walk");return r;}
const Set& habit(){static const auto r=set_of("drink eat play read smoke use watch");return r;}
const Set& mass(){static const auto r=set_of("beer candy coffee food juice milk music soda tea television tv water wine");return r;}
const std::vector<Words>& sayings(){static const auto r=phrases({"break a leg","check your head","close your eyes","go to bed","hit the road","hit the sack","move your body","open your eyes","open your heart","open your mind","read my lips","read my mind","shut your mouth","take a break","take a hike","take a seat","take care","take it easy","use your head"});return r;}
const Set& small(){static const auto r=set_of("and at by do for from go her here him in is it me no not of off on one or out so them then there these they those to too up");return r;}
unsigned places(const Words& words){
    static const std::map<std::string,unsigned> list{{"table",1u},{"tables",1u},{"desk",2u},{"desks",2u},{"locker",4u},{"lockers",4u},{"cabinet",4u},{"cabinets",4u},{"closet",4u},{"closets",4u},{"dispenser",8u},{"dispensers",8u},{"vending",8u},{"machine",8u},{"machines",8u},{"cell",16u},{"cells",16u},{"corridor",32u},{"hall",32u},{"hallway",32u},{"door",32u},{"doors",32u},{"sofa",64u},{"couch",64u},{"bed",128u},{"beds",128u},{"shelf",256u},{"shelves",256u},{"bookshelf",256u},{"chair",512u},{"chairs",512u},{"stool",512u},{"window",1024u},{"windows",1024u}};
    unsigned r=0;for(const auto& x:words)if(const auto i=list.find(x);i!=list.end())r|=i->second;return r;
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
Words rest(const Words& words,std::size_t from){return {words.begin()+std::ptrdiff_t(std::min(from,words.size())),words.end()};}
Words chain(Words a,const Words& b){a.insert(a.end(),b.begin(),b.end());return a;}
std::string joined(const Words& words){std::string r;for(const auto& w:words)r+=w;return r;}
bool digits(const std::string& x){return !x.empty()&&x.find_first_not_of("0123456789")==std::string::npos;}
bool numbered(const Set& same){return std::any_of(same.begin(),same.end(),digits);}
bool numeral(const std::string& x){for(const auto& same:distinct_words())if(same.contains(x)&&numbered(same))return true;return false;}
// The words, with digits written out, "P C" = "pc", "goto" = "go to".
Words words_of(const std::string& text){
    Words r;
    for(auto x:split(plain_text(text))){
        if(const auto i=spelled().find(x);i!=spelled().end())x=i->second;
        if(!r.empty()&&((r.back()=="p"&&x=="c")||(r.back()=="t"&&x=="v")))r.back()+=x;
        else if(x=="goto"){r.push_back("go");r.push_back("to");}
        else if(x=="pickup"){r.push_back("pick");r.push_back("up");}
        else r.push_back(x);
    }
    return r;
}
// "shutterthree", "shutter to": only when the list has the two words in a row.
Words unstick(const Words& w,const Words& f){
    Words r;for(const auto& x:w){std::size_t k=0;while(k+1<f.size()&&!(f[k].size()>=4&&x==f[k]+f[k+1]&&numeral(f[k+1])))++k;
        if(k+1<f.size()){r.push_back(f[k]);r.push_back(f[k+1]);}else r.push_back(x);}
    // "too" is "two" only when going somewhere ("go to guest room too"): "look at the camera too" means "also".
    static const auto going=set_of("dash go head return run walk");
    if(r.size()>1&&f.size()>1&&r[r.size()-2]==f[f.size()-2])if(const auto i=same_sound().find(r.back());(i!=same_sound().end()&&i->second==f.back())||(r.back()=="too"&&f.back()=="two"&&(going.contains(f.front())||name(f.front()))))r.back()=f.back();
    return r;
}
// What is left, and the word taken away just before it.
Words peel(Words w,const Words& f,std::string& before){
    const bool bare=!f.empty()&&name(f[0]);
    for(bool changed=true;changed;){
        changed=false;
        for(const auto& t:bare?name_heads():heads())if(w.size()>t.size()&&begins(w,t)&&!begins(f,t)){before=t.size()==1?t[0]:"";w=rest(w,t.size());changed=true;}
        for(const auto& t:bare?name_tails():tails())if(w.size()>t.size()&&ends(w,t)&&!ends(f,t)){w.resize(w.size()-t.size());changed=true;}
    }
    if(w.size()>1&&w[0]=="go"&&!f.empty()&&f[0]!="go"&&!bare&&w[1]==f[0])w=rest(w,1); // "go check the table"
    return w;
}
// "take a look at", "check out", "turn the TV on": as the list has it.
void same_shape(Words& w,Words& f){
    for(const auto& [a,b]:ways()){
        if(begins(w,a)&&!begins(f,a))w=chain(b,rest(w,a.size()));
        else if(begins(f,a)&&!begins(w,a)&&begins(w,b))f=chain(b,rest(f,a.size()));
    }
    if(w.size()>2&&f.size()>2){
        if(loose().contains(w.back())&&f[1]==w.back()&&f.back()!=w.back()){const auto p=w.back();w.pop_back();w.insert(w.begin()+1,p);}
        else if(loose().contains(f.back())&&w[1]==f.back()&&w.back()!=f.back()){const auto p=w[1];w.erase(w.begin()+1);w.push_back(p);}
    }
}
// Is x the verb v in another person or tense? ("opens", "opened", "taking", "took")
bool other_form(const std::string& x,const std::string& v){
    if(x==v||v.size()<2)return false;
    if(const auto i=past().find(x);i!=past().end()&&i->second==v)return true;
    const char last=v.back();const auto e=last=='e'||last=='y'?v.substr(0,v.size()-1):v;
    for(const char* tail:{"s","es","ed","d","ing"})if(x==v+tail)return true;
    if(x==v+last+"ed"||x==v+last+"ing")return true;
    return e!=v&&(x==e+"ing"||x==e+"ies"||x==e+"ied");
}
bool same_verb(const std::string& x,const std::string& v){
    if(x==v)return true;
    if(const auto i=misheard().find(x);i!=misheard().end()&&i->second==v)return true;
    return v.size()>=6&&!other_form(x,v)&&x[0]==v[0]&&x.size()>=2&&x.substr(x.size()-2)==v.substr(v.size()-2)&&edits(x,v)<=1;
}
// Another place, or "to the desks" for "from the desk".
bool elsewhere(const Words& w,const Words& f){
    const auto a=places(w),b=places(f);if(a&&b&&!(a&b))return true;
    const bool to_w=std::any_of(w.begin(),w.end(),to),to_f=std::any_of(f.begin(),f.end(),to),away_w=std::any_of(w.begin(),w.end(),away),away_f=std::any_of(f.begin(),f.end(),away);
    return (away_f&&to_w&&!away_w)||(leaving().contains(f[0])&&to_f&&away_w&&!to_w);
}
// "Two" for "one": each of the two says something the other does not.
bool another_one(const Words& w,const Words& f){
    bool said=false,listed=false;
    for(const auto& same:distinct_words()){
        const auto any=[&](const Words& words){return std::any_of(words.begin(),words.end(),[&](const auto& x){return same.contains(x);});};
        const bool a=any(w),b=any(f);said=said||(a&&!b);listed=listed||(b&&!a);
    }
    return said&&listed;
}
// "Turn off" for "turn on", "left" for "right".
bool opposite(const Words& w,const Words& f){
    const auto swapped=[&](const std::string& x,const std::string& y){return has(w,x)&&!has(f,x)&&has(f,y)&&!has(w,y);};
    return std::any_of(opposites().begin(),opposites().end(),[&](const auto& p){return swapped(p.first,p.second)||swapped(p.second,p.first);});
}
// "area b", "c one". "a" is a name only at the end or before a number, else it is the article.
Set letters(const Words& w){
    static const auto names=set_of("a b c d e f"),numbers=set_of("eight five four nine one seven six ten three two");Set r;
    for(std::size_t i=0;i<w.size();++i)if(names.contains(w[i])&&(w[i]!="a"||(i&&i==w.size()-1)||(i+1<w.size()&&numbers.contains(w[i+1]))))r.insert(w[i]);
    return r;
}
// The words after the verb, without articles: the same but for a slip of the ear.
// Word by word when they are as many ("tea cup" is not "tea mug"), else all together ("news paper").
bool close_words(const Words& a,const Words& b){
    const auto slip=[](const std::string& p,const std::string& q){return edits(p,q)<=(q.size()<5?0u:q.size()<9?1u:2u);};
    const auto same=[](const std::string& p,const std::string& q){return p==q||p==q+"s"||q==p+"s";};
    const auto x=joined(a),y=joined(b);if(same(x,y))return true;
    if(a.size()!=b.size())return slip(x,y);
    for(std::size_t i=0;i<a.size();++i)if(!same(a[i],b[i])&&!slip(a[i],b[i]))return false;
    return true;
}
// "The guest room" for "guest room one": the list has a number and he gave none, not even a misheard one. The brain asks which.
bool no_number(const Words& w,const Words& f){
    Words listed;for(const auto& same:distinct_words()){
        if(!numbered(same))continue;
        for(const auto& x:w)if(same.contains(x))return false;
        for(const auto& x:f)if(same.contains(x))listed.push_back(x);}
    for(const auto& x:w)if(x.size()>1&&!article(x)&&!small().contains(x)&&!has(f,x))for(const auto& y:listed)if(edits(x,y)<=(y.size()<5?1u:2u))return false;
    return !listed.empty();
}
// A bare name counts only as it is; "the" may be missing, the recognizer loses it.
bool same_name(Words w,Words f){
    for(auto* x:{&w,&f})if(x->size()>1&&(*x)[0]=="the")x->erase(x->begin());
    if(joined(w)==joined(f))return true;if(w.size()!=f.size())return false;
    for(std::size_t i=0;i<w.size();++i)if(w[i]!=f[i]&&!(f[i].size()>=6&&w[i][0]==f[i][0]&&edits(w[i],f[i])<=1))return false;
    return true;
}
}
Distinct& distinct_words(){return lifeline::distinct_words();} // one per room, as in Italian: app/rooms.cpp fills it
// "Don't" -> "do not", "Gino's" -> "gino s". Lower case: only plain_text needs it.
std::string contractions(const std::string& text){
    std::string t;
    for(std::size_t i=0;i<text.size();++i){ // every apostrophe is a plain one
        const auto at=[&](std::size_t k){return k<text.size()?static_cast<unsigned char>(text[k]):0u;};
        if(at(i)==0xe2&&at(i+1)==0x80&&(at(i+2)==0x98||at(i+2)==0x99)){t+='\'';i+=2;}
        else if((at(i)==0xca&&at(i+1)==0xbc)||(at(i)==0xc2&&at(i+1)==0xb4)){t+='\'';++i;}
        else t+=text[i]=='`'?'\'':low(text[i]);
    }
    const auto next=[&](std::size_t i){while(i<t.size()&&t[i]==' ')++i;std::string r;while(i<t.size()&&letter(t[i]))r+=t[i++];return r;};
    const auto one=[&](const std::string& x,std::size_t end)->std::string{
        if(const auto i=whole().find(x);i!=whole().end())return i->second;
        static const Pairs tails{{"n't"," not"},{"'m"," am"},{"'re"," are"},{"'ll"," will"},{"'ve"," have"}};
        for(const auto& [a,b]:tails)if(x.size()>a.size()&&x.ends_with(a))return x.substr(0,x.size()-a.size())+b;
        if(x.size()>2&&(x.ends_with("'d")||x.ends_with("'s"))){
            const auto stem=x.substr(0,x.size()-2),after=next(end);
            if(x.back()=='d')return stem+(after=="better"?" had":" would");
            return stem+(!is_after().contains(stem)?" s":after=="got"||after=="been"?" has":" is");
        }
        return x;
    };
    std::string r;
    for(std::size_t i=0;i<t.size();){
        std::size_t j=i;if(t[j]=='\'')++j;
        if(j>=t.size()||!letter(t[j])){r+=t[i++];continue;}
        while(j<t.size()&&letter(t[j])){while(j<t.size()&&letter(t[j]))++j;if(j+1<t.size()&&t[j]=='\''&&letter(t[j+1]))++j;}
        const auto word=t.substr(i,j-i);
        r+=word[0]=='\''&&!whole().contains(word)?"'"+one(word.substr(1),j):one(word,j);i=j;
    }
    return r;
}
std::string plain_text(const std::string& heard){
    const auto text=contractions(heard);
    std::string r;const auto space=[&]{if(!r.empty()&&r.back()!=' ')r+=' ';};
    for(std::size_t i=0;i<text.size();++i){
        const auto c=static_cast<unsigned char>(text[i]);
        if(c<0x80){if((c>='a'&&c<='z')||(c>='0'&&c<='9'))r+=char(c);else space();}
        else if(c==0xc3&&i+1<text.size()){const auto d=static_cast<unsigned char>(text[++i])|0x20u;
            if(d<=0xa5)r+='a';else if(d==0xa7)r+='c';else if(d>=0xa8&&d<=0xab)r+='e';else if(d>=0xac&&d<=0xaf)r+='i';else if(d==0xb1)r+='n';else if(d>=0xb2&&d<=0xb6)r+='o';else if(d>=0xb9&&d<=0xbc)r+='u';else space();}
        else if((c&0xc0)!=0x80)space();
    }
    while(!r.empty()&&r.back()==' ')r.pop_back();return r;
}
bool spoken_as_listed(const std::string& heard,const std::string& phrase,bool strict){
    if(heard.find('?')!=std::string::npos)return false;
    auto f=words_of(phrase);auto w=unstick(words_of(heard),f);
    if(w.empty()||f.empty())return false;
    std::string before;w=peel(w,f,before);
    if(w!=f&&std::find(sayings().begin(),sayings().end(),w)!=sayings().end())return false;
    same_shape(w,f);
    if(f[0]=="go"&&w.size()>1&&(strict?misheard_go_only():misheard_go()).contains(w[0])&&towards().contains(w[1]))w[0]="go";
    const bool bare=name(f[0]);
    for(const auto& x:w)if((turning().contains(x)||(bare&&linking().contains(x)))&&!has(f,x))return false;
    if(!bare&&w[0]!=f[0]){ // who stands before the verb? "Gino opens", "to open", "stop reading"
        if(other_form(w[0],f[0]))return false;
        const bool later=std::any_of(w.begin()+1,w.end(),[&](const auto& x){return x==f[0]||(x!="left"&&other_form(x,f[0]));});
        if(later&&!(w[0].size()<=2&&w[0]+w[1]==f[0]))return false;
    }
    if(tale().contains(before)&&same_past().contains(f[0])&&w[0]==f[0])return false; // "just read the magazine"
    if(elsewhere(w,f)||another_one(w,f)||opposite(w,f)||letters(w)!=letters(f)||no_number(w,f))return false;
    if(!strict)return true;
    for(const auto& x:w)if(telling().contains(x)&&!has(f,x))return false;
    for(const auto& x:f)if(telling().contains(x)&&!has(w,x)&&std::none_of(w.begin(),w.end(),[&](const auto& y){return !has(f,y)&&edits(x,y)<=(x.size()<5?1u:2u);}))return false;
    if(bare)return same_name(w,f);
    if(!same_verb(w[0],f[0])){
        if(w.size()<2||w[0].size()>2||w[0]+w[1]!=f[0])return false; // "re load"
        w.erase(w.begin());w[0]=f[0];
    }
    if(f.size()==1)return w.size()==1;
    if(no_tail().contains(w.back())&&f.back()!=w.back())return false;
    const auto moving=[](const Words& words){Set r;for(const auto& x:words)if(particles().contains(x))r.insert(x);return r;};
    if(moving(w)!=moving(f))return false;
    if(w.size()>1&&w[1]!=f[1]){ // "close to the door", "look like", "look for"
        static const auto never=set_of("to like enough about"),look=set_of("at in for under behind on");
        if(never.contains(w[1])||(f[0]=="look"&&look.contains(w[1])))return false;
    }
    if(f[0]=="get"&&has(w,"to")!=has(f,"to"))return false; // "get to the panel", "get the panel"
    if(w.size()>2&&w.back()=="one"&&!has(f,"one")&&has(f,w[w.size()-2])&&!article(w[w.size()-2]))return false; // "take rack one"
    Words a,b;for(const auto& x:rest(w,1))if(!article(x))a.push_back(x);for(const auto& x:rest(f,1))if(!article(x))b.push_back(x);
    // "Drink coffee", "read magazines": without the article he may be asking about her tastes.
    if(a.empty()||b.empty())return w==f;
    auto many=b;many.back()+='s';
    if((a==b||a==many)&&w.size()<f.size()&&article(f[1])&&habit().contains(f[0])&&(mass().contains(w.back())||(w.back().ends_with("s")&&!w.back().ends_with("ss"))))return false;
    return close_words(a,b);
}
}
