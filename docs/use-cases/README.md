# Modèle des cas d'utilisation — StudyNova

> Construit selon les règles de [methode.md](methode.md) (Cockburn, Larman, Jacobson, OMG UML). Le détail de chaque cas est dans [fiches.md](fiches.md).
> Version de travail du 14/11/2026, à relire en groupe.

## 1. Acteurs

| Acteur | Type | Ce qu'il attend de StudyNova |
|---|---|---|
| **Étudiant** | principal (humain) | réviser efficacement ses cours et arriver prêt à l'examen |
| **Administrateur** | principal (humain) | garder la plateforme saine : contenus fiables, comptes en règle |
| **Temps** | principal (déclencheur) | déclenche la replanification quand un créneau de séance se termine sans que la séance ait été faite |
| **Service d'IA** | de support (système externe) | rend un service à StudyNova : proposer des notions, générer des questions |
| **Calendrier universitaire** | de support (système externe, V2) | fournit les créneaux de cours de l'étudiant |

## 2. Liste acteur → objectifs

| N° | Cas d'utilisation | Acteur principal | Support | Niveau | Fonctionnalité |
|---|---|---|---|---|---|
| UC00 | Préparer un examen | Étudiant | — | ☁ résumé | toutes |
| UC01 | Ajouter un cours à réviser | Étudiant | Service d'IA | 🌊 objectif | F02 |
| UC02 | Gérer ses matières et ses cours | Étudiant | — | 🌊 objectif (CRUD) | F02 |
| UC03 | S'entraîner sur une matière | Étudiant | Service d'IA | 🌊 objectif | F03 |
| UC04 | Passer un examen blanc | Étudiant | Service d'IA | 🌊 objectif | F07 |
| UC05 | Faire le point sur sa maîtrise | Étudiant | — | 🌊 objectif | F04, F05 |
| UC06 | Planifier ses révisions | Étudiant | Calendrier (V2) | 🌊 objectif | F06 |
| UC07 | Réaliser une séance de révision | Étudiant | — | 🌊 objectif | F06 |
| UC08 | Replanifier une séance manquée | Temps | — | 🌊 objectif | F06 (V1/V2 à confirmer) |
| UC09 | Traiter un signalement | Administrateur | — | 🌊 objectif | F08 (à confirmer) |
| UC10 | Gérer les comptes utilisateurs | Administrateur | — | 🌊 objectif (CRUD) | F08 (à confirmer) |

Chaque cas de niveau objectif passe trois tests : le test de la **pause café**, le **Boss Test** et le test de **taille**, avec un scénario de 5 à 7 étapes.

## 3. Ce qui n'est pas un cas d'utilisation

### Exigences transverses (spécification supplémentaire)

| Exigence | Traitement |
|---|---|
| **Authentification** : s'inscrire, se connecter (mot de passe ou passkey), se déconnecter, réinitialiser son mot de passe | précondition de chaque cas + exigence de sécurité : toute utilisation exige une authentification ; mots de passe hachés ; passkeys proposées |
| **Profil** : modifier ses informations | exigence d'ergonomie, hors modèle de cas |
| **Suppression du compte et des données** | exigence de confidentialité (RGPD) : l'étudiant peut obtenir l'effacement de toutes ses données |
| **Confidentialité** | un étudiant n'accède qu'à ses données ; l'administrateur n'a pas d'accès libre aux documents |
| **Disponibilité de l'IA** | toute fonction qui s'appuie sur le Service d'IA prévoit son indisponibilité (voir les extensions des fiches) |

### Anciens « cas » requalifiés

Le tableau suivant reprend les cas de la version précédente qui ne passaient pas les tests (voir [methode.md](methode.md) §2 et §7) et indique ce qu'ils sont devenus.

| Ancien cas | Test qui échoue | Devient |
|---|---|---|
| Se connecter, S'inscrire, Se déconnecter, Réinitialiser son mot de passe | Boss Test, pause café (mécanisme, pas objectif) | précondition + exigence de sécurité |
| Modifier son profil, Supprimer son compte | ne servent pas la mission de l'étudiant | exigences transverses |
| Créer une matière | taille (une étape) | extension 1a de UC01 ; UC02 |
| Importer un document, Valider les notions détectées | étapes d'un même objectif | UC01 |
| Consulter / supprimer un document, Modifier les notions | CRUD éclaté | UC02 |
| Générer un quiz, Passer un quiz, Consulter la correction, Enregistrer les réponses | décomposition fonctionnelle | UC03 |
| Signaler une question erronée | taille | extension 7a de UC03 |
| Consulter l'historique, Visualiser sa progression, Consulter ses lacunes, Consulter les recommandations | un seul objectif : savoir quoi retravailler | UC05 |
| Enregistrer un examen, Définir ses disponibilités, Générer un planning | étapes d'un même objectif | UC06 |
| Valider une séance | taille | étape 5 de UC07 |
| Signaler une séance manquée, Replanifier | — | extension 1a de UC07 + UC08 (acteur Temps) |
| Configurer, démarrer, soumettre un examen blanc, consulter le bilan | décomposition fonctionnelle | UC04 |
| Analyser le document, Calculer les priorités, Composer le sujet | traitement interne : aucun acteur n'a cet objectif | étapes de UC01, UC06, UC04 |

## 4. Diagramme

![Vue générale des cas d'utilisation](images/vue-generale.png)

Choix de représentation, justifiés dans [methode.md](methode.md) :
- un seul diagramme, qui sert de table des matières : le détail est dans les fiches ;
- seuls les cas de niveau objectif utilisateur y figurent ;
- **aucun `«include»` ni `«extend»`** : les variantes sont dans les extensions des fiches ;
- les acteurs principaux sont à gauche, les acteurs de support à droite ;
- l'authentification n'y apparaît pas, puisque c'est une précondition.

### Modifier le diagramme

```bash
make diagrammes
```

L'éditeur s'ouvre sur <http://127.0.0.1:5180>. Choisis `vue-generale`, modifie, puis enregistre avec **⌘S** : le `.excalidraw` et le `.png` sont réécrits ici. L'ancienne version PlantUML est archivée dans `archive-plantuml/` et n'est plus maintenue.

## 5. Points à trancher en groupe

1. **Périmètre de l'administration** (UC09, UC10) : à garder en V1 ou à reporter ?
2. **Replanification automatique** (UC08) : en V1 ou en V2 ? Le cahier des charges la présente comme une extension à confirmer.
3. **Cours supprimé** (UC02) : que deviennent les questions et l'historique qui en dépendent ?
4. **Quiz abandonné** (UC03, 4a) : faut-il l'ignorer dans le calcul de maîtrise, ou compter les réponses déjà données ?
5. **Cahier des charges** : remplacer les diagrammes TikZ du §3 par ce modèle, et reprendre F01 « Gestion du compte » en exigence transverse.
