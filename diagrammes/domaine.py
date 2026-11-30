"""Dessine le domaine : python3 diagrammes/domaine.py

Écrit domaine.html à partir de film_radar.domain et de socle/compte.domain.
L'inventaire des modules est lu dans les domaines. Les schémas sont dessinés à la main, mais chaque nom,
chaque enchaînement et chaque état y est vérifié : au moindre écart, la page n'est pas écrite.
Avec --verifier, n'écrit rien et échoue si la page n'est plus à jour.
"""
import os
import re
import sys
from html import escape as E

W=os.path.dirname(os.path.abspath(__file__))
SOURCES=['film_radar.domain','socle/compte.domain']
ECARTS=[]

# ---- lecture des domaines
def nettoyer(t):
    return re.sub(r'(?m)("(?:[^"\\]|\\.)*")|//.*$',lambda m:m.group(1) or '',t)
def bloc(t,i):
    """Contenu entre l'accolade qui suit i et celle qui la ferme, hors chaînes."""
    i=t.index('{',i); n=0; guillemets=False
    for j in range(i,len(t)):
        c=t[j]
        if c=='"': guillemets=not guillemets
        elif not guillemets and c=='{': n+=1
        elif not guillemets and c=='}':
            n-=1
            if n==0: return t[i+1:j]
    raise ValueError('accolade non fermée')
TEXTE='\n'.join(nettoyer(open(os.path.join(W,'..',f)).read()) for f in SOURCES)
def blocs(motif,t):
    return [(m,bloc(t,m.end())) for m in re.finditer(motif,t,re.M)]
GENRES={'aggregate':'a','entity':'e','read-only entity':'ro','value':'v','domain service':'s'}
MODS=[];CORPS=[];CONTEXTES=[]
for mc,cc in blocs(r'^\s*context (\w+)',TEXTE):
    CONTEXTES.append(mc.group(1))
    for mm,cm in blocs(r'^\s*module (\w+)',cc):
        l=[];enfants=set()
        for me in re.finditer(r'^\s*(read-only entity|aggregate|entity|value|domain service) (\w+)',cm,re.M):
            k,n=GENRES[me.group(1)],me.group(2)
            if k=='a':
                e=re.search(r'entities\s*\{([^}]*)\}',bloc(cm,me.end())).group(1).split()
                enfants|=set(e); n+=', avec '+', '.join(e)
            l.append((k,n))
        MODS.append((mc.group(1),mm.group(1),[f'{k} {n}' for k,n in l if n not in enfants]))
        CORPS.append((mc.group(1),mm.group(1),cm))
EMISSIONS={}
for m,c in blocs(r'^\s*"[^"\n]+" on (\w+)(?=[^\n]*\{)',TEXTE):
    EMISSIONS.setdefault(m.group(1),set()).update(re.findall(r'emits (\w+)',c))
REACTIONS=set()
for m,c in blocs(r'^\s*reaction \w+',TEXTE):
    cmd=re.search(r'effects (\w+)',c).group(1)
    for e in re.search(r'triggered-by ([\w, \n]+?)(?=\n\s*(?:guard|effects))',c).group(1).split(','):
        REACTIONS.add((e.strip(),cmd))
NOMS=set(re.findall(r'\b(?:command|event|entity|aggregate|value|service) (\w+)',TEXTE))
MACHINES={}
for m,c in blocs(r'^\s*machine (\w+)',TEXTE):
    MACHINES[m.group(1)]=(set(re.findall(r'^\s*(?:state|final) (\w+)',c,re.M)),
                          {(a,b) for a,b in re.findall(r'^\s*(\w+)\s*--> (\w+)',c,re.M) if a!=b})

# ---- vérification des schémas
def exiger(condition,message):
    if not condition: ECARTS.append(message)
def nom(n):
    exiger(n in NOMS,f'« {n} » n\'est plus dans le domaine')
def suite(*noms):
    """Chaque nom mène au suivant, par une opération (commande → événement) ou une réaction (événement → commande)."""
    for a,b in zip(noms,noms[1:]):
        exiger(b in EMISSIONS.get(a,()) or (a,b) in REACTIONS,f'{a} ne mène plus à {b}')
def toutes_les_suites(a,*bs):
    vus={y for x,y in REACTIONS if x==a}
    exiger(vus==set(bs),f'{a} mène à {sorted(vus)}, le schéma montre {sorted(bs)}')
def machine(n,dessinees,sous_entendues=()):
    etats,fleches=MACHINES.get(n,(set(),set()))
    attendu=set(dessinees)|set(sous_entendues)
    exiger(fleches==attendu,f'machine {n} : manquent {sorted(fleches-attendu)}, en trop {sorted(attendu-fleches)}')
    exiger(etats=={x for p in attendu for x in p},f'machine {n} : les états ont changé : {sorted(etats)}')

# ---- dessin
R='var(--rose)';D='var(--dusk)';I='var(--ink)';S='var(--soft)'
def svg(w,h,body,label,mw=None):
    return f'<div class="scroll"><svg viewBox="0 0 {w} {h}" style="min-width:{mw or w*0.82:.0f}px" role="img" aria-label="{E(label)}">{body}</svg></div>'
def txt(x,y,t,size=14,fill=I,anchor='middle',wt=400,halo=True):
    h=' class="halo"' if halo else ''
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{wt}"{h}>{E(t)}</text>'
def path(d,color=S,dash=False):
    m={R:'ar',D:'ad'}.get(color,'as')
    return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="1.6"{" stroke-dasharray=\"5 5\"" if dash else ""} marker-end="url(#{m})"/>'
def lab(x,y,*ls,fill=S,anchor='middle'):
    return ''.join(txt(x,y+i*17,l,14,fill,anchor) for i,l in enumerate(ls))
# ---- carte
def ctx(x,y,w,h,name,kind,lines,core=False):
    f='var(--rose)' if core else 'var(--panel)'; c='#2a0f1a' if core else I; s='#4a1526' if core else S
    o=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{f}" stroke="{R if core else D}"/>'
    o+=txt(x+20,y+36,name,22,c,'start',600,False)+txt(x+w-20,y+35,kind,14,s,'end',400,False)
    for i,l in enumerate(lines): o+=txt(x+20,y+68+i*22,l,15,c,'start',400,False)
    return o
def ext(x,y,w,t):
    return f'<rect x="{x}" y="{y}" width="{w}" height="44" rx="22" fill="none" stroke="{D}" stroke-dasharray="4 4"/>'+txt(x+w/2,y+27,t,15,S,'middle',400,False)
b=ext(40,16,180,'Catalogue externe')+ext(930,16,220,'Source des programmes TV')+ext(40,672,180,'Google')
b+=path('M120 60V168')+lab(130,110,'fiches,','chaque nuit',anchor='start')
b+=path('M1060 60V168')+lab(1070,118,'annonces',anchor='start')
b+=path('M260 170V100H900V168')+lab(580,92,'films à reconnaître dans les programmes')
b+=path('M320 235H438')+lab(380,208,'titre,','affiche')
b+=path('M720 215H838',R)+lab(780,205,'envies',fill=R)
b+=path('M840 290H722')+lab(780,312,'diffusions')
b+=path('M900 340V390H260V342')+lab(400,382,'prochaines diffusions')
b+=path('M500 520V342')+lab(490,440,'connexions,','effacement',anchor='end')
b+=path('M660 340V518',D)+lab(670,440,'listes effacées',anchor='start',fill=S)
b+=path('M960 520V342')+lab(950,440,'consentements,','effacement',anchor='end')
b+=path('M1080 340V518',D)+lab(1090,432,'activité,','données','effacées',anchor='start')
b+=path('M130 672V632')+lab(230,699,'identité vérifiée',anchor='start')
b+=ctx(40,170,280,170,'Catalogue','générique',['Film (lecture seule)','RechercheDeFilms','IntegrationDuCatalogue'])
b+=ctx(440,170,280,170,'MesFilms','de soutien',['SuiviDeFilm','DemandeDeMarquage','ClassementDesListes'])
b+=ctx(840,170,320,170,'Radar','cœur',['Diffusion','Surveillance','AlerteDeDiffusion (agrégat)','PreferencesDAlerte'],True)
b+=ctx(40,520,1120,110,'Compte','générique, dans le socle',['CompteUtilisateur   ·   Session   ·   Consentement   ·   Effacement   ·   DemandeDExport   ·   ChangementDePolitique'])
b=b.replace('   ·   ',', ')
carte=svg(1200,730,b,'Carte des quatre contextes et de leurs échanges',900)
exiger(CONTEXTES==['Catalogue','MesFilms','Radar','Compte'],f'les contextes ont changé : {CONTEXTES}')
for n in ['Film','RechercheDeFilms','IntegrationDuCatalogue','SuiviDeFilm','DemandeDeMarquage','ClassementDesListes','Diffusion','Surveillance','AlerteDeDiffusion','PreferencesDAlerte','CompteUtilisateur','Session','Consentement','Effacement','DemandeDExport','ChangementDePolitique']: nom(n)
# ---- flux
def box(x,y,name,kind,w=176,h=54):
    nom(name.replace('|',''))
    parts=name.split('|'); 
    st={'c':(f'fill="var(--panel)" stroke="{R}"',I,4),'e':(f'fill="{D}" stroke="{D}"','#fff',27),'t':(f'fill="none" stroke="{S}" stroke-dasharray="5 4"',I,27),'x':(f'fill="none" stroke="{D}"',S,4)}[kind]
    o=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{st[2]}" {st[0]} stroke-width="1.5"/>'
    y0=y+h/2+5-(len(parts)-1)*9
    return o+''.join(txt(x+w/2,y0+i*18,p,14.5,st[1],'middle',500,False) for i,p in enumerate(parts))
P=204;X=lambda c:130+c*P
def lane(y,h,name): return f'<rect x="0" y="{y}" width="1350" height="{h}" fill="var(--lane)"/>'+lab(14,y+h/2+5,*name.split('|'),anchor='start')
def hr(c,y,rev=False):
    return path(f'M{X(c)} {y+27}H{X(c-1)+178}') if rev else path(f'M{X(c)+176} {y+27}H{X(c+1)-2}')
b=lane(0,90,'MesFilms')+lane(100,90,'Radar|Programmes')+lane(200,270,'Radar|Alertes')
y1,y2,y3,y4,y5=18,118,218,308,398
b+=hr(0,y1)+hr(0,y2)+path(f'M{X(1)+176} {y2+27}H{X(2)-2}',S,True)+hr(2,y2)+hr(3,y2)+hr(4,y2)
b+=path(f'M{X(1)+150} {y1+54}V82H{X(1)+190}V202H{X(1)+150}V{y3-2}',R)
b+=hr(1,y3)+hr(2,y3)+path(f'M{X(5)+88} {y2+54}V{y3-2}',R)
b+=path(f'M{X(3)+88} {y3+54}V{y3+68}H{X(4)+60}V{y4-2}')+path(f'M{X(5)+88} {y3+54}V{y3+68}H{X(4)+116}V{y4-2}')
b+=hr(4,y4,1)+hr(3,y4,1)+hr(2,y4,1)+hr(1,y4,1)
b+=path(f'M{X(4)} {y5+27}H{X(3)+178}')+path(f'M{X(3)} {y5+27}H{X(2)+88}V{y4+56}')
for c,y,n,k in [(0,y1,'VouloirVoirFilm','c'),(1,y1,'EnvieExprimee','e'),(0,y2,'IntegrationDue','t'),(1,y2,'IntegrerProgrammes','c'),(2,y2,'AnnoncerDiffusion','c'),(3,y2,'DiffusionAnnoncee','e'),(4,y2,'Rattacher|Automatiquement','c'),(5,y2,'DiffusionRattachee','e'),(1,y3,'MettreSousRadar','c'),(2,y3,'FilmMisSousRadar','e'),(3,y3,'AlerterDes|DiffusionsConnues','c'),(5,y3,'AlerterDeLaDiffusion','c'),(4,y4,'AlerteAEmettre','e'),(3,y4,'EmettreAlerte','c'),(2,y4,'AlerteEmise','e'),(1,y4,'ExpedierParEmail','c'),(0,y4,'EmailDepose','e'),(4,y5,'RappelDu','t'),(3,y5,'EmettreRappel','c')]: b+=box(X(c),y,n,k)
flux=svg(1350,470,b,'De l’envie à l’alerte : commandes et événements')
suite('VouloirVoirFilm','EnvieExprimee','MettreSousRadar','FilmMisSousRadar','AlerterDesDiffusionsConnues','AlerteAEmettre')
suite('IntegrationDue','IntegrerProgrammes')
suite('AnnoncerDiffusion','DiffusionAnnoncee','RattacherAutomatiquement','DiffusionRattachee','AlerterDeLaDiffusion','AlerteAEmettre','EmettreAlerte','AlerteEmise','ExpedierParEmail','EmailDepose')
suite('RappelDu','EmettreRappel','AlerteEmise')
# ---- effacement
b=lane(0,90,'Compte')+lane(100,170,'MesFilms|et Radar')+lane(280,180,'Compte')
b+=''.join(hr(i,18) for i in range(5))
b+=path(f'M{X(5)+60} 72V116',R)+path(f'M{X(5)+120} 72V90H{X(5)+188}V223H{X(5)+178}',R)
b+=path(f'M{X(5)} 145H{X(4)+178}')+path(f'M{X(5)} 223H{X(4)+178}')
b+=path(f'M{X(4)} 145H{X(3)+178}')+path(f'M{X(4)} 223H{X(3)+196}V170H{X(3)+178}')
b+=path(f'M{X(3)+88} 172V235H{X(0)+88}V296',R)
b+=''.join(hr(i,298) for i in range(5))
b+=path(f'M{X(4)+88} 352V386')+path(f'M{X(4)+88} 368H{X(5)+88}V386')+path(f'M{X(4)+88} 368H{X(3)+88}V386')
b+=path(f'M{X(2)+88} 352V386',S,True)+hr(2,388,1)+hr(1,388,1)
for c,y,n,k in [(0,18,'DemanderSuppression','c'),(1,18,'SuppressionDe|CompteDecidee','e'),(2,18,'LancerEffacement','c'),(3,18,'EffacementLance','e'),(4,18,'CommencerEffacement','c'),(5,18,'EffacementCommence','e'),(5,118,'EffacerListes','c'),(4,118,'ListesEffacees','e'),(5,196,'EffacerDonnees|DuRadar','c'),(4,196,'DonneesDuRadar|Effacees','e'),(3,118,'ComposantEfface','x'),(0,298,'NoterComposant|Efface','c'),(1,298,'CloreEffacement','c'),(2,298,'EffacementTermine','e'),(3,298,'EffacerCompte','c'),(4,298,'CompteEfface','e'),(5,298,'EffacerSessions','c'),(5,388,'Effacer|Consentements','c'),(4,388,'EffacerExports','c'),(3,388,'Effacer|Informations','c'),(2,388,'CompteAOublier','t'),(1,388,'OublierCompteEfface','c'),(0,388,'CompteOublie','e')]: b+=box(X(c),y,n,k)
eff=svg(1350,460,b,'Effacement d’un compte à travers les contextes')
suite('DemanderSuppression','SuppressionDeCompteDecidee','LancerEffacement','EffacementLance','CommencerEffacement','EffacementCommence','EffacerListes','ListesEffacees')
suite('EffacementCommence','EffacerDonneesDuRadar','DonneesDuRadarEffacees')
suite('ComposantEfface','NoterComposantEfface','ComposantNoteEfface','CloreEffacement','EffacementTermine','EffacerCompte','CompteEfface')
suite('CompteAOublier','OublierCompteEfface','CompteOublie')
suite('ExportFourni','CommencerEffacement')
toutes_les_suites('EffacementCommence','EffacerListes','EffacerDonneesDuRadar')
toutes_les_suites('CompteEfface','EffacerSessions','EffacerConsentements','EffacerExports','EffacerInformations')
toutes_les_suites('SuppressionDeCompteDecidee','LancerEffacement','FermerToutesLesSessions')
# ---- changement de politique
b=lane(0,90,'Compte')+''.join(hr(i,18) for i in range(5))
for c,n,k in [(0,'PublierChangement','c'),(1,'ChangementPublie','e'),(2,'InformerLesInscrits','c'),(3,'InformationAEnvoyer','e'),(4,'InformerUtilisateur','c'),(5,'UtilisateurInforme','e')]: b+=box(X(c),18,n,k)
pol=svg(1350,90,b,'Annonce d’un changement de la politique de confidentialité')
suite('PublierChangement','ChangementPublie','InformerLesInscrits','InformationAEnvoyer','InformerUtilisateur','UtilisateurInforme')
# ---- états
def st(x,y,n,w=124,fin=False):
    return f'<rect x="{x}" y="{y}" width="{w}" height="40" rx="20" fill="{"var(--bg)" if fin else "var(--panel)"}" stroke="{D if fin else S}" stroke-width="{3 if fin else 1.3}"/>'+txt(x+w/2,y+25,n,14.5,I,'middle',500,False)
def dot(x,y): return f'<circle cx="{x}" cy="{y}" r="6" fill="{S}"/>'
b=dot(16,130)+path('M24 130H88')+st(90,110,'alertee')
b+=path('M214 122H300V50H358')+lab(310,40,'rappel émis')
b+=path('M214 138H300V210H358')+lab(310,232,'rappel annulé')
b+=st(360,30,'rappelee')+st(360,190,'rappelAnnule')
b+=path('M214 130H638',D)+lab(440,122,'déprogrammation')
b+=path('M484 50H700V108',D)+path('M484 210H700V152',D)
b+=st(640,110,'deprogrammee',132)
b+=path('M772 130H868')+lab(820,120,'effacement')+st(870,110,'anonyme',110,True)
s1=svg(1000,250,b,'États d’une alerte',760)
def three():
    o=''
    for i,(t,a,bn,f,g) in enumerate([('Envie','sansEnvie','envie','Vouloir voir','Renoncer, ne pas aimer'),('Visionnage','nonVu','vu','Marquer vu, aimer','Démarquer vu')]):
        x=40+i*490
        o+=txt(x,24,t,16,R,'start',600)+dot(x+6,90)+path(f'M{x+14} 90H{x+48}')+st(x+50,70,a)+path(f'M{x+174} 80H{x+336}')+lab(x+255,66,f)+path(f'M{x+338} 102H{x+176}')+lab(x+255,124,g)+st(x+338,70,bn)
    x=40;y=190
    o+=txt(x,y,'Avis',16,R,'start',600)+dot(x+6,y+66)+path(f'M{x+14} {y+66}H{x+48}')+st(x+50,y+46,'sansAvis')
    o+=path(f'M{x+174} {y+56}H{x+396}')+lab(x+285,y+48,'Aimer')+path(f'M{x+398} {y+78}H{x+176}')+lab(x+285,y+98,'Retirer son avis')
    o+=st(x+398,y+46,'aime')+path(f'M{x+522} {y+56}H{x+738}')+lab(x+630,y+48,'Ne pas aimer')+path(f'M{x+740} {y+78}H{x+524}')+lab(x+630,y+98,'Aimer')+st(x+740,y+46,'naimePas')
    o+=path(f'M{x+802} {y+86}V{y+136}H{x+112}V{y+88}')+lab(x+457,y+128,'Retirer son avis, vouloir voir')
    o+=path(f'M{x+112} {y+46}V{y+14}H{x+802}V{y+44}')+lab(x+457,y+8,'Ne pas aimer')
    return o
s2=svg(1000,345,three(),'Les trois machines à états d’un suivi de film',760)
b=dot(16,60)+path('M24 60H88')+st(90,40,'actif')+path('M214 50H398')+lab(306,40,'inactif 2 ans − 30 jours')+path('M400 74H216')+lab(306,96,'activité, garder son compte')
b+=st(400,40,'averti')+path('M524 60H688',R)+lab(606,50,'30 jours, ou demande',fill=R)+st(690,40,'aEffacer')
b+=path('M152 80V140H752V82',R)+lab(452,132,'demander la suppression : définitif',fill=R)
b+=path('M814 60H878')+st(880,40,'efface',100,True)
s3=svg(1000,160,b,'États d’un compte',760)
b=dot(16,60)+path('M24 60H68')+st(70,40,'enAttente')+path('M194 60H338')+lab(266,48,'plus d’export')
b+=st(340,40,'enCours')+path('M464 60H608')+lab(536,48,'tout est effacé')+st(610,40,'termine')+path('M734 60H858')+lab(796,48,'30 jours')+st(860,40,'anonyme',110,True)
b+=path('M132 80V170H338')+lab(235,162,'retard')+path('M402 80V148')+lab(412,120,'retard',anchor='start')
b+=st(340,150,'enRetard')+path('M464 170H672V82')+lab(570,162,'tout est effacé')
s4=svg(1000,210,b,'États d’un effacement',760)
machine('AvisSurLeFilm',[('sansAvis','aime'),('aime','sansAvis'),('aime','naimePas'),('naimePas','aime'),('naimePas','sansAvis'),('sansAvis','naimePas')])
machine('EnvieDeVoirLeFilm',[('sansEnvie','envie'),('envie','sansEnvie')])
machine('VisionnageDuFilm',[('nonVu','vu'),('vu','nonVu')])
# La légende de la figure dit que l'effacement anonymise depuis n'importe quel état.
machine('VieDeLAlerte',[('alertee','rappelee'),('alertee','rappelAnnule'),('alertee','deprogrammee'),('rappelee','deprogrammee'),('rappelAnnule','deprogrammee'),('deprogrammee','anonyme')],
        [('alertee','anonyme'),('rappelee','anonyme'),('rappelAnnule','anonyme')])
machine('VieDuCompte',[('actif','averti'),('averti','actif'),('averti','aEffacer'),('actif','aEffacer'),('aEffacer','efface')])
machine('SuiviDeLEffacement',[('enAttente','enCours'),('enCours','termine'),('termine','anonyme'),('enAttente','enRetard'),('enCours','enRetard'),('enRetard','termine')])

K={'a':'Agrégat','e':'Entités','ro':'Lecture seule','v':'Valeurs','s':'Services'}
def mod(c,m,items):
    o=f'<section class="mod{" core" if c=="Radar" else ""}"><h3>{c} <span>{m}</span></h3><dl>'
    for k,t in K.items():
        l=[i.split(' ',1)[1] for i in items if i.split(' ',1)[0]==k]
        if l:
            t='Entité' if k=='e' and len(l)==1 else 'Valeur' if k=='v' and len(l)==1 else 'Service' if k=='s' and len(l)==1 else t
            o+=f'<dt>{t}</dt><dd>'+'<br>'.join(map(E,l))+'</dd>'
    return o+'</dl></section>'
mods=''.join(mod(*m) for m in MODS)
# ---- commandes et événements, tous lus dans les domaines
def puce(n,genre): return f'<span class="p {genre}">{n}</span>'
GENRE_EV={(c,n):{'temporal':'tm','external':'xt','error':'er'}[g] for c,m,t in CORPS for g,n in re.findall(r'(?m)^\s*(temporal|external|error) event (\w+)',t)}
def inventaire(c,m,t):
    ev={x.group(2):((x.group(1) or 'event').strip(),corps) for x,corps in blocs(r'^\s*(error |external |temporal )?event (\w+)',t)}
    cmds=re.findall(r'^\s*command (\w+)',t,re.M)
    cause={}
    for n,(g,corps) in ev.items():
        for x in re.findall(r'caused-by (\w+)',corps): cause.setdefault(x,[]).append(n)
    vus=set(); lignes=''
    for cmd in cmds:
        avant=sorted(e for e,x in REACTIONS if x==cmd)
        apres=sorted(EMISSIONS.get(cmd,set())|{n for n in cause.get(cmd,[]) if ev[n][0]!='error'})
        refus=sorted(n for n in cause.get(cmd,[]) if ev[n][0]=='error' and n not in EMISSIONS.get(cmd,()))
        vus|=set(avant)|set(apres)|set(refus)
        genre=lambda n:GENRE_EV.get((c,n),'ev')
        col=lambda l:' '.join(puce(n,genre(n)) for n in l)
        lignes+=f'<tr><td>{col(avant) or "appel direct"}</td><td>{puce(cmd,"cm")}</td><td>{col(apres)}</td><td>{col(refus)}</td></tr>'
    reste=sorted(set(ev)-vus)
    note='<p>Publiés par une opération interne, ou déclencheurs dans un autre module : '+' '.join(puce(n,GENRE_EV.get((c,n),'ev')) for n in reste)+'</p>' if reste else ''
    if not cmds and not ev: return ''
    tete='<tr><th>Déclenchée par</th><th>Commande</th><th>Événements</th><th>En cas de refus</th></tr>'
    table=f'<div class="scroll"><table>{tete}{lignes}</table></div>' if cmds else ''
    return f'<h3>{c} <span>{m}, {len(cmds)} commande{"s"*(len(cmds)>1)} et {len(ev)} événement{"s"*(len(ev)>1)}</span></h3>{table}{note}'
tout=''.join(inventaire(*x) for x in CORPS)
for genre in ('command','event'):
    for n in re.findall(rf'(?m)^\s*(?:error |external |temporal )?{genre} (\w+)',TEXTE):
        exiger(f'>{n}</span>' in tout,f'« {n} » manque dans l\'inventaire')
html=f'''<!doctype html>
<html lang="fr">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Domaine FilmRadar</title>
<style>
/* VOICE work
   IDEA a night control desk: who talks to whom
   PICTURE the context map, Radar lit
   COLOUR plum ground, white, rose for the core and for what crosses contexts, dusk
   TYPE Inter Tight 300 + Inter
   LAYOUT title and key, full-width map, flows, states, inventory */
:root{{color-scheme:dark;--bg:#1a0f1f;--lane:#211428;--panel:#2c1c35;--ink:#fff;--soft:#cdbfdb;--dusk:#7a6492;--rose:#ff8fa3}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip;padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px));padding-block:36px 64px}}
main{{max-width:1240px;margin:auto}}
h1{{font:300 clamp(32px,5vw,50px)/1.08 "Inter Tight",sans-serif;letter-spacing:-.02em;margin:0 0 12px;max-width:22ch}}
h2{{font:300 30px/1.15 "Inter Tight",sans-serif;margin:64px 0 8px;letter-spacing:-.01em}}
p{{max-width:68ch;margin:0 0 16px;color:var(--soft)}}
.scroll{{overflow-x:auto}}
svg{{display:block;width:100%;height:auto;font-family:Inter,system-ui,sans-serif}}
figure{{margin:16px 0 0}}
figcaption{{color:var(--soft);font-size:15px;margin-top:12px;max-width:75ch}}
.halo{{paint-order:stroke;stroke:var(--bg);stroke-width:5px;stroke-linejoin:round}}
.key{{display:flex;flex-wrap:wrap;gap:10px 24px;margin:12px 0 0;padding:0;list-style:none;color:var(--soft);font-size:15px}}
.key i{{display:inline-block;width:30px;height:16px;margin-right:8px;vertical-align:-2px;border:1.5px solid var(--rose);background:var(--panel);border-radius:2px}}
.key .ev{{background:var(--dusk);border-color:var(--dusk);border-radius:9px}}
.key .tm{{background:none;border:1.5px dashed var(--soft);border-radius:9px}}
.key .xt{{background:none;border:1.5px solid var(--dusk);border-radius:9px}}
.key .er{{background:none;border:0;border-left:4px solid var(--rose);background:var(--panel);border-radius:0}}
.tout h3{{margin:36px 0 10px}}
.tout p{{margin-top:10px}}
table{{border-collapse:collapse;width:100%;min-width:920px;table-layout:fixed}}
th{{text-align:left;font-weight:400;color:var(--soft);font-size:14px;padding:4px 10px 6px 0}}
td{{vertical-align:top;padding:7px 10px 5px 0;border-top:1px solid var(--panel);color:var(--soft);font-size:14px}}
.p{{display:inline-block;font-size:14px;line-height:1.3;color:var(--ink);padding:3px 9px;margin:0 2px 4px 0;border:1.5px solid transparent;overflow-wrap:anywhere}}
.p.cm{{background:var(--panel);border-color:var(--rose);border-radius:4px}}
.p.ev{{background:var(--dusk);border-radius:14px}}
.p.tm{{border:1.5px dashed var(--soft);border-radius:14px}}
.p.xt{{border-color:var(--dusk);border-radius:14px}}
.p.er{{background:var(--panel);border-left:4px solid var(--rose)}}
.key .ln{{height:0;border:0;border-top:2px solid var(--rose);vertical-align:4px;background:none}}
.mods{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-top:20px}}
.mod{{background:var(--panel);border-radius:6px;padding:18px}}
.mod.core{{box-shadow:inset 0 0 0 1.5px var(--rose)}}
h3{{font:600 19px/1.2 "Inter Tight",sans-serif;margin:0}}
h3 span{{font-weight:300}}
dl{{margin:8px 0 0}}
dt{{color:var(--soft);font-size:14px;margin-top:10px}}
dd{{margin:0;font-size:15px;line-height:1.45;overflow-wrap:anywhere}}
@media(max-width:1000px){{.mods{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
@media(max-width:560px){{.mods{{grid-template-columns:minmax(0,1fr)}}}}
</style>
<svg width="0" height="0" style="position:absolute;width:0" aria-hidden="true"><defs>
{"".join(f'<marker id="{i}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>' for i,c in [("ar",R),("ad",D),("as",S)])}
</defs></svg>
<main>
<h1>Quatre contextes, et une chose à réussir : l'alerte</h1>
<p>Une flèche va de celui qui fournit l'information vers celui qui s'en sert. Les pointillés entourent ce qui est extérieur à FilmRadar.</p>
<figure>{carte}<figcaption>Radar est le cœur. Il a besoin des envies de MesFilms et des films du Catalogue, auxquels il rend les diffusions. Compte est commun à toutes les applications : il prévient les autres contextes d'une connexion ou d'un effacement, et répond quand on l'interroge sur un consentement ou sur l'état d'un compte.</figcaption></figure>

<h2>De l'envie à l'alerte, deux chemins se rejoignent</h2>
<p>Le film peut être voulu avant que sa diffusion soit connue, ou après. Dans les deux cas, on arrive à la même alerte.</p>
<ul class="key"><li><i></i>commande</li><li><i class="ev"></i>événement</li><li><i class="tm"></i>échéance</li><li><i class="ln"></i>passage vers un autre module</li></ul>
<figure>{flux}<figcaption>Une commande mène à un événement par une opération, et un événement à une commande par une réaction. En pointillés, la source des programmes répond par ses annonces. Une même diffusion n'est alertée qu'une fois par utilisateur. Les e-mails déposés sont expédiés par lots.</figcaption></figure>

<h2>Supprimer un compte traverse tous les contextes</h2>
<p>CommencerEffacement est refusée tant qu'un export est en attente ; elle est relancée dès qu'il est fourni.</p>
<figure>{eff}<figcaption>ComposantEfface est ce que Compte attend de chaque contexte : la correspondance avec ListesEffacees et DonneesDuRadarEffacees sera faite par l'architecture. CloreEffacement n'est acceptée que lorsque plus aucun composant ne reste à effacer. Les sessions se ferment dès la décision. Trente jours après la fin de l'effacement, son suivi oublie le compte et ne garde qu'un numéro et des dates.</figcaption></figure>

<h2>Annoncer un changement de la politique de confidentialité</h2>
<figure>{pol}<figcaption>Chaque inscrit reçoit un e-mail, une seule fois par changement, sans rien à accepter.</figcaption></figure>

<h2>Les états à connaître</h2>
<figure>{s2}<figcaption>Un SuiviDeFilm a trois vies indépendantes. Aimer un film le marque aussi comme vu ; ne pas l'aimer retire l'envie.</figcaption></figure>
<figure style="margin-top:36px">{s1}<figcaption>AlerteDeDiffusion. Un déplacement ne change pas l'état ; l'effacement anonymise l'alerte depuis n'importe quel état.</figcaption></figure>
<figure style="margin-top:36px">{s3}<figcaption>CompteUtilisateur. En rose, les passages sans retour.</figcaption></figure>
<figure style="margin-top:36px">{s4}<figcaption>Effacement : le suivi de la suppression d'un compte. En retard, il se poursuit et l'équipe d'exploitation est alertée.</figcaption></figure>

<h2>Ce que contient chaque module</h2>
<p>Les modules du cœur sont cerclés de rose.</p>
<div class="mods">{mods}</div>

<h2>Toutes les commandes et tous les événements</h2>
<p>Les schémas plus haut ne montrent que les enchaînements principaux ; ici, rien ne manque. « Appel direct » : aucun événement ne déclenche la commande, elle vient d'un utilisateur ou d'un adaptateur.</p>
<ul class="key"><li><i></i>commande</li><li><i class="ev"></i>événement</li><li><i class="tm"></i>échéance</li><li><i class="xt"></i>venu d'un autre contexte ou de l'extérieur</li><li><i class="er"></i>erreur</li></ul>
<div class="tout">{tout}</div>
</main>'''
if ECARTS: sys.exit('Le schéma contredit le domaine, page non écrite :\n  '+'\n  '.join(ECARTS))
PAGE=os.path.join(W,'domaine.html')
if '--verifier' in sys.argv:
    if not os.path.exists(PAGE) or open(PAGE).read()!=html: sys.exit('domaine.html n\'est plus à jour : lancer python3 diagrammes/domaine.py')
    print('domaine.html est à jour')
else:
    open(PAGE,'w').write(html)
    print('domaine.html écrit')
