#pragma once
#include <map>
#include <set>
#include <string>
#include <utility>
#include <vector>

namespace lifeline {
// What the game must know of a room to let Rio talk freely in it. One file per
// room, prova_rio/stanze/NNN/gioco.json (app/rooms.cpp). Orders are written in
// lower case, "go to + table"; vocabularies without ".ctx".
struct Room {
    using Orders=std::map<std::string,std::set<std::string>>; // By vocabulary.
    // Orders that become harmless once something has happened: every group of
    // conditions must hold, one pair (story flag, value) of each is enough.
    struct Sometimes {std::vector<std::vector<std::pair<unsigned,bool>>> when;std::set<std::string> orders;};
    // A guided dialogue in which she may chat while the question stays open.
    // kind: A almost every answer goes on, B none counts, C it matters which one,
    // D a riddle: the free Rio never picks an answer. Those against the clock (E)
    // and those where somebody else waits for the answer are not here at all.
    // patient: a sentence nobody has understood changes nothing in the story.
    struct Dialogue {char kind='D';bool patient=true;};
    int scene=0;                      // 0: nowhere; Rio only does what the original does.
    std::string open;                 // Vocabulary of the open room, "ai_013".
    std::set<std::string> places;     // That one and its close-ups. Any other (guided dialogue, fight, timed action) belongs to the game.
    std::set<std::string> outside,elsewhere; // Last word of an order that leaves the room, or the place where she is.
    Orders doors;                     // Orders that may lead out only from that view.
    // The closed list of orders that change nothing in the story. What is not
    // there moves the story on; no list, nothing harmless.
    Orders harmless,talk;             // talk: greetings and the like, they only make her answer.
    std::map<std::string,std::vector<Sometimes>> harmless_if;
    std::vector<unsigned> flags;      // What the brain has to be told.
    bool own_lists=false;             // stanze/NNN/commands is there.
    std::set<std::string> names;      // First words of bare names in this room's lists (app/spoken.cpp).
    std::map<std::string,Dialogue> dialogues; // stanze_attive.json, "dialoghi": empty when they are off.
    bool dialogue_waits=false;        // "dialoghi_pausa": the silence of a dialogue is not counted while she thinks and speaks.
    static Room& now(){static Room room;return room;}
};
}
