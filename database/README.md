# Base PostgreSQL StudyNova

## Démarrage local

```bash
cp .env.example .env
docker compose up -d
```

Le conteneur API exécute automatiquement `alembic upgrade head`. Alembic est l'unique
point d'entrée pour créer ou faire évoluer le schéma, localement comme sur une base hébergée.

## Relancer le schéma depuis zéro

Cette commande supprime uniquement le volume Docker local de ce projet et toutes ses données :

```bash
docker compose down --volumes
docker compose up -d --build
```

## Exécuter les tests du contrat SQL

```bash
sh scripts/validate-database.sh
```

## Fichiers

- `init/001_schema.sql` : 26 tables métier, extensions, clés, checks et index.
- `init/002_business_constraints.sql` : triggers et cohérence inter-tables.
- `tests/001_schema_contract.sql` : création d'un parcours minimal et tests des contraintes critiques.

Chaque évolution du schéma doit devenir une migration Alembic versionnée.
