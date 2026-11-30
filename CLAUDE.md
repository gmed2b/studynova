# StudyNova — consignes pour Claude

Projet de Master 1 Informatique (groupe de 6). Plateforme de révision : documents → quiz → résultats → lacunes → planning.

## Langue
Tout en français (docs, commentaires, messages de commit). Identifiants de code en anglais une fois le code commencé.

## Phase actuelle
Cadrage et conception. **Ne pas écrire de code applicatif** tant que l'équipe ne l'a pas demandé. Le travail en cours porte sur la reprise des cas d'utilisation.

## Sources de vérité
- Cahier des charges : `docs/cahier-des-charges/main.tex` (compiler avec `make pdf`).
- Fonctionnalités et méthodes (IA / data) : `docs/fonctionnalites.md`.
- Cas d'utilisation : le modèle est dans `docs/use-cases/README.md`, les fiches textuelles (source principale) dans `docs/use-cases/fiches.md`, et les règles avec leurs sources dans `docs/use-cases/methode.md`.
- Diagrammes : sources `docs/diagrammes/excalidraw/*.excalidraw` (cas d'utilisation, séquences, modèle du domaine, MCD), index et règles dans `docs/diagrammes/README.md`. Édités avec l'éditeur local (`make diagrammes`, code dans `tools/excalidraw/`). Les PNG de `docs/diagrammes/images/` sont exportés par l'éditeur à l'enregistrement, jamais modifiés à la main ; `make pdf` les recopie dans `docs/cahier-des-charges/figures/`. `docs/use-cases/archive-plantuml/` n'est plus maintenu.

## Conventions use cases (voir `docs/use-cases/methode.md`)
- Un cas = un **objectif utilisateur** (Cockburn, niveau « mer ») qui passe le Boss Test, le test de la pause café et le test de taille (Larman). Pas de mécanisme (« Se connecter »), pas d'écran, pas d'étape, pas de traitement interne.
- L'authentification est une **précondition** et une exigence de sécurité, jamais un cas.
- Opérations CRUD regroupées en « Gérer X ». Variantes et erreurs dans les **extensions** des fiches, pas en `«include»` / `«extend»` dans le diagramme.
- Acteurs principaux à gauche (`Étudiant`, `Administrateur`, `Temps`), acteur de support à droite (`Service d'IA`).
- Numérotation `UCNN` stable entre `README.md`, `fiches.md` et le diagramme.

## Conventions des autres schémas (voir `docs/diagrammes/README.md`)
- Séquence : un SSD par scénario de cas d'utilisation (StudyNova en boîte noire, messages nommés par intention) ; diagrammes de conception seulement pour un point d'architecture.
- Classes : modèle du domaine sans opérations, sans identifiants ni clés étrangères ; associations nommées par un verbe, avec multiplicités.
- MCD : identifiant souligné, associations verbales avec cardinalités, aucune clé étrangère ni donnée calculée ; aligné sur `database/init/001_schema.sql`.

## Règles métier clés (cf. cahier des charges §4.2)
- Un étudiant n'accède qu'à ses propres documents et résultats ; l'admin n'a pas d'accès libre aux documents privés.
- Une tentative n'écrase jamais la précédente.
- Les lacunes sont calculées à partir des réponses enregistrées, pas d'un avis de l'IA.
- Aucune séance hors disponibilités, aucun chevauchement.
