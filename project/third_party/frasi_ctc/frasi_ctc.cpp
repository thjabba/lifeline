#include "frasi_ctc.h"

#include <algorithm>
#include <cmath>
#include <map>
#include <sstream>
#include <stdexcept>

namespace ctc {
namespace {
// minuscole senza accenti; "▁" diventa "_". Basta per le lettere che compaiono in vocab.txt.
std::string piega(const std::string& s) {
    std::string r;
    for (size_t i = 0; i < s.size();) {
        unsigned char c = s[i];
        if (c < 0x80) { r += char(c >= 'A' && c <= 'Z' ? c + 32 : c); ++i; continue; }
        if (s.compare(i, 3, "\xE2\x96\x81") == 0) { r += '_'; i += 3; continue; }
        if (c == 0xC3 && i + 1 < s.size()) {
            const unsigned char d = static_cast<unsigned char>(s[i + 1]) & 0x1F;
            r += d < 6 ? 'a' : d == 7 ? 'c' : d >= 8 && d < 12 ? 'e' : d >= 12 && d < 16 ? 'i' : d == 17 ? 'n' : d >= 18 && d < 23 ? 'o' : d >= 25 && d < 29 ? 'u' : '?';
            i += 2; continue;
        }
        r += '?'; ++i;
        while (i < s.size() && (static_cast<unsigned char>(s[i]) & 0xC0) == 0x80) ++i;
    }
    return r;
}
}  // namespace

Vocabolario::Vocabolario(const std::string& testo) {
    std::istringstream f(testo);
    for (std::string l; std::getline(f, l);) {
        if (!l.empty() && l.back() == '\r') l.pop_back();
        const size_t k = l.rfind(' ');
        if (l.empty() || k == std::string::npos) continue;
        l.resize(k);
        const std::string p = piega(l);
        int c = -1;
        if (l == "<blk>") vuoto_ = int(classe_.size());
        else if (l != "<unk>") {
            const std::string q = p[0] == '_' ? p.substr(1) : p;
            if (q.size() == 1 && std::string(".,?:;!").find(q[0]) != std::string::npos) c = -2;
            else if (std::all_of(q.begin(), q.end(), [](char x) { return (x >= 'a' && x <= 'z') || x == '\''; })) {
                c = indice_.try_emplace(p, int(nomi_.size())).first->second;
                if (c == int(nomi_.size())) nomi_.push_back(p);
                lungo_ = std::max(lungo_, p.size());
            }
        }
        scritti_.push_back(l);
        classe_.push_back(c);
    }
    if (vuoto_ < 0) throw std::runtime_error("vocab.txt senza <blk>");
}

int Vocabolario::classe(std::string_view s) const {
    const auto i = indice_.find(std::string(s));
    return i == indice_.end() ? -1 : i->second;
}

std::string Vocabolario::ingordo(const float* lp, int T) const {
    std::string r;
    for (int t = 0, prima = -1; t < T; ++t, lp += pezzi()) {
        const int m = int(std::max_element(lp, lp + pezzi()) - lp);
        if (m != prima && m != vuoto_) r += scritti_[m];
        prima = m;
    }
    for (size_t k; (k = r.find("\xE2\x96\x81")) != std::string::npos;) r.replace(k, 3, " ");
    return !r.empty() && r[0] == ' ' ? r.substr(1) : r;
}

Suono::Suono(const Vocabolario& v, const float* lp, int T_) : T(T_), C(v.classi()), p(size_t(T) * C), b(T), bp(T) {
    for (int t = 0; t < T; ++t, lp += v.pezzi()) {
        const double m = *std::max_element(lp, lp + v.pezzi());
        libero += m;
        double* q = &p[size_t(t) * C];
        double punti = 0;
        for (int i = 0; i < v.pezzi(); ++i) {
            const int c = v.classe_[i];
            if (c == -1) continue;
            (c == -2 ? punti : q[c]) += std::exp(lp[i] - m);
        }
        b[t] = std::exp(lp[v.vuoto()] - m);
        bp[t] = b[t] + punti;
    }
}

Albero::Albero(const Vocabolario& v, const std::vector<std::string>& frasi, const Opzioni& o) {
    std::vector<std::vector<std::pair<char, int>>> figli(1);
    const auto figlio = [&](int n, char c) { for (auto& f : figli[n]) if (f.first == c) return f.second; return -1; };
    std::vector<std::array<int, 2>> salti;                               // articoli
    static const char* ARTICOLI[] = {"il", "lo", "la", "i", "gli", "le", "un", "uno", "una"};
    std::vector<int> cammino;
    for (const auto& f : frasi) {
        int n = 0;
        cammino.assign(1, 0);
        for (char c : f) {
            int m = figlio(n, c);
            if (m < 0) { m = int(figli.size()); figli[n].push_back({c, m}); figli.emplace_back(); }
            cammino.push_back(n = m);
        }
        fine_.push_back(n);
        if (o.articolo > 0)
            for (size_t i = 0; i < f.size(); ++i)
                if (f[i] == '_') {
                    size_t j = f.find_first_of("_'", i + 1);
                    if (j == std::string::npos) continue;
                    const std::string w = f.substr(i + 1, j - i - 1);
                    if (f[j] == '\'' ? w == "l" : std::any_of(std::begin(ARTICOLI), std::end(ARTICOLI), [&](const char* a) { return w == a; }))
                        salti.push_back({cammino[i], cammino[f[j] == '\'' ? j + 1 : j]});
                }
    }
    std::sort(salti.begin(), salti.end());
    salti.erase(std::unique(salti.begin(), salti.end()), salti.end());
    const int N = int(figli.size());
    struct Arco { int a, c; float w; };
    std::vector<Arco> qui;
    std::string s;
    primo_.push_back(0);
    salto_primo_.push_back(0);
    dopo_.resize(N);
    std::unordered_map<uint64_t, std::pair<int, float>> chi;             // (nodo di arrivo, classe) -> arco piu' pesante
    size_t ks = 0;
    for (int n = 0; n < N; ++n) {
        qui.clear();
        const auto cerca = [&](auto&& io, int q, float w) -> void {
            if (const int c = v.classe(s); c >= 0 && q != n) {
                const auto i = std::find_if(qui.begin(), qui.end(), [&](const Arco& x) { return x.a == q && x.c == c; });
                if (i == qui.end()) qui.push_back({q, c, w}); else i->w = std::max(i->w, w);
            }
            if (s.size() < v.piu_lungo()) for (auto [c, m] : figli[q]) { s += c; io(io, m, w); s.pop_back(); }
        };
        s.clear();
        cerca(cerca, n, 1.f);
        const int sp = n ? figlio(n, '_') : -1;
        if (sp >= 0 && o.spazio > 0) { s.clear(); cerca(cerca, sp, float(o.spazio)); }
        if (n && o.spazio > 0 && (figli[n].size() > size_t(sp >= 0))) { s = "_"; cerca(cerca, n, float(o.spazio)); }
        for (const auto& x : qui) {
            const int e = int(a_.size());
            a_.push_back(x.a); cl_.push_back(x.c); peso_.push_back(x.w);
            auto& k = chi[uint64_t(x.a) << 32 | uint32_t(x.c)];
            if (x.w > k.second) k = {e, x.w};
        }
        primo_.push_back(int(a_.size()));
        dopo_[n] = n == 0 || sp >= 0;
        for (; ks < salti.size() && salti[ks][0] == n; ++ks) { salto_a_.push_back(salti[ks][1]); salto_p_.push_back(float(o.articolo)); }
        if (const int m = figlio(n, '\''); m >= 0 && o.apostrofo > 0) { salto_a_.push_back(m); salto_p_.push_back(float(o.apostrofo)); }
        salto_primo_.push_back(int(salto_a_.size()));
    }
    for (int n : fine_) dopo_[n] = 1;
    uguale_.resize(a_.size(), -1);
    for (int n = 0; n < N; ++n)
        for (int e = primo_[n]; e < primo_[n + 1]; ++e)
            if (const auto i = chi.find(uint64_t(n) << 32 | uint32_t(cl_[e])); i != chi.end()) uguale_[e] = i->second.first;
    frase_primo_.assign(N + 1, 0);
    for (int n : fine_) ++frase_primo_[n + 1];
    for (int n = 0; n < N; ++n) frase_primo_[n + 1] += frase_primo_[n];
    frase_.resize(fine_.size());
    auto k = frase_primo_;
    for (int i = 0; i < int(fine_.size()); ++i) frase_[k[fine_[i]]++] = i;
}

void Albero::avanti(const Suono& s, const std::vector<double>& radice, std::vector<double>& uscita, std::vector<double>& tetto, double raggio) const {
    const int N = nodi(), F = frasi();
    uscita.assign(size_t(s.T + 1) * F, 0.0);
    if (!F) return;
    std::vector<double> S(N, 0.0), S2(N, 0.0), D(N, 0.0), nb(a_.size(), 0.0), nb2(a_.size(), 0.0);
    std::vector<uint8_t> ha(N, 0), hd(N, 0), he(a_.size(), 0);
    std::vector<int> vivi{0}, vivi2, partenze, archi, archi2;
    const double taglio = std::exp(-raggio);
    S[0] = radice[0]; tetto[0] = std::max(tetto[0], S[0]);
    for (int t = 0; t < s.T; ++t) {
        const double* P = &s.p[size_t(t) * s.C];
        // chi puo' partire: i nodi vivi, piu' quelli raggiunti saltando apostrofi e articoli (i salti vanno sempre in avanti)
        partenze.clear();
        for (int n : vivi) if (S[n] > 0) { D[n] = S[n]; hd[n] = 1; partenze.push_back(n); }
        for (size_t i = 0; i < partenze.size(); ++i) {
            const int n = partenze[i];
            for (int e = salto_primo_[n]; e < salto_primo_[n + 1]; ++e) {
                const int m = salto_a_[e];
                if (!hd[m]) { hd[m] = 1; D[m] = 0; partenze.push_back(m); }
                D[m] += salto_p_[e] * D[n];
            }
        }
        const double minimo = tetto[t] * taglio;
        archi2.clear();
        const auto tocca = [&](int e) { if (!he[e]) { he[e] = 1; nb2[e] = 0; archi2.push_back(e); } };
        for (int e : archi) { tocca(e); nb2[e] += nb[e] * P[cl_[e]]; }
        for (int n : partenze) {
            if (D[n] >= minimo)
                for (int e = primo_[n]; e < primo_[n + 1]; ++e) {
                    const double x = D[n] * peso_[e] - (uguale_[e] >= 0 ? nb[uguale_[e]] : 0.0);
                    if (x > 0) { tocca(e); nb2[e] += x * P[cl_[e]]; }
                }
            hd[n] = 0;
        }
        for (int e : archi) nb[e] = 0;
        vivi2.clear();
        const auto nodo = [&](int n) { if (!ha[n]) { ha[n] = 1; S2[n] = 0; vivi2.push_back(n); } };
        for (int n : vivi) { nodo(n); S2[n] += S[n] * (dopo_[n] ? s.bp[t] : s.b[t]); }
        for (int e : archi2) { nodo(a_[e]); S2[a_[e]] += nb2[e]; he[e] = 0; }
        nodo(0); S2[0] = radice[t + 1];
        for (int n : vivi) S[n] = 0;
        double top = tetto[t + 1];
        for (int n : vivi2) top = std::max(top, S2[n]);
        tetto[t + 1] = top;
        vivi.clear();
        for (int n : vivi2) {
            ha[n] = 0;
            if (S2[n] < top * taglio && n) continue;
            vivi.push_back(n); S[n] = S2[n];
            for (int i = frase_primo_[n]; i < frase_primo_[n + 1]; ++i) uscita[size_t(t + 1) * F + frase_[i]] = S2[n];
        }
        archi.clear();
        for (int e : archi2) if (S[a_[e]] > 0 && nb2[e] > 0) { nb[e] = nb2[e]; archi.push_back(e); }
    }
}

Contesto::Contesto(const Vocabolario& v, const std::string& righe, const Opzioni& o) : v_(v), o_(o) {
    std::map<char, std::vector<std::string>> per_tipo;
    std::vector<std::string> infiniti;
    std::istringstream f(righe);
    for (std::string l; std::getline(f, l);) {
        std::vector<std::string> c;
        std::istringstream g(l);
        for (std::string x; std::getline(g, x, '\t');) c.push_back(x);
        if (c.empty() || c[0].empty()) continue;
        if (c[0] == "B") { battaglia_ = true; continue; }
        per_tipo[c[0][0]].push_back(c.at(1));
        if (c[0] == "F") {
            if (c.at(4) == "1") { inf_.push_back(int(ordine_.size())); infiniti.push_back(c[1]); }
            ordine_.push_back(std::stoi(c[2])); voci_.push_back(std::stoi(c[3])); cortese_.push_back(c.at(5) == "1");
        }
    }
    base_ = Albero(v, per_tipo['F'], o);
    infiniti_ = Albero(v, infiniti, o);
    prefissi_ = Albero(v, per_tipo['P'], o);
    modali_ = Albero(v, per_tipo['M'], o);
    suffissi_ = Albero(v, per_tipo['S'], o);
    cortesia_ = Albero(v, per_tipo['C'], o);
    leghe_ = Albero(v, per_tipo['L'], o);
}

// probabilita' di dire una di queste frasi partendo dopo t fotogrammi e arrivando esattamente in fondo
std::vector<double> Contesto::coda(const Albero& a, const Suono& s) const {
    std::vector<double> r(s.T + 1, 0.0), radice(s.T + 1, 0.0), u;
    for (int t = 0; t < s.T && a.frasi(); ++t) {
        std::vector<double> tetto(s.T + 1, 0.0);
        radice[t] = 1;
        a.avanti(s, radice, u, tetto, o_.raggio);
        radice[t] = 0;
        for (int k = 0; k < a.frasi(); ++k) r[t] += u[size_t(s.T) * a.frasi() + k];
    }
    return r;
}

std::vector<Risultato> Contesto::cerca(const Suono& s, int quanti) const {
    const int T = s.T, F = base_.frasi();
    std::vector<double> inizio(T + 1, 1.0), radice, u, m, E, tetto(T + 1, 0.0), t1(T + 1, 0.0);
    for (int t = 0; t < T; ++t) inizio[t + 1] = inizio[t] * s.bp[t];
    const auto somma = [&](std::vector<double>& r, const std::vector<double>& x, int n) { for (int t = 0; t <= T; ++t) for (int k = 0; k < n; ++k) r[t] += x[size_t(t) * n + k]; };
    radice = inizio;
    prefissi_.avanti(s, inizio, u, t1, o_.raggio); somma(radice, u, prefissi_.frasi());
    base_.avanti(s, radice, E, tetto, o_.raggio);
    if (infiniti_.frasi() && modali_.frasi()) {
        std::fill(t1.begin(), t1.end(), 0.0);
        modali_.avanti(s, radice, u, t1, o_.raggio);
        m.assign(T + 1, 0.0); somma(m, u, modali_.frasi());
        infiniti_.avanti(s, m, u, tetto, o_.raggio);
        for (int t = 0; t <= T; ++t) for (size_t k = 0; k < inf_.size(); ++k) E[size_t(t) * F + inf_[k]] += u[size_t(t) * inf_.size() + k];
    }
    const auto c1 = coda(suffissi_, s), c2 = coda(cortesia_, s);
    std::map<std::vector<int>, Risultato> esiti;                         // ordine -> la sua variante migliore
    const auto chiudi = [&](const std::vector<double>& X, const std::vector<int>& prima, int voci) {
        std::vector<double> f(&X[size_t(T) * F], &X[size_t(T) * F] + F);
        for (int t = 0; t < T; ++t)
            if (c1[t] > 0 || c2[t] > 0)
                for (int k = 0; k < F; ++k) f[k] += X[size_t(t) * F + k] * (c1[t] + (cortese_[k] ? c2[t] : 0));
        std::vector<int> o;
        for (int k : prima) o.push_back(ordine_[k]);
        o.push_back(0);
        for (int k = 0; k < F; ++k) {
            if (f[k] <= 0 || voci + voci_[k] > 3) continue;
            o.back() = ordine_[k];
            const double x = std::log(f[k]);
            auto i = esiti.find(o);
            if (i != esiti.end() && i->second.punti >= x) continue;
            Risultato r{x, prima};
            r.frasi.push_back(k);
            esiti[o] = std::move(r);
        }
    };
    chiudi(E, {}, battaglia_ ? 0 : -1000);
    if (battaglia_) {
        struct Storia { std::vector<int> frasi, ordini; std::vector<double> massa; double v; int voci; };
        std::vector<Storia> storie;
        const auto raccogli = [&](const std::vector<double>& X, const std::vector<int>& prima, int voci, std::vector<Storia>& dove) {
            for (int k = 0; k < F; ++k) {
                if (voci + voci_[k] > 2) continue;
                Storia h; h.v = 0; h.voci = voci + voci_[k];
                for (int t = 0; t <= T; ++t) h.v = std::max(h.v, X[size_t(t) * F + k]);
                if (h.v < std::exp(-o_.raggio)) continue;
                h.frasi = prima; h.frasi.push_back(k);
                for (int j : h.frasi) h.ordini.push_back(ordine_[j]);
                h.massa.resize(T + 1);
                for (int t = 0; t <= T; ++t) h.massa[t] = X[size_t(t) * F + k];
                dove.push_back(std::move(h));
            }
        };
        raccogli(E, {}, 0, storie);
        for (int giro = 0; giro < 2 && !storie.empty(); ++giro) {
            std::sort(storie.begin(), storie.end(), [](const Storia& a, const Storia& b) { return a.v > b.v; });
            std::vector<Storia> buone, nuove;
            std::map<std::vector<int>, size_t> viste;                    // storie con lo stesso ordine: si sommano
            for (auto& h : storie) {
                const auto [i, nuova] = viste.try_emplace(h.ordini, buone.size());
                if (!nuova) { for (int t = 0; t <= T; ++t) buone[i->second].massa[t] += h.massa[t]; }
                else if (int(buone.size()) < o_.fila) buone.push_back(std::move(h));
                else break;
            }
            for (auto& h : buone) {
                std::fill(t1.begin(), t1.end(), 0.0);
                leghe_.avanti(s, h.massa, u, t1, o_.raggio);
                somma(h.massa, u, leghe_.frasi());
                base_.avanti(s, h.massa, E, tetto, o_.raggio);
                chiudi(E, h.frasi, h.voci);
                if (!giro && h.voci < 2) raccogli(E, h.frasi, h.voci, nuove);
            }
            storie = std::move(nuove);
        }
    }
    std::vector<Risultato> r;
    for (auto& [o, x] : esiti) r.push_back(std::move(x));
    std::sort(r.begin(), r.end(), [](const Risultato& a, const Risultato& b) { return a.punti != b.punti ? a.punti > b.punti : a.frasi.size() < b.frasi.size(); });
    if (int(r.size()) > quanti) r.resize(quanti);
    return r;
}

}  // namespace ctc

// ---- interfaccia C, per provarlo da Python
#ifdef CTC_DLL
#define API extern "C" __declspec(dllexport)
API void* ctc_vocabolario(const char* testo) { return new ctc::Vocabolario(testo); }
API void* ctc_contesto(void* v, const char* righe, const double* o) {
    ctc::Opzioni q; q.raggio = o[0]; q.apostrofo = o[1]; q.spazio = o[2]; q.articolo = o[3]; q.fila = int(o[4]);
    return new ctc::Contesto(*static_cast<ctc::Vocabolario*>(v), righe, q);
}
API void ctc_misure(void* c, int* q) { auto* k = static_cast<ctc::Contesto*>(c); q[0] = k->nodi(); q[1] = k->archi(); }
// punti[quanti]; frasi[quanti*3], -1 = niente. Ritorna quanti risultati; *libero = log del cammino libero migliore
API int ctc_cerca(void* v, void* c, const float* lp, int T, int quanti, double* punti, int* frasi, double* libero) {
    const ctc::Suono s(*static_cast<ctc::Vocabolario*>(v), lp, T);
    const auto r = static_cast<ctc::Contesto*>(c)->cerca(s, quanti);
    *libero = s.libero;
    for (size_t i = 0; i < r.size(); ++i) {
        punti[i] = r[i].punti;
        for (int j = 0; j < 3; ++j) frasi[i * 3 + j] = j < int(r[i].frasi.size()) ? r[i].frasi[j] : -1;
    }
    return int(r.size());
}
#endif
