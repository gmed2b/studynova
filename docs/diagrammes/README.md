# Schémas de StudyNova

Tous les schémas du cahier des charges sont réalisés avec **Excalidraw** :
- `excalidraw/*.excalidraw` contient les sources ;
- `images/*.png` contient les exports, écrits par l'éditeur local à chaque enregistrement.

```bash
make diagrammes
```

Cette commande ouvre l'éditeur sur <http://127.0.0.1:5180>. Choisis un schéma, modifie-le, puis enregistre avec **⌘S**.

```bash
make pdf
```

Cette commande recopie les PNG dans `docs/cahier-des-charges/figures/` et recompile le cahier.

## Index

| Famille | Fichiers | Rôle |
|---|---|---|
| Cas d'utilisation | `vue-generale` | 13 cas de niveau objectif utilisateur ; détail dans [../use-cases/fiches.md](../use-cases/fiches.md) |
| Séquence système (SSD) | `seq-01` à `seq-06` | un scénario de cas d'utilisation par diagramme, StudyNova en boîte noire |
| Séquence de conception | `seq-07-conception-generation-quiz` | architecture React → FastAPI → tâche de fond → PostgreSQL / service d'IA |
| Modèle du domaine | `classes-1` à `classes-5` | concepts du métier en 5 vues |
| MCD Merise | `mcd-1` à `mcd-4` | données en 4 vues, alignées sur `database/init/001_schema.sql` |

Les anciennes figures du cahier ne sont plus dans le dossier, mais restent récupérables dans l'historique git :
- les 5 diagrammes de cas d'utilisation ;
- les 6 diagrammes de classes, dont celui des packages ;
- les 5 diagrammes de séquence, qui citaient encore Laravel ;
- l'ancien MCD.

Les règles des cas d'utilisation sont dans [../use-cases/methode.md](../use-cases/methode.md). Celles des autres schémas suivent.

## Règles appliquées

### Diagrammes de séquence
1. Lignes de vie notées `rôle : Type`, acteurs humains à gauche, systèmes externes à droite (Audibert §7-3-1 ; Ambler).
2. Message synchrone : pointe pleine. Message asynchrone : pointe ouverte. Retour : pointillés, seulement s'il apporte une information (Audibert §7-3-2 ; Ambler).
3. Un **SSD par scénario de cas d'utilisation**, avec le système en boîte noire `: StudyNova` (Larman, ch. 10 ; Audibert §9-2-2).
4. Événements nommés par **l'intention**, avec un verbe : `déposerCours`, pas `cliquerBouton` (Larman).
5. Seuls les événements qui traversent la frontière du système figurent ; jamais de SQL ni de tables dans un SSD (Larman).
6. Fragments `alt`, `opt` et `loop` avec gardes `[ ]` (Audibert §7-3-3 ; Larman 3ᵉ éd. §15.4).
7. Barres d'activation omises : elles sont facultatives (Larman 3ᵉ éd. §15.4).
8. Pas d'algorithme : un diagramme de séquence montre des interactions (Fowler, *UML Distilled*, ch. 4).
9. Pas de diagramme « authentification » : ce n'est pas un cas d'utilisation (voir `methode.md`).

### Modèle du domaine (diagrammes de classes d'analyse)
1. **Aucune opération** (Larman 2ᵉ éd. §10.1 ; Audibert §9-3-1).
2. **Aucun identifiant ni clé étrangère** : les liens sont des associations (Larman §12.5).
3. Associations **nommées par un verbe**, avec une multiplicité à chaque extrémité (Ambler).
4. Rôles nommés pour une association réflexive, comme « remplace » sur SéanceDeRévision (Ambler).
5. Composition seulement pour une partie qui partage le cycle de vie de son tout : Passage/Document, Question/Évaluation, Choix/Question, Réponse/Tentative, Message/Conversation. Pas d'agrégation (Fowler ; Audibert §3-3-8).
6. Classe-association pour les propriétés d'un lien, comme MaîtriseDeNotion, sans nommer l'association (Audibert §3-3-7 ; Ambler).
7. Types omis : ils n'ont de sens qu'en conception (Ambler).

### MCD Merise
1. Identifiant souligné en tête de chaque entité.
2. Associations nommées par un verbe, cardinalités (min,max) lues depuis l'entité.
3. **Aucune clé étrangère** au niveau conceptuel.
4. **Aucune donnée calculée** : le score d'une tentative et la justesse d'une réponse se déduisent des choix sélectionnés.
5. Propriétés élémentaires (synonymes d'une notion : entité SYNONYME, pas de propriété multivaluée).
6. Les propriétés d'un couple d'entités sont portées par l'association : MAÎTRISER, S'APPUYER SUR, CITER, RÉFÉRENCER.
7. Passage au relationnel selon trois règles :
   - **R1** : chaque entité devient une table ;
   - **R2** : une association (0,n)/(1,n) des deux côtés devient une table ;
   - **R3** : une association avec une patte (1,1)/(0,1) devient une clé étrangère de ce côté.

   La correspondance avec les 26 tables est donnée dans le cahier des charges.

Sources pour les règles 1 à 7 : Neumann, « Initiation à Merise » (developpez.com) ; fiches ACSI-BD de l'IUT Bordeaux 1 ; cours de Pelleau (Université Côte d'Azur) ; cours de Fort (Sorbonne Université).

### Sources

| Réf. | Source | Lien |
|---|---|---|
| Audibert | L. Audibert, *UML 2* (ch. 3, 7 et 9) | https://laurent-audibert.developpez.com/Cours-UML/ |
| Larman | C. Larman, *Applying UML and Patterns* (ch. 10 et 15, 2ᵉ éd.) ; SSD d'après la 3ᵉ éd. (diapositives de TU Darmstadt et de Rose-Hulman) | https://community.wvu.edu/~hhammar/rts/adv%20rts/UML%20tutorials/UML%20and%20patterns%20by%20Larman/10-dm1.pdf · https://sites.cs.ucsb.edu/~mikec/cs48/project/InteractionLarman.pdf · https://stg-tud.github.io/eise/WS15-SE-12-System_Sequence_Diagrams.pdf |
| Fowler | M. Fowler, *UML Distilled*, ch. 4 ; « AggregationAndComposition » | https://www.informit.com/articles/article.aspx?p=169507 · https://martinfowler.com/bliki/AggregationAndComposition.html |
| Ambler | S. Ambler, règles de style UML (titres des règles) | https://agilemodeling.com/style/sequencediagram.htm · https://agilemodeling.com/style/classdiagram.htm |
| Neumann | I. Neumann, « Initiation à Merise » | https://ineumann.developpez.com/tutoriels/merise/initiation-merise/ |
| Bordeaux | Fiches ACSI-BD, IUT Bordeaux 1 | https://www.labri.fr/perso/sopena/pmwiki/uploads/Site/Fiches_ACSI_DUT.pdf |
| Pelleau | M. Pelleau, Université Côte d'Azur, cours 2 | https://upinfo.univ-cotedazur.fr/assets/ee/bases-de-donnees/cours2-conception-notes.pdf |
| Fort | K. Fort, Sorbonne Université | https://members.loria.fr/KFort/files/fichiers_cours/BasesDeDonn%C3%A9es_DuModeleVersLaBD.pdf |

**Non vérifié dans une source lue :**
- le texte exact de Larman §12.5, connu seulement par des diapositives qui le citent ;
- la spécification OMG UML 2.5.1 ;
- les explications détaillées des règles d'Ambler.
