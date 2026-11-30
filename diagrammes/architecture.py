"""Dessine l'architecture : python3 diagrammes/architecture.py

Écrit architecture.html à partir de film_radar.arch et de stack-binding.yaml.
Les tableaux sont lus dans ces fichiers. Les schémas sont dessinés à la main, mais tout composant doit y figurer et chaque
flèche y est vérifiée. Le câblage et la couverture des exigences sont contrôlés : au moindre écart, la page n'est pas écrite.
Avec --verifier, n'écrit rien et échoue si la page n'est plus à jour.
"""
import os
import re
import sys
from html import escape as E

W=os.path.dirname(os.path.abspath(__file__))
def lire(f): return open(os.path.join(W,'..',f)).read()
def sans_commentaires(t): return re.sub(r'(?m)("[^"]*")|//.*$',lambda m:m.group(1) or '',t)
S=sans_commentaires(lire('film_radar.arch'))
DOM=sans_commentaires(lire('film_radar.domain'))+sans_commentaires(lire('socle/compte.domain'))
ECARTS=[]
def exiger(c,m):
    if not c: ECARTS.append(m)
def bloc(t,i):
    i=t.index('{',i);n=0;q=False
    for j in range(i,len(t)):
        c=t[j]
        if c=='"': q=not q
        elif not q and c=='{': n+=1
        elif not q and c=='}':
            n-=1
            if n==0: return t[i+1:j]
    raise ValueError('accolade non fermée')

# ---- lecture
ELEMENTS={}
for m in re.finditer(r'(?m)^ *(person|externalSystem|container|component) (\w+)',S):
    debut=m.start(); fin=re.search(r'(?m)^ *(?:person|externalSystem|container|component|system|channel|connect) \w',S[m.end():])
    seg=S[debut:m.end()+(fin.start() if fin else 0)]
    d=re.search(r'::\s*"([^"]*)"',seg.split('{')[0])
    ELEMENTS[m.group(2)]={'genre':m.group(1),'texte':d.group(1) if d else '',
        **{k:re.findall(rf'(?m)^ *{k} (\w+(?: to \w+)?)',seg) for k in ('provides','requires','publishes','subscribes')}}
CONN=[dict(de=a,port=b,vers=c,cible=d,par=e,style=f,meta=dict(re.findall(r'(\w+) = ([\w.]+)',g or '')))
      for a,b,c,d,e,f,g in re.findall(r'connect (\w+)(?:\.(\w+))?\s*-> (\w+)(?:\.(\w+))?\s+over "([^"]+)" (\w+)(?:\s*:: "[^"]*")?(?:\s*meta \{([^}]*)\})?',S)]
CANAUX={m.group(1):dict(meta=dict(re.findall(r'(\w+) = (\d+)',m.group(2) or '')),porte=re.findall(r'\w+',m.group(3)))
        for m in re.finditer(r'channel (\w+) on \w+(?:\s*:: "[^"]*")?(?:\s*meta \{([^}]*)\})?\s*\{\s*carries ([^}]*)\}',S)}
EMET={};ABONNES={}
for n,e in ELEMENTS.items():
    for p in e['publishes']:
        t,c=p.split(' to '); EMET.setdefault(c,{}).setdefault(t,[]).append(n)
        exiger(t in CANAUX.get(c,{}).get('porte',()),f'{n} publie {t} sur {c}, qui ne le porte pas')
    for c in e['subscribes']: ABONNES.setdefault(c,[]).append(n); exiger(c in CANAUX,f'{n} écoute {c}, inconnu')
for c,d in CANAUX.items():
    exiger(set(d['porte'])==set(EMET.get(c,{})),f'canal {c} : sans émetteur {set(d["porte"])-set(EMET.get(c,{}))}')
    exiger(c in ABONNES,f'canal {c} sans abonné')
for n,e in ELEMENTS.items():
    for r in e['requires']:
        l=[k for k in CONN if k['de']==n and k['port']==r]
        exiger(len(l)==1,f'{n}.{r} : {len(l)} connecteur')
for k in CONN:
    exiger(k['de'] in ELEMENTS and k['vers'] in ELEMENTS,f'connecteur {k["de"]} → {k["vers"]} : élément inconnu')
    if k['cible']: exiger(k['cible'] in ELEMENTS[k['vers']]['provides'],f'{k["vers"]} ne fournit pas {k["cible"]}')
    if k['port']: exiger(k['port'] in ELEMENTS[k['de']]['requires'],f'{k["de"]} ne requiert pas {k["port"]}')
    if ELEMENTS[k['vers']]['genre']=='externalSystem': exiger('delaiMs' in k['meta'],f'{k["de"]} → {k["vers"]} : délai et reprises non réglés')
for m in re.findall(r'(?m)^ *module (\w+)',DOM): exiger(re.search(rf'realizes module {m}\b',S),f'module {m} non réalisé')
for e in re.findall(r'temporal event (\w+)',DOM): exiger(e in CANAUX['echeances']['porte'],f'échéance {e} absente')
for e in re.findall(r'import (?:event|value type) (\w+)',S): exiger(re.search(rf'(?:event|value) {e}\b',DOM),f'{e} importé mais absent du domaine')
# Hors de cette architecture : applications installées, revue de code, licences.
HORS={'REQ-NFR-015','REQ-COD-001','REQ-EXP-002'}
sat=set(re.findall(r'REQ-\w+-\d+',' '.join(re.findall(r'satisfies \[([^\]]*)\]',S))))
EXIG=set()
for f in ['film_radar.sysreq','socle/socle_commun.sysreq','socle/socle_web.sysreq','socle/socle_compte.sysreq']:
    EXIG|=set(re.findall(r'(?m)^  (REQ-\w+-\d+) "',lire(f)))
exiger(not EXIG-sat-HORS,f'exigences non affectées : {sorted(EXIG-sat-HORS)}')
exiger(not sat-EXIG,f'exigences inconnues : {sorted(sat-EXIG)}')
Y=lire('stack-binding.yaml')
for p in {k['par'] for k in CONN}: exiger(f'"{p}":' in Y,f'protocole sans liaison technique : {p}')
def liste_yaml(cle): return re.findall(r'\w+',re.search(rf'(?m)^  {cle}: \[([^\]]*)\]',Y).group(1))
SOCLE=liste_yaml('composants'); PORTS=liste_yaml('portsVersLApplication')
for n in SOCLE: exiger(n in ELEMENTS,f'{n} est dans le socle mais absent de l\'architecture')
for k in CONN:
    if k['de'] in SOCLE and ELEMENTS.get(k['vers'],{}).get('genre')=='component' and k['vers'] not in SOCLE:
        exiger(k['port'] in PORTS,f'{k["de"]}, du socle, dépend de {k["vers"]}, propre à FilmRadar')
ECH=set(re.findall(r'(?:event) (\w+)',sans_commentaires(lire('film_radar.domain'))))-set(re.findall(r'event (\w+)',sans_commentaires(lire('socle/compte.domain'))))
for n in set(SOCLE)-{'Ordonnanceur'}:
    for p in ELEMENTS[n]['publishes']: exiger(p.split(' to ')[0] not in ECH,f'{n}, du socle, publie un événement propre à FilmRadar : {p}')
def lignes_yaml(section):
    corps=re.search(rf'(?ms)^{section}:\n(.*?)(?=^\S|\Z)',Y).group(1)
    for n,v in re.findall(r'(?m)^  (\S[^:]*):\s*\{(.*?)\}',corps):
        yield n,dict((a.strip(),b.strip().strip('"')) for a,b in re.findall(r'(\w+): ("[^"]*"|[^,}]+)',v))

# ---- dessin
R='var(--rose)';D='var(--dusk)';I='var(--ink)';SO='var(--soft)'
DESSINES=set()
def txt(x,y,t,size=14,fill=I,anchor='middle',wt=400):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{wt}">{E(t)}</text>'
def lab(x,y,t,anchor='middle',fill=SO): return f'<g class="halo">{txt(x,y,t,13.5,fill,anchor)}</g>'
def path(d,color=SO,dash=False):
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.6"{" stroke-dasharray=\"5 5\"" if dash else ""} marker-end="url(#{"ar" if color==R else "as"})"/>'
def box(x,y,w,n,genre='c',h=46,titre=None,suivi=True):
    if suivi: DESSINES.add(n); exiger(n in ELEMENTS,f'« {n} » n\'est plus dans l\'architecture')
    st={'c':(f'fill="var(--panel)" stroke="{D}"',4),'l':(f'fill="var(--panel)" stroke="{R}"',4),'x':(f'fill="none" stroke="{D}" stroke-dasharray="4 4"',23),
        's':(f'fill="{D}" stroke="{D}"',10),'p':(f'fill="none" stroke="{SO}"',23)}[genre]
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{st[1]}" {st[0]} stroke-width="1.5"/>'+txt(x+w/2,y+h/2+5,titre or n,14,I,'middle',500)
def bande(y,h,t): return f'<rect x="176" y="{y}" width="860" height="{h}" rx="6" fill="var(--lane)"/>'+txt(190,y+22,t,13.5,SO,'start')
def vers(a,b):
    exiger(any(k['de']==a and k['vers']==b for k in CONN),f'{a} n\'est plus connecté à {b}')
def par_canal(a,t,b):
    exiger(any(a in EMET.get(c,{}).get(t,()) and b in ABONNES.get(c,()) for c in CANAUX),f'{t} ne va plus de {a} à {b}')
def svg(w,h,b,label,mw): return f'<div class="scroll"><svg viewBox="0 0 {w} {h}" style="min-width:{mw}px" role="img" aria-label="{E(label)}">{b}</svg></div>'

b=f'<rect x="160" y="84" width="892" height="622" rx="10" fill="none" stroke="{SO}"/>'+lab(1040,104,'Application','end')
for i,n in enumerate(['Visiteur','Utilisateur','Exploitant']): b+=box(190+i*150,10,130,n,'p',40)
b+=box(880,10,150,'Supervision','x',40)
b+=bande(112,124,'')+txt(390,134,'Pages, à la demande',13.5,SO,'start')
b+=path('M275 50V142')+path('M405 50V72H285V142').replace(' marker-end="url(#as)"','').replace('V72H285V142','V70H275')+path('M555 50V70H275').replace(' marker-end="url(#as)"','')
b+=box(190,144,170,'ServeurHttp')+path('M360 167H388')+box(390,144,190,'ProtectionDesEntrees')+path('M580 167H608')+box(610,144,150,'PagesWeb')
b+=box(790,144,230,'PointDeControle')+path('M955 50V142')
b+=box(390,190,190,'LimitesDeRequetes','c',36)+box(610,190,190,'RessourcesStatiques','c',36)

b+=bande(250,148,'Métier')+path('M685 226V249')
M=['Films','Suivi','Programmes','Alertes','Identite','Connexion','Consentements','ChangementsDePolitique','DroitsRgpd']
for i,n in enumerate(M): b+=box(190+(i%5)*168,282+(i//5)*58,156 if n!='ChangementsDePolitique' else 190,n,'l' if n in('Programmes','Alertes') else 'c') if i<7 else box(526 if i==7 else 724,340,190 if i==7 else 110,n)
b+=box(842,340,178,'CollecteDeFilmRadar')
b+=bande(412,116,'Lots, hors des pages')
for x,w,n in [(190,150,'Ordonnanceur'),(352,190,'MoteurDEvenements'),(554,220,'IntegrationDuCatalogue'),(862,158,'Courrier')]: b+=box(x,450,w,n,'l')
b+=bande(542,150,'Technique, pour tous')
for i,n in enumerate(['JournauxEtMesures','Liens','Affiches','Reglages','AppelsSortants','AccesAuxDonnees']): b+=box(190+(i%4)*208,574+(i//4)*56,190,n)
for x,n in [(176,'BaseDeDonnees'),(480,'Affichotheque'),(784,'RegistreDesEffacements')]: b+=box(x,760,250,n,'s',50)
b+=path('M301 692V758')+lab(310,734,'SQL','start')+path('M605 692V758')+lab(615,734,'affiches','start')+path('M909 692V758')+lab(919,734,'suppressions décidées','start')
for y,n in [(284,'SourceDesProgrammesTv'),(342,'Google'),(424,'CatalogueExterne'),(482,'Messagerie')]: b+=box(1130,y,200,n,'x',44)
b+=path('M1036 306H1128',R)+path('M1036 364H1128')+path('M1036 446H1128',R)+path('M1036 504H1128',R)
for a,c in [('Visiteur','ServeurHttp'),('Utilisateur','ServeurHttp'),('Exploitant','ServeurHttp'),('Supervision','PointDeControle'),('ServeurHttp','ProtectionDesEntrees'),('ProtectionDesEntrees','PagesWeb'),('ProtectionDesEntrees','LimitesDeRequetes'),('PagesWeb','RessourcesStatiques'),('Programmes','SourceDesProgrammesTv'),('Connexion','Google'),('IntegrationDuCatalogue','CatalogueExterne'),('Courrier','Messagerie'),('AccesAuxDonnees','BaseDeDonnees'),('Affiches','Affichotheque'),('DroitsRgpd','RegistreDesEffacements')]: vers(a,c)
vue=svg(1340,820,b,'Vue des composants, de ce qui les appelle et de ce qu’ils appellent',1000)

def ligne(y,titre,etapes,larg=150,pas=205):
    o=f'<rect x="0" y="{y}" width="1340" height="104" rx="6" fill="var(--lane)"/>'+txt(14,y+57,titre,14,SO,'start')
    for i,(n,genre,fl) in enumerate(etapes):
        x=110+i*pas
        o+=box(x,y+38,larg,n,genre,44,{'IntegrationDuCatalogue':'Intégration'}.get(n))
        if i:
            o+=path(f'M{x-pas+larg} {y+60}H{x-2}',R if genre=='x' else SO,bool(fl))
            if fl: o+=lab(x-(pas-larg)/2,y+26,fl)
            a=etapes[i-1][0]
            par_canal(a,fl,n) if fl else vers(a,n)
    return o
b=ligne(0,'Catalogue',[('Ordonnanceur','l',''),('IntegrationDuCatalogue','l','IntegrationDuCatalogueDue'),('CatalogueExterne','x','')])
x=110+3*205
b+=box(x,12,150,'Films','c',36)+box(x,56,150,'Affiches','c',36)
b+=path(f'M400 38V20H{x-2}')+path(f'M400 82V92H{x-40}V74H{x-2}'); vers('IntegrationDuCatalogue','Films'); vers('IntegrationDuCatalogue','Affiches')
b+=ligne(114,'Alertes',[('Ordonnanceur','l',''),('Programmes','l','IntegrationDue'),('Alertes','l','DiffusionRattachee'),('Alertes','l','AlerteAEmettre'),('Courrier','l','Courriel'),('Messagerie','x','')])
b+=path('M1005 196V210H800V198',SO,True)+lab(902,206,'ResultatDEnvoi'); par_canal('Courrier','ResultatDEnvoi','Alertes')
lots=svg(1340,220,b,'Les lots du catalogue et des alertes',1100)
for n,e in ELEMENTS.items():
    if n!='Application': exiger(n in DESSINES,f'« {n} » n\'est pas dessiné')

# ---- tableaux
def table(tete,lignes,mw=920):
    return f'<div class="scroll"><table style="min-width:{mw}px"><tr>'+''.join(f'<th>{t}</th>' for t in tete)+'</tr>'+''.join('<tr>'+''.join(f'<td>{c}</td>' for c in l)+'</tr>' for l in lignes)+'</table></div>'
def secondes(ms): return f'{int(ms)/1000:g} s'.replace('.',',')
t_appels=table(['Appel','Protocole','Délai maximal','Essais','Attente entre deux essais'],
    [(f'{k["de"]} → {k["vers"]}',k['par'],secondes(k['meta']['delaiMs']),k['meta']['essais'],
      f'{secondes(k["meta"]["premierDelaiMs"])}, doublée jusqu\'à {secondes(k["meta"]["delaiMaxMs"])}, ± {float(k["meta"]["partAleatoire"])*100:.0f} %' if 'premierDelaiMs' in k['meta'] else 'aucune reprise') for k in CONN if 'delaiMs' in k['meta']])
t_canaux=table(['Canal','Messages','Émis par','Reçus par','Lot'],
    [(c,'<br>'.join(d['porte']),'<br>'.join(sorted({x for l in EMET[c].values() for x in l})),'<br>'.join(ABONNES[c]),
      f'{d["meta"]["lot"]} toutes les {d["meta"]["toutesLesSecondes"]} s' if d['meta'] else 'au fil de l\'eau') for c,d in CANAUX.items()])
t_caches=table(['Donnée','Où','Durée','Raison'],[(re.sub(r'([A-Z])',r' \1',n).lower(),v.get('ou',''),v.get('duree',''),v.get('raison','')) for n,v in lignes_yaml('caches')])
t_libs=table(['Usage','Bibliothèque','Version'],[(re.sub(r'([A-Z])',r' \1',n).lower(),v['lib'],v.get('version','')) for n,v in lignes_yaml('libraries')],600)
t_comp=table(['Composant','Destiné au','Rôle','Fournit','Utilise'],
    [(f'<strong>{n}</strong>','socle' if n in SOCLE else 'FilmRadar',E(e['texte']),'<br>'.join(e['provides']),'<br>'.join(e['requires'])) for n,e in ELEMENTS.items() if e['genre'] in('component','container') and n!='Application'])
html=f'''<!doctype html>
<html lang="fr">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Architecture FilmRadar</title>
<style>
:root{{color-scheme:dark;--bg:#1a0f1f;--lane:#211428;--panel:#2c1c35;--ink:#fff;--soft:#cdbfdb;--dusk:#7a6492;--rose:#ff8fa3}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip;padding:36px max(5vw,16px) 64px}}
main{{max-width:1240px;margin:auto}}
h1{{font:300 clamp(32px,5vw,50px)/1.08 "Inter Tight",system-ui,sans-serif;letter-spacing:-.02em;margin:0 0 12px;max-width:24ch}}
h2{{font:300 30px/1.15 "Inter Tight",system-ui,sans-serif;margin:64px 0 8px;letter-spacing:-.01em}}
p{{max-width:68ch;margin:0 0 16px;color:var(--soft)}}
.scroll{{overflow-x:auto}}
svg{{display:block;width:100%;height:auto;font-family:Inter,system-ui,sans-serif}}
figure{{margin:16px 0 0}}
figcaption{{color:var(--soft);font-size:15px;margin-top:12px;max-width:75ch}}
.halo text{{paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round}}
table{{border-collapse:collapse;width:100%}}
th{{text-align:left;font-weight:400;color:var(--soft);font-size:14px;padding:4px 14px 6px 0}}
td{{vertical-align:top;padding:8px 14px 8px 0;border-top:1px solid var(--panel);font-size:14px;line-height:1.45;overflow-wrap:anywhere}}
td strong{{font-weight:600;overflow-wrap:normal}}
</style>
<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>
{"".join(f'<marker id="{i}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>' for i,c in [("ar",R),("as",SO)])}
</defs></svg>
<main>
<h1>Un seul bloc, et des lots à côté des pages</h1>
<p>Les pages lisent la base de FilmRadar. Ce qui vient de l'extérieur, ou y part, passe par des lots : leurs composants et leurs appels sont en rose. En pointillés, ce qui n'est pas à nous.</p>
<figure>{vue}<figcaption>Seule la connexion avec Google fait attendre une page. Le registre des effacements et les affiches sont gardés hors de la base : le premier doit survivre à une restauration, les secondes alourdiraient les sauvegardes.</figcaption></figure>

<h2>Les lots</h2>
<p>En pointillés, un message déposé dans une file ; en trait plein, un appel.</p>
<figure>{lots}<figcaption>Chaque étape reprend seule ce que la précédente a déposé. Un message traité deux fois n'a d'effet qu'une fois.</figcaption></figure>

<h2>Appels sortants et reprises</h2>
<p>Après ces essais, un lot garde sa tâche en file pour son passage suivant. Le code de Google ne sert qu'une fois : le retenter échouerait toujours.</p>
{t_appels}

<h2>Canaux</h2>
{t_canaux}

<h2>Caches</h2>
{t_caches}

<h2>Bibliothèques</h2>
{t_libs}

<h2>Composants</h2>
{t_comp}
</main>'''
if ECARTS: sys.exit('Architecture à corriger, page non écrite :\n  '+'\n  '.join(ECARTS))
PAGE=os.path.join(W,'architecture.html')
if '--verifier' in sys.argv:
    if not os.path.exists(PAGE) or open(PAGE).read()!=html: sys.exit('architecture.html n\'est plus à jour : lancer python3 diagrammes/architecture.py')
    print('architecture.html est à jour')
else:
    open(PAGE,'w').write(html)
    print('architecture.html écrit')
