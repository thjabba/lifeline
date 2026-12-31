#pragma once
#include <set>
#include <string>
#include <vector>

namespace lifeline {
// Did the player really say that phrase of the list? The recognizer looks for
// the nearest phrase; this compares it with the text written by free hearing.
// A question, a denial, a tale or a longer sentence that contains the phrase
// is not that order. strict=false, for harmless orders: only the first three.
// The same rules, line by line, are in prova_rio/cervello/detto.py.
bool spoken_as_listed(const std::string& heard,const std::string& phrase,bool strict=true);
// Words that tell alike things of this room apart ("due" and "2", but not "uno"):
// stanze/NNN/gioco.json, "distinte". One list, one thing. If the sentence and the
// phrase have one each that the other has not, it is another order, also when it
// is a harmless one. app/rooms.cpp changes them together with Room::now().
using Distinct=std::vector<std::set<std::string>>;
Distinct& distinct_words();
// Lower case, no accents, no punctuation: the form of domande_in_lista.txt.
std::string plain_text(const std::string&);
// The same judgement for English sentences and lists: app/spoken_en.cpp, detto.py
// of cervello_en. It reads distinct_words() and Room::now().names too.
// plain_text writes contractions in full first: "Don't." is "do not".
namespace english {
bool spoken_as_listed(const std::string& heard,const std::string& phrase,bool strict); // Its default is in the file itself.
std::string plain_text(const std::string&);
}
}
