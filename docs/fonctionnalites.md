# Fonctionnalités et cas d'utilisation — version de travail

> Brouillon à relire et valider en groupe. Pour chaque fonctionnalité : ce que c'est, le type de traitement, la méthode, son fonctionnement, un exemple simplifié et les cas d'utilisation proposés.
> Légende des types : 🟦 **Classique** (CRUD, règles) · 🟩 **Data** (pipeline, calculs, statistiques) · 🟪 **IA** (modèle de langage, embeddings, modèle d'apprentissage).

---

## 0. Le pivot de tout le projet : la notion

Une **notion** est une unité de savoir qu'on peut évaluer, par exemple « Jointures SQL », « GROUP BY » ou « Normalisation ». Tout le volet intelligent repose sur elle :

```
Document ─► chunks ─► NOTIONS ◄─ questions ◄─ réponses ─► maîtrise / oubli ─► planning
                         ▲                                     │
                         └────────── recommandations ◄─────────┘
```

- Une question est générée **à partir des passages d'une notion** et rattachée à cette notion.
- Chaque réponse alimente l'état de la notion : maîtrise et risque d'oubli.
- Le planning et les recommandations raisonnent **par notion**, pas par quiz ni par document.

Sans notions, on peut générer des quiz, mais on ne peut pas dire *quoi* réviser. Il faut donc bien **découper les cours en notions d'abord** (voir F02).

Granularité proposée : un seul niveau, **matière → notions**, avec 5 à 15 notions par document. Une notion peut regrouper des passages de plusieurs documents d'une même matière.

---

## F01 — Gestion du compte 🟦

**Ce que c'est.** L'inscription, la connexion et le profil. Il n'y a pas d'IA ici.

**Méthode.** Authentification dans l'API FastAPI (mots de passe hachés avec argon2 ou bcrypt, session en cookie `httpOnly`), passkeys (WebAuthn) en option.

**Cas d'utilisation.** Aucun : l'authentification n'est pas un objectif de l'étudiant (Boss Test de Larman, test de la pause café de Cockburn). C'est une **précondition** de tous les cas et une **exigence de sécurité**. La suppression du compte est une exigence de confidentialité (RGPD). Voir [use-cases/README.md](use-cases/README.md) §3.

---

## F02 — Matières, documents et analyse des cours 🟦 🟩 🟪

**Ce que c'est.** L'étudiant range ses cours par matière. À chaque import, StudyNova **analyse le document** : il extrait le texte, le découpe en passages, le vectorise et identifie les notions.

### Pipeline d'ingestion (🟩 Data)

| Étape | Méthode | Exemple |
|---|---|---|
| 1. Extraction du texte | PDF : `pymupdf` · Word : `python-docx` · photo : OCR (Tesseract) ou LLM vision (V2) | `Cours_SQL.pdf` (18 pages) donne du texte brut |
| 2. Nettoyage | suppression des en-têtes et pieds de page répétés, normalisation des espaces | « Université X — page 3 » est retiré |
| 3. Découpage (*chunking*) | blocs d'environ 500 tokens avec un chevauchement d'environ 50, en coupant de préférence aux titres | 42 chunks, chacun garde sa page d'origine |
| 4. Vectorisation | modèle d'embeddings multilingue → vecteur stocké dans pgvector | chunk 17 → `[0.12, -0.03, …]` (1536 valeurs) |

**Comment marche un embedding (exemple simplifié).** Imagine des vecteurs à 2 dimensions seulement :

```
"LEFT JOIN garde toutes les lignes de gauche"   → (0.9, 0.2)
"jointure externe gauche"                        → (0.85, 0.25)   ← très proche : même sens
"GROUP BY regroupe les lignes"                   → (0.1, 0.95)    ← loin
```

La similarité cosinus entre les deux premiers vaut environ 0,99, contre environ 0,3 avec le troisième. Les vrais modèles utilisent des centaines de dimensions, mais le principe est le même.

### Extraction des notions (🟪 IA)

**Méthode recommandée : un LLM propose, l'étudiant valide, les embeddings rattachent.**

1. **Proposer** : on envoie au LLM les titres et un résumé de chaque section, et il renvoie une liste JSON de notions `{libelle, description}`.
2. **Valider** : l'étudiant peut renommer, fusionner ou supprimer des notions. C'est un humain dans la boucle, ce qui corrige les erreurs de l'IA (règle du CDC).
3. **Rattacher** : chaque chunk est associé à la ou aux notions les plus proches. On compare l'embedding du chunk à celui de chaque notion (libellé + description) : c'est une **classification par plus proche voisin**, donc un vrai usage du KNN.
4. **Dédoublonner** : si une notion d'un nouveau document est très proche d'une notion existante de la matière (cosinus > environ 0,85), on propose de les fusionner.

**Exemple.** `Cours_SQL.pdf` donne les notions *Clés primaires et étrangères*, *Jointures*, *GROUP BY et agrégats*, *Sous-requêtes*. Le chunk 17 (« LEFT JOIN conserve toutes les lignes… ») est le plus proche de *Jointures* (cosinus 0,82), il y est donc rattaché.

> 🧪 **Expérience possible.** Découvrir les notions sans LLM : on regroupe les embeddings des chunks par **clustering** (k-means ou HDBSCAN), puis le LLM ne fait que nommer chaque groupe. On compare ensuite les deux approches.

**Cas d'utilisation.** UC01 Ajouter un cours à réviser · UC02 Gérer ses matières et ses cours (voir [use-cases/fiches.md](use-cases/fiches.md)).

---

## F03 — Génération et passage de quiz 🟪 🟦

**Ce que c'est.** StudyNova génère un QCM sur une ou plusieurs notions. L'étudiant y répond et obtient sa correction.

**Méthode : RAG (Retrieval-Augmented Generation).**

```
Notion "Jointures"
   │ 1. RETRIEVAL : KNN dans pgvector → 5 chunks les plus proches de la notion
   ▼
Prompt = consignes + 5 chunks + "génère 3 QCM, 4 choix, 1 seule bonne réponse, format JSON"
   │ 2. GENERATION : LLM
   ▼
[{enonce, choix[4], bonne_reponse, explication, notion_id, chunk_id}, …]
   │ 3. VALIDATION : schéma JSON vérifié, 4 choix distincts, chunk_id existant
   ▼
Questions enregistrées
```

- **Pourquoi le RAG** : le LLM ne voit que des extraits du cours. Il invente donc moins, et chaque question pointe vers sa source (« voir le cours, page 12 »).
- **La correction n'est pas de l'IA** : on compare la réponse choisie à `bonne_reponse`. Le résultat est donc déterministe et vérifiable.
- **Gestion d'erreurs** : si l'IA ne répond pas ou renvoie un JSON invalide, on réessaie une fois, puis on affiche un message à l'étudiant (CDC).

**Exemple.** Les chunks 17, 18 et 21 portent sur *Jointures*. Le LLM produit : « Quelle jointure conserve tous les étudiants, même sans inscription ? A. INNER JOIN · B. LEFT JOIN ✓ · C. CROSS JOIN · D. RIGHT JOIN », avec `chunk_id = 17`.

> 🧪 **Expérience possible.** Mesurer la qualité des questions : on fait vérifier par un second appel LLM (*LLM-as-judge*) que la bonne réponse est bien justifiée par le chunk. On compte le taux de questions rejetées.

**Cas d'utilisation.** UC03 S'entraîner sur une matière (voir [use-cases/fiches.md](use-cases/fiches.md)).

---

## F04 — Historique et progression 🟩

**Ce que c'est.** L'historique des tentatives et l'évolution des scores. Il n'y a pas d'IA, ce sont des **agrégations SQL** sur le journal des réponses.

**Méthode.** Une table `reponse` immuable (une ligne par réponse), sur laquelle on calcule les scores par tentative, par matière, par notion et par semaine.

**Exemple.** `SELECT date_trunc('week', repondu_le), avg(correcte::int) FROM reponse WHERE notion_id = :jointures GROUP BY 1` donne la courbe 40 % → 60 % → 70 % de l'écran Résultats.

**Cas d'utilisation.** UC07 Faire le point sur sa maîtrise, commun à F04 et F05 (voir [use-cases/fiches.md](use-cases/fiches.md)).

---

## F05 — Lacunes et recommandations 🟩 🟪

**Ce que c'est.** On estime **à quel point l'étudiant maîtrise chaque notion**, puis on recommande quoi retravailler, avec une explication.

### Trois méthodes, de la plus simple à la plus riche

**1. Taux de réussite pondéré** (V1, c'est la règle prévue par le CDC)
`maîtrise = moyenne des réponses correctes`, en donnant plus de poids aux réponses récentes. En dessous de 5 réponses, on affiche « pas assez de données ».
*Exemple :* sur *Jointures*, ✓✗✗ donne 33 %, la notion est donc à revoir.

**2. BKT — Bayesian Knowledge Tracing** (méthode classique pour estimer la maîtrise à partir de QCM)
On suppose que l'étudiant *sait* ou *ne sait pas* la notion, et on met à jour la probabilité qu'il la sache après chaque réponse. Le modèle a quatre paramètres :

| Paramètre | Sens | Exemple |
|---|---|---|
| P(L₀) | probabilité de connaître la notion au départ | 0,30 |
| P(G) *guess* | probabilité de répondre juste au hasard (QCM à 4 choix) | 0,25 |
| P(S) *slip* | probabilité de se tromper alors qu'on sait | 0,10 |
| P(T) | probabilité d'apprendre à chaque exercice | 0,10 |

Exemple de calcul pour ✓ ✗ ✗ sur *Jointures* :

| Réponse | P(sait) après la réponse | après l'apprentissage |
|---|---|---|
| départ | — | 0,30 |
| ✓ | 0,61 | 0,65 |
| ✗ | 0,20 | 0,28 |
| ✗ | 0,05 | **0,14** → lacune nette |

L'avantage de BKT est qu'il tient compte du **hasard propre au QCM** : une seule bonne réponse ne prouve pas grand-chose.

**3. FSRS par notion** (voir F06) : il estime la probabilité de **se souvenir maintenant**. Cette probabilité baisse avec le temps, ce que BKT ne fait pas.

### Recommandations
On applique une règle explicable : les notions de plus faible maîtrise passent en premier. Pour chacune, StudyNova propose :
- les passages à relire (les chunks de la notion, retrouvés par KNN) ;
- un quiz ciblé sur cette notion.

**Exemple d'affichage.** « *Jointures* : 14 % de maîtrise (3 réponses), prioritaire. Relire les pages 11-13, puis faire un quiz ciblé. »

**Cas d'utilisation.** UC07 Faire le point sur sa maîtrise, commun à F04 et F05 (voir [use-cases/fiches.md](use-cases/fiches.md)).

---

## F06 — Planning de révision 🟩 🟪

**Ce que c'est.** Des séances placées dans les créneaux libres de l'étudiant avant ses examens. Les notions faibles ou en train d'être oubliées passent en priorité.

Deux problèmes distincts, à ne pas confondre :

| Question | Méthode |
|---|---|
| **Quand** faut-il revoir une notion ? | **FSRS par notion** : prédiction de l'oubli |
| **Où** placer les séances dans l'agenda ? | **Algorithme de planification** sous contraintes (pas d'IA) |

### FSRS appliqué aux notions
FSRS suit pour chaque notion une **stabilité S** (le nombre de jours avant de tomber à 90 % de chances de se souvenir) et une **difficulté D**. Après chaque quiz, on convertit les réponses sur la notion en une note FSRS. Par exemple, avec une règle à définir et tester :

| Résultat sur la notion dans le quiz | Note FSRS |
|---|---|
| < 50 % | 1 — Again |
| 50–79 % | 2 — Hard |
| 80–99 % | 3 — Good |
| 100 % et rapide | 4 — Easy |

FSRS met alors à jour S et D, et en déduit la date à laquelle il faut revoir la notion. *Exemple :* *Jointures* en Again donne une stabilité très courte, à revoir dès demain. *GROUP BY* en Good donne une stabilité qui augmente, à revoir dans quelques jours.

### Placement dans l'agenda (algorithme glouton)
1. On calcule pour chaque notion une **priorité** = (1 − probabilité de rappel) × urgence de l'examen.
2. On parcourt les créneaux libres dans l'ordre chronologique et on y place la notion la plus prioritaire.
3. On respecte les contraintes : rien hors des disponibilités, pas de chevauchement, durée maximale par jour.

*Exemple :* l'examen de BD a lieu le 15 décembre, l'étudiant est disponible lundi et mercredi de 18 h à 20 h. Lundi 18 h, *Jointures* (priorité 0,86) ; lundi 19 h, *Sous-requêtes* (0,60) ; mercredi 18 h, *Jointures* à nouveau si le quiz de lundi est faible.

**Séance manquée** : on remet la notion dans la file des priorités et on relance le placement sur les créneaux suivants.

**Cas d'utilisation.** UC08 Planifier ses révisions · UC09 Réaliser une séance de révision · UC10 Replanifier une séance manquée, déclenché par le Temps (voir [use-cases/fiches.md](use-cases/fiches.md)).

---

## F07 — Examens blancs 🟪 🟦

**Ce que c'est.** Une épreuve chronométrée qui couvre toutes les notions d'une matière.

**Méthode.** On sélectionne des questions **pondérées par notion** : toutes les notions sont couvertes, et les plus faibles sont surreprésentées. Les questions viennent de la banque existante ou sont générées par RAG si elle ne suffit pas. Le minuteur est contrôlé côté serveur, et la clôture est automatique quand le temps est écoulé.

**Exemple.** 20 questions, 40 minutes : *Jointures* (faible) 6 questions, *GROUP BY* 5, *Clés* 4, *Sous-requêtes* 5. Le bilan est donné par notion.

**Cas d'utilisation.** UC04 Passer un examen blanc (voir [use-cases/fiches.md](use-cases/fiches.md)).

---

## F08 — Administration 🟦 🟩 *(à confirmer dans le périmètre V1)*

**Cas d'utilisation.** UC11 Traiter un signalement · UC12 Gérer les comptes utilisateurs · UC13 Suivre l'activité de la plateforme (voir [use-cases/fiches.md](use-cases/fiches.md)).

---

## Récapitulatif IA / Data

| Fonctionnalité | Ce qui est intelligent | Méthode | Version |
|---|---|---|---|
| F02 | Comprendre le cours | extraction → chunking → embeddings (pgvector) | V1 |
| F02 | Découper en notions | LLM + validation humaine + KNN | V1 |
| F03 | Générer des questions sourcées | RAG + sortie JSON | V1 |
| F05 | Mesurer la maîtrise | taux pondéré (V1) → BKT (expérience) | V1 / V2 |
| F06 | Savoir quand réviser | FSRS-7 par notion | V2 |
| F06 | Placer les séances | algorithme glouton sous contraintes | V1 |
| F07 | Composer un examen | échantillonnage pondéré par notion | V1 |

## Questions à trancher en groupe

1. Les notions sont-elles validées par l'étudiant (recommandé) ou acceptées automatiquement ?
2. Le périmètre V1 inclut-il l'administration (F08) ?
3. Le taux pondéré suffit-il en V1, avec FSRS et BKT en V2 / expérience ?
4. Quel fournisseur pour les embeddings et le LLM (Azure OpenAI, GitHub Models, modèle local) ?
