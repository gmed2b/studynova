# StudyNova

**Plateforme intelligente de révision et de suivi des apprentissages**
Projet universitaire — Master 1 Informatique · échéance : décembre 2026

StudyNova relie **documents, évaluations, résultats, recommandations et calendrier** : l'étudiant importe ses cours, génère des quiz, suit sa progression par notion et obtient un planning de révision qui s'ajuste à ses résultats.

## Équipe

- Mohammed BELRHALI
- Thomas FURFARO
- Aya MOUGHIT
- Maha SABBAR
- Mehdi GHOULAM
- Zakaria BOUNOU

## État du projet

La **base PostgreSQL** et les **classes SQLAlchemy** sont implémentées. L'API propose la **connexion**, le **profil** et les CRUD des **matières, examens, disponibilités et notions** ; le reste de la logique métier n'est pas encore développé.

L'étudiant se connecte par e-mail et mot de passe ; sa session est un cookie que le navigateur renvoie tout seul. Depuis React, ajouter `credentials: "include"` à chaque appel `fetch`.

```bash
docker compose up -d --build
```

Pour tester sur la page ci-dessous, créer d'abord un compte avec `POST /auth/register` : la connexion est automatique. En ligne, définir `SECRET_KEY`, garder `COOKIE_SECURE=true` et servir l'interface et l'API sous le même domaine.

Les routes se testent sur <http://localhost:8000/docs>. Les tests automatiques des routes ont besoin d'une base PostgreSQL vide, indiquée par `TEST_DATABASE_URL` ; sans elle, ils sont ignorés.

## Arborescence

```
studynova/
├── api/                       # Classes SQLAlchemy, configuration et migrations Alembic
├── database/                  # Schéma PostgreSQL, contraintes, triggers et tests SQL
├── docs/
│   ├── cahier-des-charges/
│   │   ├── main.tex            # Cahier des charges (source LaTeX, version Overleaf)
│   │   └── figures/            # Cas d'utilisation, UML, séquences, MCD
│   ├── fonctionnalites.md      # Fonctionnalités F01–F08 expliquées + cas d'utilisation
│   ├── data-ia/README.md       # Volet data & IA : notions, pistes, feuille de route
│   ├── maquette/               # Maquette Figma du groupe : écrans PDF, aperçu, ancienne version
│   └── use-cases/
│       ├── README.md           # Modèle : acteurs, liste des cas, exigences transverses, diagramme
│       ├── fiches.md           # Fiches textuelles des cas (gabarit Cockburn)
│       ├── methode.md          # Règles et état de l'art, avec sources
│       ├── excalidraw/         # Source du diagramme (.excalidraw)
│       ├── images/             # Exports PNG (écrits par l'éditeur local)
│       └── archive-plantuml/   # Ancienne version PlantUML (non maintenue)
├── tools/excalidraw/           # Éditeur Excalidraw local (Vite + React)
├── Makefile                    # make pdf / make diagrammes / make clean
└── README.md
```

## Documentation

```bash
make pdf
```

Compile le cahier des charges dans `docs/cahier-des-charges/build/main.pdf` (nécessite une distribution TeX avec `latexmk`).

```bash
make diagrammes
```

Ouvre l'éditeur Excalidraw local sur <http://127.0.0.1:5180> (installe ses dépendances la première fois). Chaque enregistrement (⌘S) réécrit le `.excalidraw` et son export PNG dans `docs/use-cases/`.

## Stack envisagée (non arrêtée)

| Couche | Choix proposé |
|---|---|
| Frontend | React + TypeScript |
| Backend | FastAPI + SQLAlchemy |
| Base de données | PostgreSQL + pgvector |
| IA | Azure OpenAI / GitHub Models / API directe |
| Déploiement | Azure Student (alternative : Render + Neon) |
| Gestion de projet | GitHub Projects |

Dépôt : <https://github.com/gmed2b/studynova>
