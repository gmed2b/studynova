# Fiches des cas d'utilisation — StudyNova

> Format : gabarit « fully dressed » de Cockburn pour les cas centraux, format abrégé pour les cas secondaires (voir [methode.md](methode.md) §8).
> Portée de tous les cas : **StudyNova** (le système). Précondition commune à tous les cas d'un acteur humain : **l'acteur est authentifié** (exigence de sécurité, voir [README.md](README.md) §3).
> Les étapes sont écrites en « boîte noire » : ce que fait le système, pas comment il le fait.
> Priorité MoSCoW reprise du cahier des charges (§ « Priorisation des fonctionnalités »).

---

## UC00 — Préparer un examen ☁ *(niveau résumé)*

**Acteur principal :** Étudiant · **Niveau :** résumé (plusieurs semaines) · **Déclencheur :** une date d'examen est connue.

**Scénario nominal**
1. L'étudiant ajoute les cours de la matière ([UC01](#uc01--ajouter-un-cours-à-réviser)).
2. L'étudiant planifie ses révisions jusqu'à l'examen ([UC08](#uc08--planifier-ses-révisions)).
3. L'étudiant réalise ses séances de révision ([UC09](#uc09--réaliser-une-séance-de-révision)) : il s'entraîne ([UC03](#uc03--sentraîner-sur-une-matière)), interroge ses cours ([UC05](#uc05--interroger-ses-cours)) ou prépare des fiches ([UC06](#uc06--préparer-une-fiche-de-révision)).
4. L'étudiant fait régulièrement le point sur sa maîtrise ([UC07](#uc07--faire-le-point-sur-sa-maîtrise)).
5. Quelques jours avant l'examen, l'étudiant passe un examen blanc ([UC04](#uc04--passer-un-examen-blanc)).
6. L'étudiant se présente à l'examen en ayant révisé toutes les notions, en priorité les plus fragiles.

**Extensions**
- 3a. Une séance n'est pas réalisée : StudyNova la replanifie ([UC10](#uc10--replanifier-une-séance-manquée)).
- 5a. L'examen blanc révèle des lacunes : l'étudiant ajuste son planning (UC08) et reprend en 3.

---

## UC01 — Ajouter un cours à réviser

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 · **Must have** |
| **Acteur principal** | Étudiant |
| **Acteur de support** | Service d'IA |
| **Précondition** | L'étudiant est authentifié. |
| **Déclencheur** | L'étudiant dispose d'un nouveau support de cours au format PDF qu'il veut réviser. |

**Parties prenantes et intérêts**
- *Étudiant* : retrouver son cours rangé dans la bonne matière, découpé en notions fidèles au contenu, et prêt pour l'entraînement.
- *Équipe* : le document reste privé ; le coût des appels au service d'IA reste maîtrisé.

**Garanties minimales :** un document n'est jamais visible par un autre utilisateur. En cas d'échec, l'étudiant sait pourquoi, et aucun cours incomplet n'est proposé à l'entraînement.

**Garanties en cas de succès :** le cours est enregistré dans sa matière, découpé en passages repérés par leurs pages, et rattaché à une liste de notions validée par l'étudiant.

**Scénario nominal**
1. L'étudiant choisit la matière et fournit son support de cours.
2. Le système vérifie le format, la taille et la lisibilité du support.
3. Le système extrait le texte et le découpe en passages.
4. Le système obtient du Service d'IA une proposition de notions abordées par le cours.
5. Le système présente les notions proposées, chacune avec les passages qui s'y rattachent.
6. L'étudiant valide la liste, après avoir éventuellement renommé, fusionné ou retiré des notions.
7. Le système enregistre le cours et ses notions, et indique qu'il est prêt pour l'entraînement.

**Extensions**
- 1a. La matière n'existe pas encore : l'étudiant la crée en la nommant, puis le scénario reprend en 1.
- 2a. Le fichier n'est pas un PDF, dépasse 15 Mo ou est illisible : le système explique le problème. Fin en échec.
- 3a. Le PDF ne contient pas de texte exploitable (document scanné) : le système le signale. L'OCR n'est pas prévu en première version. Fin en échec.
- 4a. Le Service d'IA ne répond pas : le système conserve le cours sans notions et propose de relancer l'analyse plus tard.
- 5a. Une notion proposée existe déjà dans la matière, éventuellement sous un autre nom : le système la rattache à la notion existante.
- 6a. L'étudiant interrompt la validation : le cours est conservé, mais il n'est pas proposé à l'entraînement tant que ses notions ne sont pas validées.

---

## UC02 — Gérer ses matières et ses cours *(format abrégé, regroupement CRUD)*

**Acteur principal :** Étudiant · **Niveau :** objectif utilisateur · **Must have**.

L'étudiant réorganise son espace de révision. Il peut :
- renommer, décrire ou supprimer une matière ;
- consulter un cours ou le supprimer ;
- corriger les notions d'une matière : renommer, fusionner, rattacher un passage à une autre notion.

Le système refuse toute action sur une matière ou un cours d'un autre étudiant, et demande une confirmation avant toute suppression. Supprimer une matière ou un cours supprime aussi ce qui en dépend, y compris les évaluations et leurs tentatives. Un message doit donc prévenir l'étudiant de ce qui sera perdu. C'est la règle actuellement implémentée en base (`database/README.md`).

---

## UC03 — S'entraîner sur une matière

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 · **Must have** |
| **Acteur principal** | Étudiant |
| **Acteur de support** | Service d'IA |
| **Précondition** | L'étudiant est authentifié ; la matière contient au moins un cours aux notions validées (UC01). |
| **Déclencheur** | L'étudiant veut vérifier ce qu'il a compris, de lui-même, sur recommandation (UC07) ou pendant une séance (UC09). |

**Parties prenantes et intérêts**
- *Étudiant* : des questions fidèles à son cours, une correction immédiate et expliquée, et la possibilité de vérifier la réponse dans le cours.
- *Étudiant (plus tard)* : un historique et une mesure de maîtrise qui reflètent fidèlement ses réponses.
- *Équipe* : des appels au service d'IA limités et des questions vérifiables, puisque l'IA peut se tromper.

**Garanties minimales :** une réponse donnée par l'étudiant n'est jamais perdue ni modifiée après coup ; le score d'une tentative passée n'est jamais modifié silencieusement.

**Garanties en cas de succès :** la tentative est enregistrée (date, réponses, score) et la maîtrise des notions concernées est mise à jour.

**Scénario nominal**
1. L'étudiant choisit un ou plusieurs cours de la matière, et s'il le souhaite les notions et le nombre de questions.
2. Le système obtient du Service d'IA des questions construites à partir des passages de ces cours.
3. Le système contrôle les questions reçues, puis présente le quiz.
4. L'étudiant répond aux questions.
5. L'étudiant remet le quiz.
6. Le système corrige les réponses, enregistre la tentative et met à jour la maîtrise des notions.
7. Le système présente le score, la correction expliquée de chaque question et le passage du cours dont elle provient.

**Extensions**
- 1a. L'étudiant reprend un quiz déjà généré : le scénario passe directement en 4. La génération n'est pas refaite.
- 1b. L'étudiant ne choisit pas de notions : le système privilégie les notions les moins maîtrisées.
- 2a. Le Service d'IA est indisponible ou renvoie des questions invalides : le système réessaie une fois, puis invite l'étudiant à réessayer plus tard. Les quiz déjà enregistrés restent disponibles. Fin en échec.
- 4a. L'étudiant quitte avant la fin : les réponses données sont conservées. La tentative est marquée abandonnée et n'entre pas dans le calcul de maîtrise.
- 7a. L'étudiant estime qu'une question est erronée : il la signale avec un motif (UC11).

---

## UC04 — Passer un examen blanc

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 · **Should have** |
| **Acteur principal** | Étudiant |
| **Acteur de support** | Service d'IA |
| **Précondition** | L'étudiant est authentifié ; la matière contient des notions validées. |
| **Déclencheur** | L'étudiant veut se tester en conditions réelles avant un examen. |

**Parties prenantes et intérêts**
- *Étudiant* : une épreuve représentative de toute la matière, une note fiable et un bilan qui dit quoi revoir.
- *Équipe* : un chronomètre qui ne peut pas être contourné, et des réponses qui ne sont pas perdues.

**Garanties minimales :** les réponses données sont conservées, même en cas de fermeture du navigateur. L'heure de fin est calculée par le serveur ; fermer le navigateur ne suspend pas le temps.

**Garanties en cas de succès :** l'épreuve est enregistrée avec sa note et son bilan par notion, et la maîtrise des notions est mise à jour.

**Scénario nominal**
1. L'étudiant choisit la matière et la durée de l'épreuve.
2. Le système obtient du Service d'IA un sujet qui couvre les notions de la matière, à partir de ses cours.
3. L'étudiant démarre l'épreuve ; le système fixe l'heure de fin.
4. L'étudiant répond aux questions, dans l'ordre de son choix.
5. L'étudiant remet sa copie.
6. Le système corrige, enregistre l'épreuve et met à jour la maîtrise des notions.
7. Le système présente la note, les erreurs commentées et le bilan par notion.

**Extensions**
- 1a. Un examen blanc a déjà été préparé pour cette matière : l'étudiant peut le passer directement, et le scénario reprend en 3.
- 2a. Le Service d'IA est indisponible : l'épreuve n'est pas créée et l'étudiant peut réessayer plus tard. Fin en échec.
- 4a. Le temps est écoulé : le système clôture automatiquement la copie avec les réponses enregistrées, et le scénario reprend en 6.
- 4b. L'étudiant ferme son navigateur : il reprend l'épreuve là où il l'avait laissée, tant que l'heure de fin n'est pas atteinte.
- 7a. Le bilan révèle des lacunes : le système propose d'en tenir compte dans le planning (UC08).

---

## UC05 — Interroger ses cours

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 · **Should have** |
| **Acteur principal** | Étudiant |
| **Acteur de support** | Service d'IA |
| **Précondition** | L'étudiant est authentifié ; la matière contient au moins un cours analysé (UC01). |
| **Déclencheur** | L'étudiant ne comprend pas un point de son cours et veut une explication. |

**Parties prenantes et intérêts**
- *Étudiant* : une réponse claire, fondée sur **son** cours, avec les passages pour vérifier.
- *Équipe* : aucune réponse présentée comme sourcée sans source réelle ; transmission au service d'IA limitée aux passages nécessaires.

**Garanties minimales :** une réponse n'affiche jamais de référence inventée.

**Garanties en cas de succès :** la réponse est affichée avec ses références aux passages utilisés, et l'échange est conservé dans l'historique de la conversation.

**Scénario nominal**
1. L'étudiant ouvre une conversation sur une matière.
2. L'étudiant pose sa question.
3. Le système recherche les passages de ses cours utiles à la question.
4. Le système obtient du Service d'IA une réponse fondée sur ces passages.
5. Le système affiche la réponse, avec la référence de chaque passage utilisé (document et pages).
6. L'étudiant consulte un passage cité, ou pose une nouvelle question (retour en 2).

**Extensions**
- 1a. L'étudiant reprend une conversation existante : le système affiche l'historique des échanges.
- 3a. Aucun passage pertinent n'est trouvé : le système l'indique au lieu de répondre sans source. Fin.
- 4a. Le Service d'IA ne répond pas : le système l'indique ; la question est conservée et peut être renvoyée.

---

## UC06 — Préparer une fiche de révision

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 · **Should have** |
| **Acteur principal** | Étudiant |
| **Acteur de support** | Service d'IA |
| **Précondition** | L'étudiant est authentifié ; la matière contient au moins un cours analysé (UC01). |
| **Déclencheur** | L'étudiant veut une synthèse à relire sur une matière, un cours ou une notion. |

**Parties prenantes et intérêts**
- *Étudiant* : une fiche courte et fidèle au cours (définitions, idées importantes, exemples), qu'il peut garder.
- *Équipe* : une fiche présentée comme une aide, avec ses sources, et non comme un remplacement du cours.

**Garanties en cas de succès :** la fiche est sauvegardée avec ses sources et reste consultable.

**Scénario nominal**
1. L'étudiant choisit le sujet de la fiche : une matière, un cours ou une notion.
2. Le système rassemble les passages du cours correspondants.
3. Le système obtient du Service d'IA une fiche structurée à partir de ces passages.
4. Le système présente la fiche avec ses sources.
5. L'étudiant sauvegarde la fiche.

**Extensions**
- 1a. L'étudiant rouvre une fiche déjà sauvegardée : le système l'affiche avec ses sources. Fin.
- 3a. Le Service d'IA ne répond pas : le système l'indique et l'étudiant peut réessayer plus tard. Fin en échec.
- 5a. L'étudiant ne sauvegarde pas : la fiche n'est pas conservée.

---

## UC07 — Faire le point sur sa maîtrise

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 · **Must have** (historique) / **Should have** (lacunes) |
| **Acteur principal** | Étudiant |
| **Précondition** | L'étudiant est authentifié. |
| **Déclencheur** | L'étudiant veut savoir où il en est et quoi retravailler (après un quiz, avant de planifier, chaque semaine…). |

**Parties prenantes et intérêts**
- *Étudiant* : savoir sur quelles notions il progresse et lesquelles retravailler en priorité, avec une justification compréhensible.
- *Équipe* : des indicateurs défendables, calculés uniquement à partir des réponses enregistrées, jamais à partir d'un avis de l'IA.

**Garanties en cas de succès :** l'étudiant connaît ses notions à retravailler et l'action recommandée pour chacune.

**Scénario nominal**
1. L'étudiant choisit une matière, ou l'ensemble de ses matières.
2. Le système présente l'évolution de ses résultats et l'historique de ses tentatives.
3. Le système présente la maîtrise de chaque notion, avec le nombre de réponses sur lequel elle repose.
4. Le système signale les notions à retravailler en priorité et explique pourquoi (taux d'erreur, dernières erreurs, temps écoulé depuis la dernière révision).
5. L'étudiant choisit une notion à retravailler.
6. Le système propose les passages du cours à relire et un entraînement ciblé.
7. L'étudiant lance l'entraînement ciblé (UC03).

**Extensions**
- 2a. Aucune tentative enregistrée : le système explique comment commencer (ajouter un cours, s'entraîner).
- 3a. Une notion a trop peu de réponses : elle est affichée « pas assez de données » et n'est pas présentée comme lacune.
- 7a. L'étudiant préfère réviser la notion autrement : il interroge ses cours (UC05) ou prépare une fiche (UC06).

---

## UC08 — Planifier ses révisions

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 · **Must have** |
| **Acteur principal** | Étudiant |
| **Précondition** | L'étudiant est authentifié ; la matière contient des notions validées. |
| **Déclencheur** | L'étudiant connaît la date d'un examen et veut organiser ses révisions. |

**Parties prenantes et intérêts**
- *Étudiant* : un programme réaliste, compatible avec ses contraintes, qui donne plus de place à ses points faibles.
- *Équipe* : des choix de séances explicables, ce qui est la différence revendiquée face aux outils concurrents.

**Garanties minimales :** aucune séance hors des disponibilités déclarées, aucun chevauchement entre séances, y compris entre matières.

**Garanties en cas de succès :** des séances de 30 ou 60 minutes sont enregistrées jusqu'à la date d'examen. Chaque séance cible une notion, avec sa priorité et la raison de ce choix.

**Scénario nominal**
1. L'étudiant indique la matière et la date de l'examen.
2. L'étudiant indique ou confirme ses disponibilités (créneaux ponctuels ou hebdomadaires).
3. Le système calcule la priorité de chaque notion à partir du taux d'erreur, de l'urgence de l'examen et du temps écoulé depuis la dernière révision.
4. Le système répartit des séances de 30 ou 60 minutes dans les créneaux disponibles, en commençant par les notions les plus prioritaires.
5. Le système présente le planning proposé et, pour chaque séance, la notion visée et sa raison.
6. L'étudiant accepte le planning.
7. Le système enregistre les séances.

**Extensions**
- 3a. Une notion n'a encore jamais été évaluée : elle reçoit une priorité initiale neutre.
- 4a. Les créneaux sont insuffisants avant l'examen : le système conserve les séances les plus prioritaires et indique le nombre de séances non placées. Il ne crée aucun créneau hors disponibilités.
- 6a. L'étudiant modifie ses disponibilités ou la date d'examen : seules les séances futures non réalisées sont recalculées, et le scénario reprend en 3.

---

## UC09 — Réaliser une séance de révision

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 · **Must have** |
| **Acteur principal** | Étudiant |
| **Précondition** | L'étudiant est authentifié ; une séance est planifiée (UC08). |
| **Déclencheur** | L'heure d'une séance planifiée arrive ; l'étudiant ouvre la séance. |

**Parties prenantes et intérêts**
- *Étudiant* : savoir immédiatement quoi travailler, sans réfléchir à l'organisation, et voir son planning s'adapter à ses résultats.

**Garanties en cas de succès :** la séance est marquée réalisée, les résultats d'entraînement sont enregistrés, et les priorités des séances suivantes en tiennent compte.

**Scénario nominal**
1. L'étudiant ouvre la séance prévue.
2. Le système présente la notion visée, la raison de ce choix et les passages du cours à relire.
3. L'étudiant relit les passages.
4. L'étudiant s'entraîne sur la notion de la séance (UC03).
5. L'étudiant déclare la séance terminée.
6. Le système marque la séance réalisée et recalcule les priorités des séances futures.

**Extensions**
- 1a. L'étudiant ne peut pas faire la séance : il la déclare manquée, et le système la replanifie (UC10, à partir de l'étape 2).
- 4a. L'étudiant ne fait pas l'entraînement : la séance peut être terminée ; la maîtrise n'est pas modifiée.

---

## UC10 — Replanifier une séance manquée

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 · **Should have** |
| **Acteur principal** | **Temps** : la fin du créneau d'une séance non réalisée (voir [methode.md](methode.md) §4) |
| **Précondition** | Une séance planifiée n'a pas été déclarée réalisée à la fin de son créneau. |
| **Déclencheur** | La fin du créneau est atteinte. Autre déclencheur : l'étudiant déclare la séance manquée (UC09, 1a). |

**Parties prenantes et intérêts**
- *Étudiant* : ne pas perdre le travail prévu, être prévenu, et comprendre la nouvelle organisation.

**Garanties minimales :** aucune séance n'est déplacée hors des disponibilités ni en chevauchement ; l'historique des séances passées est conservé.

**Garanties en cas de succès :** la notion de la séance manquée est reprogrammée avant l'examen, et l'étudiant est informé avec la raison.

**Scénario nominal**
1. Le système constate qu'une séance n'a pas été réalisée.
2. Le système marque la séance comme manquée.
3. Le système recalcule la priorité de la notion concernée.
4. Le système reprogramme la notion dans le premier créneau libre compatible avant l'examen.
5. Le système informe l'étudiant du changement et de sa raison.

**Extensions**
- 4a. Il ne reste aucun créneau libre avant l'examen : le système prévient l'étudiant, sans créer de créneau hors disponibilités. Fin en échec.

---

## UC11 — Traiter un signalement *(format abrégé)*

**Acteur principal :** Administrateur · **Niveau :** objectif utilisateur · **Should have**.

L'administrateur consulte les questions signalées par les étudiants (UC03, 7a). Pour chacune, il voit l'énoncé, les choix, la réponse attendue, le motif de l'étudiant et **le seul passage du cours dont la question provient**. Il n'a pas accès au reste du document, qui reste privé.

Il accepte le signalement (la question est corrigée ou retirée des prochains quiz) ou le rejette, avec une note. Le score des tentatives passées n'est pas modifié silencieusement. La décision est **journalisée** (administrateur, action, date).

---

## UC12 — Gérer les comptes utilisateurs *(format abrégé, regroupement CRUD)*

**Acteur principal :** Administrateur · **Niveau :** objectif utilisateur · **Should have**.

L'administrateur recherche un compte et consulte son état : inscription, dernière connexion, compte actif ou non, nombre de signalements. Il peut désactiver ou réactiver le compte. Chaque changement d'état est **journalisé**. Il ne voit ni les documents ni les résultats détaillés de l'étudiant.

---

## UC13 — Suivre l'activité de la plateforme *(format abrégé)*

**Acteur principal :** Administrateur · **Niveau :** objectif utilisateur · **Should have**.

L'administrateur consulte des statistiques générales et agrégées :
- nombre de comptes actifs ;
- quiz générés et passés ;
- signalements ouverts ;
- volume et coût des appels au service d'IA.

Ces chiffres ne donnent accès à aucune donnée individuelle d'étudiant.
