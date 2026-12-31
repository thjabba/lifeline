# GENERATO da strumenti/lingua.py: si cambia cervello/come_scena.py o lingue/en/
# Adattatore: legge un pacchetto (stanza.json) e lo presenta con gli stessi nomi di prova_rio/cervello/scena_013.py, cosi' il cervello di oggi puo' usarlo quasi senza cambiare.
# Copia di basi/stanze/strumenti/come_scena.py con due differenze: legge da ../stanze (NNN/stanza.json, comuni.json) e gli ordini innocui li legge innocui.py. Chi lo usa e' scena.py.
import json,os,re,types
import detto
Q=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','stanze_en'))
def piatta(t):
    """minuscole senza accenti, con le contrazioni sciolte ("don't" -> "do not"), come il cervello confronta le frasi"""
    import unicodedata
    return ''.join(c for c in unicodedata.normalize('NFD',detto.contrazioni(t.replace('’',"'")).lower()) if unicodedata.category(c)!='Mn')
def trova(espressione,testo):
    """cerca un'espressione vietata in un testo. Il cervello scrive "l' ombra" (spazio dopo l'apostrofo), il resto del mondo "l'ombra": si prova in tutti e due i modi, cosi' un divieto non puo' restare muto per uno spazio"""
    p=piatta(testo); return re.search(espressione,p) or re.search(espressione,re.sub(r"' ?","' ",p))
def vietato(S,testo,flag=()):
    """(parole trovate, perche') se il testo dice una cosa vietata adesso, altrimenti None. E' il controllo da usare dopo ogni risposta di Rio (cervello, giudica.py, unisci.py)"""
    M=S.PACCHETTO.get('mai_dire',{}); F=set(flag)
    for p in M.get('mai',[]):
        m=trova(p,testo)
        if m: return m[0],'non si dice mai'
    for x in M.get('finche',[]):
        if all(int(f) in F for f in x['manca']): continue
        m=trova(x['parole'],testo)
        if m: return m[0],x.get('che_cosa','')
    return None
def _flag(k): return int(k) if str(k).isdigit() else k
def carica(n,cartella=None):
    d=cartella or os.path.join(Q,'%03d'%n)
    J=json.load(open(os.path.join(d,'stanza.json'),encoding='utf-8')); C=json.load(open(os.path.join(Q,'comuni.json'),encoding='utf-8'))
    S=types.SimpleNamespace(); S.PACCHETTO=J; S.SCENA=J['scena']; S.TAPPA=J['tappe'].get('da',''); S.NOME=J['nome']
    P=J['posti']; ch={i:p['chiave'] for i,p in P.items()}; cc={i:c.get('chiave',i) for i,c in J['cose'].items()}; libero=P['libera']['vocabolario']
    O=J['ordini']; primo=[i for i,p in P.items() if p['tipo'] in('primo_piano','porta','vicino') and p.get('vocabolario')]
    con_ordini={o['vocabolario'] for o in O}      # os_119 e' una conversazione guidata (parola d'ordine): resta al gioco
    vocs={i:[v for v in [P[i]['vocabolario']]+P[i].get('altri_vocabolari',[]) if v in con_ordini] for i in primo}; primo=[i for i in primo if vocs[i]]
    S.VOCABOLARI={'libera':libero,**{ch[i]:vocs[i][0] for i in primo}}
    S.ALTRI_VOCABOLARI={v:ch[i] for i in primo for v in vocs[i][1:]}      # lo stesso posto dall'altro lato (saracinesca): il cervello deve riconoscere anche questi
    S.CELLE_POSTI=tuple(ch[i] for i,p in P.items() if p['tipo']=='sosta')
    S.NOMI_LUOGO={'libera':P['libera'].get('davanti','standing in the middle of the room'),**{ch[i]:p.get('davanti','in front of '+p.get('nome',i)) for i,p in P.items() if i in primo or p['tipo']=='sosta'}}
    S.POSTI={x.strip().lower():ch[i] for i,p in P.items() if i!='libera' for x in p.get('nomi_inglesi',[])}
    # lo stesso posto, da un altro lato, puo' avere un nome in piu' (061 "The Infirmary. go there"): vale solo se e' di un posto solo
    altri={}
    for o in (J.get('oggetti') or {}).values():
        n=[x.strip().lower() for x in o.get('nomi_inglesi') or []]
        if o.get('posto') in ch and o['posto']!='libera' and any(S.POSTI.get(x)==ch[o['posto']] for x in n):
            for x in n: altri.setdefault(x,set()).add(ch[o['posto']])
    for x,p in altri.items():
        if x not in S.POSTI and len(p)==1: S.POSTI[x]=min(p)
    S.VERBI_ANDARE=set(C['verbi_andare'])
    S.ANDARE={}; S.GIA_QUI={}; S.CELLE={}
    da_vicino={}; qui={}
    for o in O:
        b=[x for c in o['casi'] for x in c.get('battute',[])]
        va=next((c['va'] for c in o['casi'] if c.get('va') in P),None)
        if va and va!='libera' and b and not o.get('verbi') and not o.get('frasi'): da_vicino.setdefault(va,b[0])
        if o.get('verbi') and o.get('nomi') and b and o['verbi'][0].lower() in('walk','go to') and o['posto'] in P and {x.lower() for x in o['nomi']}&{x.lower() for x in P[o['posto']].get('nomi_inglesi',[])}: qui.setdefault(o['posto'],b[0])
    for i,p in P.items():
        if i=='libera': continue
        b=(p.get('battute_partendo') or [None])[0]; S.ANDARE[ch[i]]=(b,da_vicino.get(i,b))
        if i in qui: S.GIA_QUI[ch[i]]=qui[i]
        if p['tipo']=='sosta' and p.get('arrivo'):
            prima=dopo=(); f=None
            for c in p['arrivo']:
                k=next((k for k,v in c.get('flag',{}).items() if v==1 and c.get('se',{}).get(k)==0),None)
                if k: f=int(k); prima=tuple(c.get('battute',[]))
            for c in p['arrivo']:
                if f is not None and c.get('se',{}).get(str(f))==1: dopo=tuple(c.get('battute',[]))
            if f is None: prima=dopo=tuple(p['arrivo'][0].get('battute',[]))
            S.CELLE[ch[i]]=(prima,dopo,f)
    S.ARRIVO={ch[i]:p['arrivo'] for i,p in P.items() if p.get('arrivo')}
    S.SEMPLICI={((libero if k.startswith('libera|') else '*'),k.split('|',1)[1]):(tuple(v),None,None) for k,v in C['semplici'].items()}
    # risposte: (vocabolario, verbo, cosa) -> casi, nella forma che stanza_sim legge gia'
    S.RISPOSTE={}
    for o in O:
        r=[]
        for c in o['casi']:
            se=c.get('se',{}); fl=c.get('flag',{}); visto=next((int(k) for k,v in se.items() if any(d.get('se',{}).get(k)==1-v for d in o['casi']) and (any(d.get('flag',{}).get(k)==1 for d in o['casi']))),None)
            bat=[{'battuta':b} for b in c.get('battute',[])]
            r.append({'solo_se':{k:v for k,v in se.items() if str(k).isdigit()},'flag_visto':visto,'prima':bat,'dopo':bat,'flag_scritti':[int(k) for k,v in fl.items() if v==1],'oggetti':c.get('oggetti',[]),'risposta':o['codice']})
        for v in o.get('verbi',['']):
            for g in o.get('nomi',['']):
                if v or g: S.RISPOSTE.setdefault((o['vocabolario'],v.strip().lower(),g.strip().lower()),[]).extend(x for x in r)
        for f in o.get('frasi',[]): S.RISPOSTE.setdefault((o['vocabolario'],'',f.strip().lower()),[]).extend(x for x in r)
    S.SEGNI_NOSTRI=J.get('segni') or {' + '.join(x.lower() for x in o['ordine']):J['segni_nostri'][o['id']] for o in O if o['id'] in (J.get('segni_nostri') or {})}
    S.COSE=[]
    for i,c in J['cose'].items():
        x={'id':cc[i],'area':ch.get(c.get('posto')) if c.get('posto') in P else None,'parole':c.get('espressione') or r'\b(?:%s)\b'%c.get('parole','') ,'nome':c['titolo'],'sempre':c.get('sempre','')}
        if c.get('vicino'): x['vicino']=c['vicino']
        if c.get('dentro'): x['dentro']=cc.get(c['dentro'],c['dentro'])
        if c.get('dopo'): x['dopo']=[(_flag(d['flag'][0]) if len(d['flag'])==1 else tuple(map(_flag,d['flag'])),d['testo']) for d in c['dopo']]
        if c.get('prima'): x['prima']=[(_flag(d['flag'][0]) if len(d['flag'])==1 else tuple(map(_flag,d['flag'])),d['testo'],d['breve']) for d in c['prima']]
        if c.get('se'): x['se']=c['se']
        if c.get('visibile_se'): x['visibile_se']={_flag(k):v for k,v in c['visibile_se'].items()}
        S.COSE.append(x)
    S.AZIONI={e:(ch[p] if p else None,o) for e,(p,o) in J['menu'].items()}
    S.VISIBILE_SE={e:{int(k):v for k,v in x.items()} for e,x in J.get('menu_visibile_se',{}).items()}
    S.SOLO_DECISIONE={e:{int(k):v for k,v in x.items()} for e,x in J.get('menu_solo_decisione',{}).items()}
    et={o['etichetta']:o for o in O if o.get('etichetta')}
    if J.get('verbo_cosa'): S.ORDINE_DI={e:(cc.get(c,c) if c else None,v) for e,(c,v) in J['verbo_cosa'].items()}
    else: S.ORDINE_DI={e:((cc.get(et[e].get('cosa')) if e in et else next((cc[k] for k,c in J['cose'].items() if any(P[q].get('etichetta')==e for q in c.get('posti',[]))),None)),et[e]['verbo'] if e in et else e.split()[0].rstrip(':')) for e in S.AZIONI}
    S.FEMMINILI={cc[i] for i,c in J['cose'].items() if c.get('femminile',c.get('gn','ms')[0]=='f' if 'femminile' in c or not c.get('chiave') else False)}
    S.LEGGIBILI={cc[i]:_flag(c['letto']) for i,c in J['cose'].items() if c.get('letto')}
    S.POSTO_ORDINE={ch[i]:P[i]['ordine'][0] for i in primo if P[i].get('ordine')}
    S.POSTI_ITALIANI=[tuple(x) for x in J['posti_italiani']] if J.get('posti_italiani') else [(p['parole'],p['ordine'][0]) for i,p in P.items() if p.get('parole') and p['tipo']!='uscita' and p.get('ordine')]
    S.CURA=set(C['cura']['ordini']); S.PAROLE_SPECIALI=dict(C['parole_speciali'])
    S.NON_VISTI={cc[i]:(tuple(c['visto_tutto']['flag']),c['visto_tutto']['gia_note']) for i,c in J['cose'].items() if c.get('visto_tutto')}
    return S
if __name__=='__main__':
    import sys; sys.stdout.reconfigure(encoding='utf-8')
    for n in map(int,sys.argv[1:]):
        S=carica(n); print(n,S.NOME,S.TAPPA,'| posti',S.VOCABOLARI,S.CELLE_POSTI,'| cose',len(S.COSE),'| azioni',len(S.AZIONI),'| leggibili',S.LEGGIBILI)
