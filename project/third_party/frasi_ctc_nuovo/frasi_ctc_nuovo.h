// Copia di voce/ctc del 24/12/2026 con un altro nome (ctc2): serve solo all'ascolto libero della prima stanza.
// Riconoscimento a elenco chiuso sopra le uscite di un modello CTC. Nessuna dipendenza oltre alla libreria standard.
// Stesso calcolo di grafo.py (che resta il riferimento di controllo), ma visita solo le parti dell'albero ancora in gara.
#pragma once
#include <array>
#include <cstdint>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

namespace ctc2 {

struct Opzioni {
    double raggio = 30;       // si abbandona cio' che resta indietro di piu' di e^raggio
    double apostrofo = 0.1;   // peso di un apostrofo saltato ("l ascensore", "lascensore")
    double spazio = 0.01;     // peso di una parola spezzata in due o attaccata alla precedente
    double articolo = 0.1;      // peso di un articolo non detto dentro la frase
    double lettera = 2;       // premio (in log) per ogni lettera della frase: senza, il CTC preferisce le frasi corte
    double giuntura = 10;      // battaglia: quanto costa (in log) ogni ordine aggiunto in fila
    int fila = 64;            // battaglia: quante storie diverse si continuano a ogni giro
};

// Vocabolario del modello con maiuscole, accenti e punteggiatura gia' fusi.
class Vocabolario {
public:
    explicit Vocabolario(const std::string& vocab_txt);                 // contenuto di vocab.txt
    int pezzi() const { return int(classe_.size()); }
    int classi() const { return int(nomi_.size()); }
    int vuoto() const { return vuoto_; }
    int classe(std::string_view s) const;                               // -1 = non esiste
    size_t piu_lungo() const { return lungo_; }
    std::string ingordo(const float* lp, int T) const;                  // trascrizione libera
private:
    friend struct Suono;
    std::vector<std::string> scritti_, nomi_;
    std::vector<int> lettere_;                                          // quante lettere ha ogni pezzo
    std::vector<int> classe_;                                           // -1 ignorato, -2 punteggiatura
    std::unordered_map<std::string, int> indice_;
    int vuoto_ = -1;
    size_t lungo_ = 0;
};

// Probabilita' per fotogramma, divise per la migliore: il cammino libero migliore vale 1.
struct Suono {
    Suono(const Vocabolario& v, const float* lp, int T);
    int T, C;
    std::vector<double> p, b, bp;                                       // [T*C] classi; vuoto; vuoto + punteggiatura
    double libero = 0;                                                  // log del cammino libero migliore
    int sonori = 0;                                                     // fotogrammi dove il migliore non e' il vuoto
    int lettere = 0;                                                    // lettere della trascrizione libera
};

class Albero {
public:
    Albero() = default;
    Albero(const Vocabolario& v, const std::vector<std::string>& frasi, const Opzioni& o);
    // radice[t], t = 0..T: massa presente nella radice dopo t fotogrammi. uscita[t*frasi + k]: massa di chi ha finito la frase k.
    // tetto[t]: il migliore visto a quell'istante (di tutti i giri), per abbandonare chi e' troppo indietro.
    void avanti(const Suono& s, const std::vector<double>& radice, std::vector<double>& uscita, std::vector<double>& tetto, double raggio) const;
    int frasi() const { return int(fine_.size()); }
    int nodi() const { return int(primo_.size()) - 1; }
    int archi() const { return int(a_.size()); }
private:
    std::vector<int> primo_, a_, cl_, uguale_, fine_, salto_a_;         // archi ordinati per nodo di partenza
    std::vector<float> peso_, salto_p_;
    std::vector<int> salto_primo_, frase_primo_, frase_;
    std::vector<uint8_t> dopo_;
};

struct Risultato {
    double punti;                                                       // per scegliere: puro + premi - penalita'
    double puro;                                                        // log-probabilita' rispetto al cammino libero migliore (0 = uguale)
    int lettere;
    std::vector<int> frasi;                                             // indici (piu' di uno solo in battaglia)
};

// Le sei misure da cui nasce la fiducia, e la fiducia fra 0 e 1 (regressione logistica: pesi in frasi_ctc.cpp, ricavati con impara.py).
std::array<double, 6> misure(const std::vector<Risultato>& r, const Suono& s);
// Vale 0 se la trascrizione libera ha meno di 4 lettere ogni 10 della frase: e' rumore scambiato per parola.
double fiducia(const std::vector<Risultato>& r, const Suono& s);

// Dal suono (16 kHz, -1..1) all'ingresso del modello: [80 * fotogrammi] log-mel come NeMo, dopo aver tolto il rumore costante.
// fotogrammi = quanti / 160 + 2 * bordo.
// Tensori ONNX: audio_signal float [1, 80, fotogrammi], length int64 [1]; uscita logprobs float [1, T, 513].
// Prima porta il volume a "livello" (ampiezza efficace del decimo piu' forte), cosi' il microfono basso non cambia niente.
// Poi aggiunge "bordo" fotogrammi quasi muti prima e dopo: senza, un ordine registrato a filo perde la prima o l'ultima parola.
struct Pulizia { double forza = 2.5, resto = 0.02, quieti = 0.2; int bordo = 20; double muto = 1e-3, livello = 0.1; };
std::vector<float> logmel(const float* campioni, int quanti, const Pulizia& p = {});

// File di testo prodotto da motore.py (righe), una riga per frase:  tipo TAB lettere TAB ordine TAB voci TAB infinito TAB cortese
// ordine: numeri separati da virgola; frasi con gli stessi numeri sono lo stesso ordine per il gioco
// tipo: F frase, P prefisso, M modale, S suffisso, C cortesia, L legame, B (riga unica) = battaglia
class Contesto {
public:
    Contesto(const Vocabolario& v, const std::string& righe, const Opzioni& o);
    std::vector<Risultato> cerca(const Suono& s, int quanti) const;     // il migliore per ogni ordine diverso, dal piu' probabile
    int nodi() const { return base_.nodi(); }
    int archi() const { return base_.archi(); }
private:
    std::vector<double> coda(const Albero& a, const Suono& s) const;
    const Vocabolario& v_;
    Opzioni o_;
    bool battaglia_ = false;
    Albero base_, infiniti_, prefissi_, modali_, suffissi_, cortesia_, leghe_;
    std::vector<int> inf_, voci_, lettere_;
    std::vector<std::vector<int>> ordine_;                              // che cosa ne capisce il gioco; in fila si accodano
    std::vector<uint8_t> cortese_;
};

}  // namespace ctc
