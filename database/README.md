# Base PostgreSQL StudyNova

## Démarrage local

```bash
cp .env.example .env
docker compose up -d
```

Les scripts de `database/init/` sont exécutés automatiquement uniquement lors de la création initiale du volume PostgreSQL.

## Relancer le schéma depuis zéro

Cette commande supprime uniquement le volume Docker local de ce projet et toutes ses données :

```bash
docker compose down --volumes
docker compose up -d
```

## Exécuter les tests du contrat SQL

```bash
docker compose exec -T postgres \
  psql -U "${POSTGRES_USER:-studynova}" -d "${POSTGRES_DB:-studynova}" \
  < database/tests/001_schema_contract.sql
```

## Fichiers

- `init/001_schema.sql` : 26 tables métier, 8 tables techniques Laravel, extensions, clés, checks et index.
- `init/002_business_constraints.sql` : triggers et cohérence inter-tables.
- `tests/001_schema_contract.sql` : création d'un parcours minimal et tests des contraintes critiques.

Ne jamais modifier un script déjà exécuté sur une base partagée. Lors de l'intégration Laravel, chaque évolution devra devenir une migration versionnée.
