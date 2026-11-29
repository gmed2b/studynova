# StudyNova — consignes pour Claude

Projet de Master 1 Informatique (groupe de 5). Plateforme de révision : documents → quiz → résultats → lacunes → planning.

## Langue
Tout en français (docs, commentaires, messages de commit). Identifiants de code en anglais une fois le code commencé.

## Phase actuelle
Cadrage et conception. **Ne pas écrire de code applicatif** tant que l'équipe ne l'a pas demandé. Le travail en cours porte sur la reprise des cas d'utilisation.

## Sources de vérité
- Cahier des charges : `docs/cahier-des-charges/main.tex` (compiler avec `make pdf`).
- Fonctionnalités et méthodes (IA / data) : `docs/fonctionnalites.md`.
- Cas d'utilisation : le modèle est dans `docs/use-cases/README.md`, les fiches textuelles (source principale) dans `docs/use-cases/fiches.md`, et les règles avec leurs sources dans `docs/use-cases/methode.md`.
- Diagramme : `docs/use-cases/excalidraw/vue-generale.excalidraw`, édité avec l'éditeur local (`make diagrammes`, code dans `tools/excalidraw/`). Le PNG de `docs/use-cases/images/` est exporté par cet éditeur à l'enregistrement : ne jamais le modifier à la main. `docs/use-cases/archive-plantuml/` n'est plus maintenu.

## Conventions use cases (voir `docs/use-cases/methode.md`)
- Un cas = un **objectif utilisateur** (Cockburn, niveau « mer ») qui passe le Boss Test, le test de la pause café et le test de taille (Larman). Pas de mécanisme (« Se connecter »), pas d'écran, pas d'étape, pas de traitement interne.
- L'authentification est une **précondition** et une exigence de sécurité, jamais un cas.
- Opérations CRUD regroupées en « Gérer X ». Variantes et erreurs dans les **extensions** des fiches, pas en `«include»` / `«extend»` dans le diagramme.
- Acteurs principaux à gauche (`Étudiant`, `Administrateur`, `Temps`), acteurs de support à droite (`Service d'IA`, `Calendrier universitaire`).
- Numérotation `UCNN` stable entre `README.md`, `fiches.md` et le diagramme.

## Règles métier clés (cf. cahier des charges §4.2)
- Un étudiant n'accède qu'à ses propres documents et résultats ; l'admin n'a pas d'accès libre aux documents privés.
- Une tentative n'écrase jamais la précédente.
- Les lacunes sont calculées à partir des réponses enregistrées, pas d'un avis de l'IA.
- Aucune séance hors disponibilités, aucun chevauchement.
