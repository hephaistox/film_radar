# Socle commun des applications

Politiques et exigences communes à toutes les applications, sans référence à aucune d'elles.

| Fichier                      | Contenu                                                                                                                                                                                                    | S'applique à              |
|------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------|
| `organisation.prd`           | politiques et fonctionnalités communes                                                                                                                                                                     | toute application         |
| `socle_commun.sysreq`        | affichage, traceurs, sécurité du serveur, testabilité, informations légales, compatibilité, accessibilité, livraison, code, journaux et mesure, exploitation, page « Performances », chaîne de déploiement | toute application         |
| `socle_compte.sysreq`        | connexion sans mot de passe, données personnelles, consentement aux e-mails                                                                                                                                | applications avec comptes |
| `compte.domain`              | modèle de domaine des comptes : `socle_compte.sysreq` et REQ-LEG-007                                                                                                                                       | applications avec comptes |
| `socle_web.sysreq`           | impression, sobriété, déploiement, référencement, sécurité, accessibilité et mesure web                                                                                                                    | applications web          |
| `socle_app_installee.sysreq` | mise à jour, sécurité et accessibilité                                                                                                                                                                     | applications installées   |

## Adopter le socle

Dans son propre `.sysreq`, l'application :

1. déclare une exigence de conformité à chaque socle qui la concerne ;
2. fixe ses paramètres : pages ou écrans principaux (REQ-SOB-005, REQ-CHD-004, REQ-CHD-005), outils de sa chaîne de déploiement (REQ-CHD), dans sa liaison technique, limites de taille, de durée, de débit et capacité par point d'entrée (REQ-SEC-006 à 008, 015, 016), seuils d'alerte de sécurité (REQ-JRN-011), liste des exploitants (REQ-SEC-020), limites de reprise des appels (REQ-EXP-006), fournisseurs d'identité et types d'e-mails facultatifs (REQ-CPT-012, REQ-CPT-023), langue par défaut, valeurs des informations légales ;
3. déclare chaque dérogation par une exigence qui nomme l'exigence du socle et en donne la raison.

## Évoluer

- Le socle n'a ni version ni étiquette : sa branche `main` fait foi.
- Il se modifie dans son propre dépôt, jamais depuis une application.
- Chaque application récupère `main` quand elle le décide, et relit ce qui a changé avant de l'accepter :
  une exigence ajoutée, durcie ou retirée peut la rendre non conforme.
- Un identifiant n'est jamais réutilisé. Ceux d'`organisation.prd` commencent à 901.

Une application intègre le socle dans son dossier `socle/`. La première fois :

```sh
git subtree add --prefix=socle <adresse du dépôt du socle> main --squash
```

Ensuite, sans modification en cours :

```sh
git subtree pull --prefix=socle <adresse du dépôt du socle> main --squash
```

Ne pas utiliser `git subtree push` : il peut apporter ici l'historique de l'application.

## Vérifier

`specy validate` contrôle chaque fichier, mais pas les références d'un fichier à l'autre.
