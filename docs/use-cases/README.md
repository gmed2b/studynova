# Modèle des cas d'utilisation — StudyNova

> Construit selon les règles de [methode.md](methode.md) (Cockburn, Larman, Jacobson, OMG UML) et aligné sur le cahier des charges v3 (dix domaines, MoSCoW). Le détail de chaque cas est dans [fiches.md](fiches.md).
> Version de travail du 30/11/2026, à relire en groupe.

## 1. Acteurs

| Acteur | Type | Ce qu'il attend de StudyNova |
|---|---|---|
| **Étudiant** | principal (humain) | réviser efficacement ses cours et arriver prêt à l'examen |
| **Administrateur** | principal (humain) | garder la plateforme saine : contenus fiables, comptes en règle |
| **Temps** | principal (déclencheur) | déclenche la replanification quand le créneau d'une séance se termine sans qu'elle ait été faite |
| **Service d'IA** | de support (système externe) | rend un service à StudyNova : proposer des notions, générer des questions, des réponses et des fiches |

## 2. Liste acteur → objectifs

| N° | Cas d'utilisation | Acteur principal | Support | MoSCoW | Domaine du CDC |
|---|---|---|---|---|---|
| UC00 | Préparer un examen *(résumé)* | Étudiant | — | — | tous |
| UC01 | Ajouter un cours à réviser | Étudiant | Service d'IA | Must | 02 |
| UC02 | Gérer ses matières et ses cours | Étudiant | — | Must | 02 |
| UC03 | S'entraîner sur une matière | Étudiant | Service d'IA | Must | 03 |
| UC04 | Passer un examen blanc | Étudiant | Service d'IA | Should | 07 |
| UC05 | Interroger ses cours | Étudiant | Service d'IA | Should | 09 |
| UC06 | Préparer une fiche de révision | Étudiant | Service d'IA | Should | 10 |
| UC07 | Faire le point sur sa maîtrise | Étudiant | — | Must / Should | 04, 05 |
| UC08 | Planifier ses révisions | Étudiant | — | Must | 06 |
| UC09 | Réaliser une séance de révision | Étudiant | — | Must | 06 |
| UC10 | Replanifier une séance manquée | Temps | — | Should | 06 |
| UC11 | Traiter un signalement | Administrateur | — | Should | 08 |
| UC12 | Gérer les comptes utilisateurs | Administrateur | — | Should | 08 |
| UC13 | Suivre l'activité de la plateforme | Administrateur | — | Should | 08 |

Chaque cas de niveau objectif utilisateur passe trois tests : le test de la **pause café**, le **Boss Test** et le test de **taille**, avec un scénario nominal de 5 à 7 étapes.

## 3. Ce qui n'est pas un cas d'utilisation

### Exigences transverses (domaine 01 « Gestion du compte »)

| Exigence | Traitement |
|---|---|
| **Authentification** : s'inscrire, se connecter par e-mail et mot de passe, se déconnecter, réinitialiser son mot de passe | précondition de chaque cas, et exigence de sécurité : e-mail vérifié, mots de passe hachés, nombre de tentatives de connexion limité |
| **Profil** : modifier ses informations | exigence d'ergonomie, hors modèle de cas |
| **Suppression du compte et des données** | exigence de confidentialité (RGPD) |
| **Confidentialité** | un étudiant n'accède qu'à ses données ; l'administrateur n'a pas d'accès libre aux documents |
| **Journalisation** | toute action administrative est enregistrée (garantie des cas UC11 et UC12) |
| **Disponibilité de l'IA** | toute fonction qui s'appuie sur le Service d'IA prévoit son indisponibilité (voir les extensions des fiches) |

### Ce que deviennent les éléments des figures du cahier des charges v3

| Élément des anciennes figures | Problème (voir [methode.md](methode.md)) | Devient |
|---|---|---|
| Gérer son compte | mécanisme, échoue au Boss Test | exigence transverse + précondition |
| Générer une évaluation / Passer une évaluation, avec leurs spécialisations quiz et examen blanc | décomposition fonctionnelle ; la généralisation ne sert qu'à classer | UC03 (extension 1a : reprendre un quiz existant) et UC04 (extension 1a) |
| Finaliser la tentative (`«include»`) | traitement interne : aucun acteur n'a cet objectif | étape 6 de UC03 et UC04 |
| Consulter la correction / Consulter le bilan détaillé | étape d'un même objectif | étape 7 de UC03 et UC04 |
| Consulter sa progression et ses lacunes | correct | UC07 |
| Renseigner ses dates d'examen, Définir ses disponibilités, Générer un planning | étapes d'un même objectif | UC08 |
| Consulter son calendrier, Marquer une séance comme terminée | étapes | UC09 |
| Signaler une séance manquée + Replanifier la séance (`«extend»`) | la replanification est un traitement déclenché par le temps | extension 1a de UC09 + UC10 (acteur Temps) |
| Interroger l'assistant IA | nom centré sur l'outil, pas sur l'objectif | UC05 Interroger ses cours |
| Générer une fiche + Consulter et sauvegarder ses fiches | un seul objectif | UC06 (extension 1a : rouvrir une fiche) |
| Signaler une question erronée | taille (une étape) | extension 7a de UC03 |
| Rechercher un compte, Désactiver ou réactiver un compte | CRUD éclaté | UC12 |
| Journaliser l'action (`«include»`) | traitement interne | garantie de UC11 et UC12 |
| Consulter les statistiques générales | correct | UC13 |

## 4. Diagramme

![Vue générale des cas d'utilisation](../diagrammes/images/vue-generale.png)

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

L'éditeur s'ouvre sur <http://127.0.0.1:5180>. Choisis `vue-generale`, modifie, puis enregistre avec **⌘S** : le `.excalidraw` et le `.png` sont réécrits dans `docs/diagrammes/`, puis `make pdf` les recopie dans le cahier des charges. L'ancienne version PlantUML est archivée dans `archive-plantuml/` et n'est plus maintenue.

## 5. Points à trancher en groupe

1. **Quiz abandonné** (UC03, 4a) : faut-il l'ignorer dans le calcul de maîtrise, ou compter les réponses déjà données ?
2. **Suppression d'un cours** (UC02) : la base efface aujourd'hui les évaluations et tentatives qui en dépendent. Faut-il plutôt conserver l'historique ?
3. **Signalement accepté** (UC11) : la question est-elle corrigée ou seulement retirée des prochains quiz ?
