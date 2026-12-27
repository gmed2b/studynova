# Volet Data & IA — guide de travail

> Document d'apprentissage et de pistes pour le volet data du projet. Il ne fixe pas de décision. Les choix se font en groupe.

## 1. Le rôle du data engineer dans StudyNova

L'application produit et consomme deux familles de données très différentes :

| Famille | Exemple | Question qu'on lui pose |
|---|---|---|
| **Contenu non structuré** | PDF, Word, photos de cours | « Quels passages du cours parlent des jointures ? » |
| **Événements** | chaque réponse à une question, chaque séance faite ou manquée | « Où en est la mémoire de l'étudiant sur cette notion ? Quand la revoir ? » |

Le travail du data engineer consiste à faire circuler ces données **de la source jusqu'à la décision** de façon fiable, traçable et rejouable :

```
            INGESTION               STOCKAGE                 MODÈLES                   USAGE
Documents ─► extraction texte ─► chunks + embeddings ─► recherche (KNN) ─► RAG ─► quiz sourcés
                                     (pgvector)
Réponses  ─► journal d'événements ─► tables brutes ─► FSRS / maîtrise ─► priorités ─► planning
              (immuable)                              par notion                    + lacunes
```

Trois principes à retenir, qui valent pour tout projet data :

1. **Brut immuable, dérivé recalculable.** Une réponse enregistrée n'est jamais modifiée. Tout ce qui en découle (score, maîtrise, prochaine révision) peut être recalculé en rejouant le journal. Si l'algorithme change (par exemple de FSRS-6 à FSRS-7), il suffit de tout recalculer.
2. **Traçabilité.** Chaque question générée garde un lien vers le passage du cours d'où elle vient. C'est une exigence du cahier des charges : « les questions doivent pouvoir être vérifiées à partir du cours ».
3. **Mesurer avant d'affirmer.** On ne dit pas qu'un modèle « marche » sans une métrique sur des données réelles ou publiques.

## 2. Les notions qu'on t'a citées, expliquées simplement

### Vectorisation (embeddings)
Un modèle transforme un texte en une liste de nombres, par exemple 768 ou 1536 valeurs. Deux textes de sens proche donnent des vecteurs proches. On mesure cette proximité avec la **similarité cosinus**. C'est ce qui permet de chercher « par le sens » et non par mots-clés : « LEFT JOIN » et « jointure externe gauche » finissent voisins.

### KNN (k plus proches voisins)
Étant donné un vecteur requête, KNN renvoie les *k* vecteurs les plus proches. Dans notre cas, **ce n'est pas un modèle à entraîner** : c'est la requête de base d'une base vectorielle. Avec pgvector :

```sql
SELECT id, contenu
FROM chunk
ORDER BY embedding <=> :vecteur_question   -- distance cosinus
LIMIT 5;                                    -- k = 5
```

Au-delà de quelques milliers de lignes, on ajoute un index **HNSW**. Il fait du KNN *approximatif* : il est beaucoup plus rapide, au prix d'une précision un peu moindre. C'est un bon sujet d'expérimentation : mesurer le *recall* et la latence avec et sans index.

### Transformers
C'est l'architecture de réseau de neurones derrière les LLM (GPT, etc.) et derrière les modèles d'embeddings. **On ne les entraîne pas** dans ce projet, on les utilise de deux façons :
- un **modèle d'embeddings** pour vectoriser le cours ;
- un **LLM** pour générer les questions.

Point d'attention : les cours sont en français, il faut donc choisir un modèle d'embeddings multilingue.

### RAG (Retrieval-Augmented Generation)
On ne donne pas tout le PDF au LLM. On **récupère** les passages pertinents (KNN), puis on **génère** à partir d'eux seulement. Pour StudyNova :

1. Le PDF est découpé en *chunks* (environ 500 à 1000 tokens, avec un chevauchement).
2. Chaque chunk est vectorisé et stocké dans pgvector.
3. Pour un quiz sur la notion « jointures », on fait un KNN sur cette notion, puis on donne les 5 meilleurs chunks au LLM.
4. Le LLM renvoie du **JSON structuré** : `{enonce, choix[], bonne_reponse, explication, notion, chunk_id}`.
5. On garde `chunk_id`, ce qui permet d'afficher « voir dans le cours, page 12 ».

Le RAG répond directement à deux exigences du cahier des charges : la traçabilité vers les sources et la limitation des erreurs de l'IA.

### FSRS (Free Spaced Repetition Scheduler)
C'est l'algorithme de répétition espacée d'Anki. Il modélise la mémoire de chaque élément avec trois variables (modèle **DSR**) :

| Variable | Sens |
|---|---|
| **D**ifficulté ∈ [1, 10] | difficulté intrinsèque de l'élément pour cet étudiant |
| **S**tabilité | nombre de jours au bout desquels la probabilité de rappel tombe à 90 % |
| **R**etrievability | probabilité de se souvenir *maintenant* |

Courbe d'oubli (FSRS-6) : `R(t, S) = (1 + f · t/S)^(−w20)` avec `f = 0.9^(−1/w20) − 1`. On a donc bien R = 90 % quand t = S.

À chaque révision, l'étudiant donne (ou on déduit) une note : 1 = Again, 2 = Hard, 3 = Good, 4 = Easy. D et S sont alors mis à jour avec des formules qui dépendent de paramètres `w0…w20`. Ces paramètres peuvent être **optimisés** sur l'historique d'un utilisateur, c'est la partie apprentissage automatique.

**FSRS-7** est la dernière version :
- elle utilise des intervalles **fractionnaires** au lieu de jours entiers ;
- c'est la seule version qui prédit correctement les révisions **du même jour**, un cas très fréquent chez un étudiant qui refait un quiz le soir même ;
- elle a 34 paramètres entraînables.

Ses formules détaillées ne sont pas encore dans le wiki : il faudra lire le code de `ts-fsrs` ou `fsrs-rs`.

Résultats du benchmark officiel (≈ 10 000 collections Anki, log loss ↓, AUC ↑) :

| Modèle | Paramètres | Log loss | AUC |
|---|---|---|---|
| GRU (réseau récurrent) | 503 | 0,3328 | 0,732 |
| FSRS-7 | 34 | 0,3401 | 0,717 |
| FSRS-6 | 21 | 0,3460 | 0,703 |
| FSRS-5 | 19 | 0,3561 | 0,701 |
| HLR (Duolingo) | 3 | 0,4694 | 0,637 |

*Source : [srs-benchmark](https://github.com/open-spaced-repetition/srs-benchmark), tableau « without same-day reviews ».*

## 3. FSRS est-il adapté à StudyNova ? Oui, avec une adaptation à concevoir

> Le détail par fonctionnalité est dans [../fonctionnalites.md](../fonctionnalites.md). On y trouve le découpage en notions (F02), le BKT comme alternative pour mesurer la maîtrise (F05) et FSRS pour décider quand réviser (F06).

FSRS est pensé pour des **flashcards**, où l'on revoit le même élément. Or chez nous, l'IA génère des questions différentes à chaque quiz. Le cœur de ton travail de conception est donc de répondre à : **qu'est-ce qu'une « carte » dans StudyNova ?**

| Option | Carte = | Avantage | Limite |
|---|---|---|---|
| A | une question | colle exactement à FSRS | les questions changent, donc peu d'historique par carte |
| **B** | **une notion** (étudiant × notion) | historique riche, directement utile au planning et aux lacunes | plusieurs questions par notion dans un même quiz, à agréger |
| C | une question d'une banque réutilisée | compromis entre A et B | il faut construire et maintenir la banque |

Piste recommandée : **l'option B**. Quand un quiz contient 3 questions sur les jointures, on en déduit *une* révision avec une note : par exemple 3/3 donne Good et 0/3 donne Again. La règle exacte est **ton expérience** : seuils sur le taux de réussite, prise en compte du temps de réponse pour distinguer Hard et Easy, etc.

Ce que FSRS apporte ensuite à l'application, et que la maquette prévoit déjà :
- **Lacunes** (écran Résultats, « Notions à renforcer ») : R faible signifie une notion à revoir, avec une justification chiffrée (« 40 % de chances de s'en souvenir aujourd'hui »).
- **Planning** : la prochaine révision d'une notion tombe quand R passe sous la rétention cible (par exemple 90 %). Le planificateur place ces révisions dans les créneaux libres.
- **Replanification** (« Séance manquée ? Votre planning s'ajuste ») : R continue de baisser, et on recalcule les priorités.

## 4. Est-ce faisable avec notre stack ?

Oui. Le backend est en **Python (FastAPI + SQLAlchemy + Alembic)**, donc tout le volet data et IA vit dans le même langage que l'API. Il n'y a pas de service séparé à déployer.

| Brique | Stack actuelle (FastAPI + PostgreSQL + pgvector) | Commentaire |
|---|---|---|
| Stockage des vecteurs et KNN | ✅ pgvector | type `Vector` avec le paquet `pgvector` pour SQLAlchemy ; nouvelle migration Alembic pour l'extension |
| Embeddings et LLM | ✅ appels HTTP depuis l'API | SDK Python du fournisseur choisi |
| Extraction PDF / Word | ✅ `pymupdf`, `python-docx` | le CDC limite la V1 aux PDF texte de 15 Mo |
| OCR des photos | ⚠️ Tesseract ou LLM « vision » | hors V1 (CDC) |
| FSRS (scheduler et optimiseur) | ✅ `py-fsrs`, `fsrs-rs-python` | même code pour l'API et les notebooks |
| Analyses, notebooks | ✅ pandas, Jupyter | branchés sur la même base |

Organisation proposée : un module par brique **dans l'API**, appelé par les routes concernées.

```
React ──► API FastAPI (auth, droits, routes métier)
             ├─ ingestion : extraction → passages → embeddings
             ├─ génération de quiz et d'examens blancs (RAG)
             └─ maîtrise : taux pondéré (V1), puis FSRS par notion → priorités du planning
             │
             ▼
          PostgreSQL + pgvector (une seule base)
```

Point d'attention : la génération par IA prend plusieurs secondes. Elle doit tourner en tâche de fond (`BackgroundTasks` de FastAPI au départ, une vraie file de tâches si besoin), avec un statut que le frontend interroge, pour ne pas bloquer la requête.

## 5. Données à concevoir (ta contribution au modèle de données)

Le diagramme de classes du CDC n'a ni table des réponses, ni notion, ni chunk. Voici une proposition à retravailler :

```
notion        (id, matiere_id, libelle)
chunk         (id, document_id, page, ordre, contenu, embedding vector(N))
question      (+ notion_id, + chunk_id)                         -- traçabilité
reponse       (id, tentative_id, question_id, notion_id, utilisateur_id,
               choix, correcte, duree_ms, repondu_le timestamptz) -- journal IMMUABLE
etat_memoire  (utilisateur_id, notion_id, difficulte, stabilite,
               derniere_revision, prochaine_revision, version_algo) -- DÉRIVÉ, recalculable
```

La table `reponse` joue le même rôle que le **revlog** d'Anki : c'est le jeu de données sur lequel tout le reste repose. Il est très difficile de la changer une fois que l'application tourne, donc c'est la plus importante à bien concevoir dès le départ.

## 6. Feuille de route proposée (tu fais, on ajuste ensemble)

| Étape | Objectif | Livrable | Ce que tu apprends |
|---|---|---|---|
| 0 | Prendre en main les embeddings | notebook : vectoriser 2 de tes cours, faire une recherche par similarité | embeddings, cosinus, KNN |
| 1 | Pipeline d'ingestion | PDF → texte → chunks → pgvector, avec une requête KNN | ETL, chunking, index HNSW |
| 2 | Quiz par RAG | prompt + sortie JSON validée + `chunk_id` | RAG, sorties structurées, gestion d'erreurs |
| 3 | Journal des réponses | schéma `reponse` + taux de réussite par notion (règle F05 du CDC) | modélisation événementielle |
| 4 | Étudier FSRS | notebook sur un échantillon du dataset Anki : implémenter FSRS-6 à la main, comparer à `py-fsrs` (log loss, AUC) | modèles de mémoire, évaluation |
| 5 | FSRS-7 + mapping quiz → note | lire `ts-fsrs` / `fsrs-rs`, tester l'option B sur des données simulées | lecture de code de recherche, conception d'expérience |
| 6 | Brancher le planning | R par notion → priorités → créneaux | passage du modèle à la décision |

Les étapes 0, 1 et 4 ne dépendent pas du reste de l'équipe : tu peux les commencer tout de suite. Le **mémoire / rapport** peut s'appuyer sur l'étape 4–5 : « adapter FSRS à un contexte de quiz générés, évaluation et limites ».

## 7. Ressources

- Benchmark et classement des algorithmes : <https://github.com/open-spaced-repetition/srs-benchmark>
- Formules FSRS (jusqu'à FSRS-6) : <https://github.com/open-spaced-repetition/awesome-fsrs/wiki/The-Algorithm>
- Implémentations : [`py-fsrs`](https://github.com/open-spaced-repetition/py-fsrs) (Python, avec optimiseur) · [`ts-fsrs`](https://github.com/open-spaced-repetition/ts-fsrs) (TypeScript, FSRS-7 par défaut) · [`fsrs-rs`](https://github.com/open-spaced-repetition/fsrs-rs) (Rust, référence pour FSRS-7)
- Dataset : <https://huggingface.co/datasets/open-spaced-repetition/anki-revlogs-10k> (15,7 Go en parquet, accès soumis à l'acceptation de conditions ; un échantillon suffit)
- pgvector : <https://github.com/pgvector/pgvector>
