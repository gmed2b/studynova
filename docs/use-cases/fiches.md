# Fiches des cas d'utilisation — StudyNova

> Format : gabarit « fully dressed » de Cockburn pour les cas centraux, format abrégé pour les cas secondaires (voir [methode.md](methode.md) §8).
> Portée de tous les cas : **StudyNova** (le système). Précondition commune à tous les cas d'un acteur humain : **l'acteur est authentifié** (exigence de sécurité, voir [README.md](README.md)).
> Les étapes sont écrites en « boîte noire » : ce que fait le système, pas comment il le fait.

---

## UC00 — Préparer un examen ☁ *(niveau résumé)*

**Acteur principal :** Étudiant · **Niveau :** résumé (plusieurs semaines) · **Déclencheur :** une date d'examen est connue.

**Scénario nominal**
1. L'étudiant ajoute les cours de la matière ([UC01](#uc01--ajouter-un-cours-à-réviser)).
2. L'étudiant planifie ses révisions jusqu'à l'examen ([UC06](#uc06--planifier-ses-révisions)).
3. L'étudiant réalise ses séances de révision ([UC07](#uc07--réaliser-une-séance-de-révision)), en s'entraînant ([UC03](#uc03--sentraîner-sur-une-matière)).
4. L'étudiant fait régulièrement le point sur sa maîtrise ([UC05](#uc05--faire-le-point-sur-sa-maîtrise)).
5. Quelques jours avant l'examen, l'étudiant passe un examen blanc ([UC04](#uc04--passer-un-examen-blanc)).
6. L'étudiant se présente à l'examen en ayant révisé toutes les notions, en priorité les plus fragiles.

**Extensions**
- 3a. Une séance n'est pas réalisée : StudyNova replanifie ([UC08](#uc08--replanifier-une-séance-manquée)).
- 5a. L'examen blanc révèle des lacunes : l'étudiant ajuste son planning (UC06) et reprend en 3.

---

## UC01 — Ajouter un cours à réviser

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 |
| **Acteur principal** | Étudiant |
| **Acteur de support** | Service d'IA |
| **Précondition** | L'étudiant est authentifié. |
| **Déclencheur** | L'étudiant dispose d'un nouveau support de cours (PDF, Word, photo) qu'il veut réviser. |

**Parties prenantes et intérêts**
- *Étudiant* : retrouver son cours rangé dans la bonne matière, découpé en notions fidèles au contenu, et prêt pour l'entraînement.
- *Établissement / équipe* : le document reste privé ; le coût des appels au service d'IA reste maîtrisé.

**Garanties minimales :** un document n'est jamais visible par un autre utilisateur. En cas d'échec, l'étudiant sait pourquoi, et aucun cours incomplet n'est proposé à l'entraînement.

**Garanties en cas de succès :** le cours est enregistré dans sa matière, découpé en passages, et rattaché à une liste de notions validée par l'étudiant.

**Scénario nominal**
1. L'étudiant choisit la matière et fournit son support de cours.
2. Le système vérifie le format et la lisibilité du support.
3. Le système extrait le contenu et le découpe en passages.
4. Le système obtient du Service d'IA une proposition de notions abordées par le cours.
5. Le système présente les notions proposées, chacune avec les passages qui s'y rattachent.
6. L'étudiant valide la liste, après avoir éventuellement renommé, fusionné ou retiré des notions.
7. Le système enregistre le cours et ses notions, et indique qu'il est prêt pour l'entraînement.

**Extensions**
- 1a. La matière n'existe pas encore : l'étudiant la crée en la nommant, puis le scénario reprend en 1.
- 2a. Le format n'est pas accepté ou le fichier est illisible : le système explique le problème. Fin en échec.
- 3a. Le support contient trop peu de texte exploitable (par exemple une photo floue) : le système le signale et propose de le remplacer.
- 4a. Le Service d'IA ne répond pas : le système conserve le cours sans notions et propose de relancer l'analyse plus tard.
- 5a. Une notion proposée existe déjà dans la matière : le système propose de la fusionner avec la notion existante.
- 6a. L'étudiant interrompt la validation : le cours est conservé en brouillon et n'est pas proposé à l'entraînement.

---

## UC02 — Gérer ses matières et ses cours *(format abrégé, regroupement CRUD)*

**Acteur principal :** Étudiant · **Niveau :** objectif utilisateur.

L'étudiant réorganise son espace de révision. Il peut :
- renommer ou supprimer une matière ;
- consulter un cours, le remplacer par une nouvelle version ou le supprimer ;
- corriger les notions d'une matière : renommer, fusionner, rattacher un passage à une autre notion.

Le système refuse toute action sur une matière ou un cours appartenant à un autre étudiant. La suppression d'un cours ou d'une matière demande une confirmation. Elle **ne supprime pas l'historique des tentatives**, car une tentative n'écrase et n'efface jamais la précédente. Le traitement des questions issues d'un cours supprimé est **à décider**.

---

## UC03 — S'entraîner sur une matière

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 |
| **Acteur principal** | Étudiant |
| **Acteur de support** | Service d'IA |
| **Précondition** | L'étudiant est authentifié ; la matière contient au moins un cours aux notions validées (UC01). |
| **Déclencheur** | L'étudiant veut vérifier ce qu'il a compris, de lui-même, sur recommandation (UC05) ou pendant une séance (UC07). |

**Parties prenantes et intérêts**
- *Étudiant* : des questions fidèles à son cours, une correction immédiate et expliquée, et la possibilité de vérifier la réponse dans le cours.
- *Étudiant (plus tard)* : un historique et une mesure de maîtrise qui reflètent fidèlement ses réponses.
- *Équipe* : des appels au service d'IA limités et des questions vérifiables, puisque l'IA peut se tromper.

**Garanties minimales :** une réponse donnée par l'étudiant n'est jamais perdue ni modifiée après coup.

**Garanties en cas de succès :** la tentative est enregistrée (date, réponses, score) et la maîtrise des notions concernées est mise à jour.

**Scénario nominal**
1. L'étudiant choisit la matière et, s'il le souhaite, les notions et le nombre de questions.
2. Le système obtient du Service d'IA des questions construites à partir des passages des notions choisies.
3. Le système contrôle les questions reçues et présente le quiz.
4. L'étudiant répond aux questions.
5. L'étudiant termine le quiz.
6. Le système corrige les réponses, enregistre la tentative et met à jour la maîtrise des notions.
7. Le système présente le score, la correction expliquée de chaque question, et le passage du cours dont elle provient.

**Extensions**
- 1a. L'étudiant ne choisit pas de notions : le système privilégie les notions les moins maîtrisées.
- 2a. Le Service d'IA est indisponible ou renvoie des questions invalides : le système réessaie une fois. S'il existe des questions déjà générées pour ces notions, il les propose. Sinon, il invite l'étudiant à réessayer plus tard. Fin en échec.
- 4a. L'étudiant quitte avant la fin : les réponses données sont conservées. La tentative est marquée incomplète et n'entre pas dans le calcul de maîtrise.
- 7a. L'étudiant estime qu'une question est erronée : il la signale avec un commentaire. La question est écartée des prochains quiz jusqu'à son traitement (UC09).

---

## UC04 — Passer un examen blanc

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 |
| **Acteur principal** | Étudiant |
| **Acteur de support** | Service d'IA |
| **Précondition** | L'étudiant est authentifié ; la matière contient des notions validées. |
| **Déclencheur** | L'étudiant veut se tester en conditions réelles avant un examen. |

**Parties prenantes et intérêts**
- *Étudiant* : une épreuve représentative de toute la matière, une note fiable et un bilan qui dit quoi revoir.
- *Équipe* : un chronomètre qui ne peut pas être contourné, et des réponses qui ne sont pas perdues.

**Garanties minimales :** les réponses données sont conservées, même en cas de fermeture du navigateur. La durée de l'épreuve est contrôlée par le système, pas par l'appareil de l'étudiant.

**Garanties en cas de succès :** l'épreuve est enregistrée avec sa note et son bilan par notion, et la maîtrise des notions est mise à jour.

**Scénario nominal**
1. L'étudiant choisit la matière et la durée de l'épreuve.
2. Le système compose un sujet qui couvre toutes les notions, en surreprésentant les moins maîtrisées.
3. L'étudiant démarre l'épreuve, et le décompte du temps commence.
4. L'étudiant répond aux questions, dans l'ordre de son choix.
5. L'étudiant remet sa copie.
6. Le système corrige, enregistre l'épreuve et met à jour la maîtrise des notions.
7. Le système présente la note, les erreurs commentées et le bilan par notion.

**Extensions**
- 2a. Les questions existantes ne suffisent pas : le système obtient du Service d'IA les questions manquantes.
- 2b. Le Service d'IA est indisponible et les questions existantes ne suffisent pas : l'épreuve n'est pas proposée. Fin en échec.
- 4a. Le temps est écoulé : le système remet automatiquement la copie, et le scénario reprend en 6.
- 4b. L'étudiant ferme son navigateur : il reprend l'épreuve où il l'avait laissée, tant que le temps n'est pas écoulé.
- 7a. Le bilan révèle des lacunes : le système propose de les intégrer au planning (UC06).

---

## UC05 — Faire le point sur sa maîtrise

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 |
| **Acteur principal** | Étudiant |
| **Précondition** | L'étudiant est authentifié. |
| **Déclencheur** | L'étudiant veut savoir où il en est et quoi retravailler (après un quiz, avant de planifier, chaque semaine…). |

**Parties prenantes et intérêts**
- *Étudiant* : savoir sur quelles notions il progresse et lesquelles retravailler en priorité, avec une justification compréhensible.
- *Équipe* : des indicateurs défendables, calculés uniquement à partir des réponses enregistrées, jamais à partir d'un avis de l'IA.

**Garanties en cas de succès :** l'étudiant connaît ses notions à retravailler et l'action recommandée pour chacune.

**Scénario nominal**
1. L'étudiant choisit une matière, ou l'ensemble de ses matières.
2. Le système présente l'évolution de ses résultats dans le temps et l'historique de ses tentatives.
3. Le système présente le niveau de maîtrise de chaque notion, avec le nombre de réponses sur lequel il repose.
4. Le système signale les notions à retravailler en priorité, en expliquant pourquoi : taux de réussite, dernières erreurs, temps écoulé depuis la dernière révision.
5. L'étudiant choisit une notion à retravailler.
6. Le système propose les passages du cours à relire et un entraînement ciblé.
7. L'étudiant lance l'entraînement ciblé (UC03).

**Extensions**
- 2a. Aucune tentative enregistrée : le système explique comment commencer (ajouter un cours, s'entraîner).
- 3a. Une notion a trop peu de réponses : elle est affichée « pas assez de données » et n'est pas présentée comme lacune.
- 7a. L'étudiant préfère planifier : il ajoute la notion à son planning (UC06).

---

## UC06 — Planifier ses révisions

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 |
| **Acteur principal** | Étudiant |
| **Acteur de support** | Calendrier universitaire *(V2)* |
| **Précondition** | L'étudiant est authentifié ; la matière contient des notions validées. |
| **Déclencheur** | L'étudiant connaît la date d'un examen et veut organiser ses révisions. |

**Parties prenantes et intérêts**
- *Étudiant* : un programme réaliste, compatible avec ses contraintes, qui donne plus de place à ses points faibles.
- *Équipe* : des choix de séances explicables, ce qui est la différence revendiquée face aux outils concurrents.

**Garanties minimales :** aucune séance hors des disponibilités déclarées, aucun chevauchement entre séances, y compris avec les autres matières.

**Garanties en cas de succès :** un planning de séances est enregistré jusqu'à la date d'examen. Chaque séance cible des notions, avec la raison de ce choix.

**Scénario nominal**
1. L'étudiant indique la matière et la date de l'examen.
2. L'étudiant indique ou confirme ses disponibilités : créneaux hebdomadaires et durée maximale par jour.
3. Le système établit la priorité de chaque notion à partir de la maîtrise, de l'oubli estimé et de la proximité de l'examen.
4. Le système répartit des séances dans les créneaux disponibles jusqu'à l'examen.
5. Le système présente le planning proposé et, pour chaque séance, les notions visées et leur raison.
6. L'étudiant accepte le planning.
7. Le système enregistre les séances et programme leurs rappels.

**Extensions**
- 2a. *(V2)* L'étudiant relie son calendrier universitaire : le système retire des disponibilités les créneaux de cours.
- 3a. Aucun entraînement n'a encore été fait : toutes les notions ont la même priorité et le temps est réparti équitablement.
- 4a. Les créneaux sont insuffisants avant l'examen : le système le signale. Il propose d'ajouter des créneaux ou de ne réviser que les notions prioritaires.
- 6a. L'étudiant déplace ou supprime une séance : le système vérifie les contraintes, puis réajuste les autres séances.

---

## UC07 — Réaliser une séance de révision

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 |
| **Acteur principal** | Étudiant |
| **Précondition** | L'étudiant est authentifié ; une séance est planifiée (UC06). |
| **Déclencheur** | L'heure d'une séance planifiée arrive ; l'étudiant ouvre la séance. |

**Parties prenantes et intérêts**
- *Étudiant* : savoir immédiatement quoi travailler, sans réfléchir à l'organisation, et voir son planning s'adapter à ses résultats.

**Garanties en cas de succès :** la séance est marquée réalisée. Les résultats d'entraînement sont enregistrés, et les séances suivantes tiennent compte de ces résultats.

**Scénario nominal**
1. L'étudiant ouvre la séance prévue.
2. Le système présente les notions visées, la raison de ce choix et les passages du cours à relire.
3. L'étudiant relit les passages.
4. L'étudiant s'entraîne sur les notions de la séance (UC03).
5. L'étudiant déclare la séance terminée.
6. Le système marque la séance réalisée et réajuste les priorités des séances suivantes.

**Extensions**
- 1a. L'étudiant ne peut pas faire la séance : il la déclare manquée, et le système la replanifie (UC08, à partir de l'étape 2).
- 4a. L'étudiant ne fait pas l'entraînement : la séance peut être terminée ; la maîtrise n'est pas modifiée.
- 6a. Les résultats sont très faibles sur une notion : le système propose une séance supplémentaire sur cette notion avant l'examen.

---

## UC08 — Replanifier une séance manquée

| | |
|---|---|
| **Niveau** | objectif utilisateur 🌊 *(V1 ou V2 : à confirmer, cf. cahier des charges F06)* |
| **Acteur principal** | **Temps** : la fin du créneau d'une séance non réalisée (voir [methode.md](methode.md) §4) |
| **Précondition** | Une séance planifiée n'a pas été déclarée réalisée à la fin de son créneau. |
| **Déclencheur** | La fin du créneau est atteinte. Autre déclencheur : l'étudiant déclare la séance manquée (UC07, 1a). |

**Parties prenantes et intérêts**
- *Étudiant* : ne pas perdre le travail prévu, être prévenu, et comprendre la nouvelle organisation.

**Garanties minimales :** aucune séance n'est déplacée hors des disponibilités ni en chevauchement.

**Garanties en cas de succès :** les notions de la séance manquée sont reprogrammées avant l'examen, et l'étudiant est informé avec la raison.

**Scénario nominal**
1. Le système constate qu'une séance n'a pas été réalisée.
2. Le système marque la séance comme manquée.
3. Le système réévalue la priorité des notions de cette séance.
4. Le système reprogramme ces notions dans les prochains créneaux libres avant l'examen.
5. Le système informe l'étudiant du changement et de sa raison.

**Extensions**
- 4a. Il ne reste aucun créneau libre avant l'examen : le système prévient l'étudiant. Il propose d'ajouter un créneau ou d'alléger les séances restantes.
- 4b. Plusieurs séances ont été manquées d'affilée : le système propose de revoir les disponibilités (UC06).

---

## UC09 — Traiter un signalement *(format abrégé — périmètre V1 à confirmer)*

**Acteur principal :** Administrateur · **Niveau :** objectif utilisateur.

L'administrateur consulte les questions signalées par les étudiants (UC03, 7a). Pour chacune, il voit :
- l'énoncé ;
- la réponse attendue ;
- le commentaire de l'étudiant ;
- **le seul passage du cours dont la question provient**.

Il n'a pas accès au reste du document, qui reste privé. Il retire la question ou la rétablit. Dans les deux cas, l'étudiant est informé, et le signalement est clos avec sa décision.

---

## UC10 — Gérer les comptes utilisateurs *(format abrégé — périmètre V1 à confirmer)*

**Acteur principal :** Administrateur · **Niveau :** objectif utilisateur (regroupement CRUD).

L'administrateur recherche un compte et consulte ses informations d'usage : date d'inscription, activité, nombre de signalements. Il peut suspendre ou réactiver le compte, avec un motif enregistré. Il ne voit ni les documents ni les résultats détaillés de l'étudiant.
