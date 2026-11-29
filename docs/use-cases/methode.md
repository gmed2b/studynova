# Méthode : comment écrire de vrais cas d'utilisation

> Synthèse des règles établies, avec leurs sources. Elle sert de grille pour construire et vérifier le modèle de StudyNova ([README.md](README.md), [fiches.md](fiches.md)).
> Les références entre crochets renvoient au tableau des sources en fin de document. Les numéros de page sont ceux des documents lus.

## 1. Ce qu'est un cas d'utilisation

- **Un objectif atteint par un acteur.** Un cas d'utilisation décrit toutes les façons d'utiliser le système pour atteindre *un* objectif donné d'*un* utilisateur donné [J, p. 3]. Il produit un résultat observable qui a de la valeur pour cet acteur [UML §16.3.6 ; J, p. 13].
- **Un contrat de comportement.** Le cas fixe ce que le système garantit à ses parties prenantes, y compris celles qui ne sont pas présentes pendant l'interaction (par exemple l'établissement, pour la confidentialité) [C, ch. 2, p. 33-34].
- **Le texte d'abord.** La vraie valeur d'un modèle de cas d'utilisation est dans les descriptions textuelles [Bi, p. 145]. Le diagramme n'est qu'une table des matières [FwU ; L3, p. 89-90]. Larman voit même dans l'obsession des diagrammes et des relations un signe de débutant [L3, p. 89-90].

> **Conséquence pour nous.** Le livrable principal, ce sont les **fiches textuelles** ([fiches.md](fiches.md)). Le diagramme résume.

## 2. Le bon niveau : la règle qui exclut « Se connecter »

Cockburn distingue **trois niveaux d'objectif** [C, ch. 5, p. 57-60] :

| Niveau | Symbole | Exemple StudyNova | Rôle |
|---|---|---|---|
| **Résumé** (stratégique) | ☁ nuage / cerf-volant | *Préparer un examen* (plusieurs semaines) | relie et ordonne les objectifs utilisateur |
| **Objectif utilisateur** | 🌊 niveau de la mer | *S'entraîner sur une matière* | **c'est le niveau qui compte**, celui qui justifie l'existence du système |
| **Sous-fonction** | 🐟 poisson / palourde | *S'authentifier*, *Générer des questions* | étape d'un autre cas ; on ne l'écrit à part que si elle est réutilisée |

Trois tests permettent de vérifier qu'un cas est au niveau objectif utilisateur :

1. **Test de la pause café** [C, §5.1, p. 58]. Une fois le cas terminé, l'acteur peut-il repartir satisfait et prendre sa pause ? Le cas doit tenir en *une personne, une séance*, soit environ 2 à 20 minutes. Cockburn prend lui-même l'exemple de la connexion : se connecter 42 fois de suite ne remplit pas la mission de l'utilisateur. Ce n'est donc pas un objectif utilisateur.
2. **Boss Test** [L3, p. 87-88] : « Your boss asks, "What have you been doing all day?" You reply: "Logging in!" ». Si le chef n'est pas satisfait, le cas n'apporte pas de valeur mesurable. Larman nuance : l'authentification peut échouer à ce test et rester importante et difficile à réaliser. Elle n'en est pas pour autant un cas principal.
3. **Tests EBP et taille** [L3, p. 88]. Un *processus métier élémentaire* est fait par une personne, en une séance, en réponse à un événement. Il ajoute une valeur mesurable et laisse les données dans un état cohérent. Le scénario principal fait environ **5 à 10 étapes**. Une étape isolée, comme « supprimer une ligne » ou « imprimer », n'est pas un cas.

Larman fait le même diagnostic dans son atelier d'exemple [L2b, p. 62-68]. Le caissier propose « se connecter » comme objectif, parce qu'il pense à l'écran de connexion (identifiant, mot de passe). L'analyste remonte alors à l'objectif réel, qui est d'enregistrer les ventes.

## 3. Où va l'authentification

Trois placements sont documentés. Ils se combinent, et aucun ne fait de « Se connecter » un cas principal.

1. **Précondition des cas** [L2, p. 54-55 ; L3, p. 67]. Par exemple « Le caissier est identifié et authentifié ». Une précondition n'est pas testée dans le cas, elle est supposée vraie.
2. **Exigence transverse de sécurité** [L2, p. 84]. Dans la spécification supplémentaire (FURPS+), on écrit « toute utilisation exige une authentification ».
3. **Cas de niveau sous-fonction**, seulement s'il est complexe ou partagé (par exemple une authentification unique, SSO) [L3, p. 89 ; L2b, p. 62]. Il est alors étiqueté *sous-fonction*, jamais objectif utilisateur. Cockburn place *Log In* et *Log Out* parmi les sous-fonctions [C, p. 59 ; Cp, ch. 3].

**Choix pour StudyNova.** L'authentification devient une précondition de chaque fiche et une exigence de sécurité. Elle n'apparaît pas dans le diagramme. C'est aussi ce que demande l'enseignant.

## 4. Acteurs

- **Un acteur est un rôle externe** au système : un humain, un matériel ou un autre système [UML §16.3.1]. La base de données, un module interne ou « le système » ne sont pas des acteurs [L3, p. 63 ; C, p. 59].
- **Acteur principal** : celui qui déclenche l'interaction pour atteindre son objectif [C, ch. 2]. Les principaux se placent à gauche.
- **Acteur de support** : un système externe qui rend un service au système, par exemple un service d'IA ou un calendrier externe [C, ch. 2]. Ils se placent à droite.
- **Déclencheurs temporels** : il faut vérifier s'il existe des événements déclenchés par le temps à la frontière du système [Cd]. Trois modélisations sont possibles [Fi] :
  1. un acteur *Temps* principal ;
  2. un acteur *Temps* secondaire ;
  3. aucun acteur, avec le déclencheur écrit dans le texte.

  **Choix pour StudyNova** : un acteur *Temps* principal pour la replanification d'une séance manquée.

## 5. `«include»` et `«extend»` : rarement, et pour de bonnes raisons

- **Sémantique UML** [UML §16.3.3, §16.3.5 ; Au, §2-3-2] :
  - `«include»` désigne un comportement **obligatoire**, toujours exécuté. La flèche va du cas de base vers le cas inclus.
  - `«extend»` désigne un comportement **optionnel**, soumis à une condition, à un point d'extension. La flèche va de l'extension vers le cas de base, qui doit rester complet sans elle.
- **Quand les utiliser.** On extrait une sous-fonction seulement si elle est **réutilisée** par plusieurs cas, ou si elle est la précondition de plusieurs cas [L3, p. 89 ; L2b, p. 62]. Fowler conseille un seul niveau d'inclusion, et d'ignorer `extend` [FwI].
- **Anti-pattern.** Découper un cas en petits sous-cas avec beaucoup d'`include`/`extend` est une erreur classique de débutant [G, n° 5 ; Au, §2-3-2-b ; He].

**Choix pour StudyNova.** Aucun `include` ni `extend` dans le diagramme. Les variantes sont écrites dans les **extensions** des fiches, ce qui est le format prévu par Cockburn.

## 6. Nommage

- **Verbe à l'infinitif suivi d'un complément**, du point de vue de l'acteur [Au, §2-5-2]. Exemple : « Retirer de l'argent », pas « Distribuer des billets ».
- **Le nom exprime la valeur obtenue**, à la voix active [P ; C, UC 7]. Il faut éviter les verbes vides : *traiter*, *effectuer*, *faire* [A].
- **Les opérations CRUD sont regroupées** dans un seul cas « Gérer X » plutôt qu'éclatées en créer / modifier / supprimer [L3 ; L2b, p. 67 ; J, p. 21].

## 7. Anti-patterns à éviter

| Anti-pattern | Symptôme | Source |
|---|---|---|
| Décomposition fonctionnelle | un acteur au centre d'un cercle de petits cas, en « chariots en cercle » | [B] ; [Au, §2-5-2] |
| Cas = écran ou menu | « Consulter la page résultats », « Cliquer sur générer » | [B] ; [G] ; [L3, style essentiel] |
| Cas = mécanisme | « Se connecter », « Saisir un identifiant » | [L2b, p. 65 et 68] ; [C, p. 58] |
| Cas = étape | « Valider une séance », « Enregistrer les réponses » | [L3, p. 88, test de taille] |
| Cas = action interne | « Calculer les priorités », « Analyser le document » : aucun acteur n'a cet objectif | [L3, p. 63, boîte noire] |
| Abus d'include/extend | arbres de sous-cas | [G] ; [FwI] ; [He] |
| CRUD éclaté | Créer / Modifier / Supprimer une matière | [L3] ; [L2b, p. 67] |

## 8. Gabarit de fiche (« fully dressed », Cockburn)

[C, UC 7, p. 68] : **Nom** (l'objectif) · **Contexte** · **Portée** · **Niveau** · **Acteur principal** · **Acteurs de support** · **Parties prenantes et intérêts** · **Précondition** · **Garanties minimales** (ce qui est protégé même en cas d'échec) · **Garanties en cas de succès** · **Déclencheur** · **Scénario nominal** (3 à 9 étapes, « boîte noire » : ni écran, ni base de données) · **Extensions** (variantes et erreurs, numérotées sur l'étape concernée : 2a, 2b…).

Pour les cas secondaires, un format **abrégé** (« casual ») suffit : un ou deux paragraphes [C ; L3].

## 9. Check-list de validation d'un cas

Un cas d'utilisation est valide s'il vérifie chacune de ces conditions :

- [ ] Il exprime l'**objectif d'un acteur externe**, pas un mécanisme, un écran ou un traitement interne.
- [ ] Il passe le **Boss Test** et le **test de la pause café** : une personne, une séance, un résultat utile.
- [ ] Son **scénario nominal** fait **3 à 10 étapes** et laisse les données dans un état cohérent.
- [ ] Son **nom** est un verbe à l'infinitif suivi d'un complément, et exprime la valeur obtenue.
- [ ] L'**authentification** est en précondition, pas dans le cas.
- [ ] Les **variantes et erreurs** sont dans les extensions, pas dans des sous-cas.
- [ ] Il protège les **intérêts de toutes les parties prenantes** (confidentialité, historique non écrasé…).
- [ ] Les opérations **CRUD** sont regroupées.

## Sources lues

| Réf. | Source | Lien |
|---|---|---|
| C | A. Cockburn, *Writing Effective Use Cases*, brouillon n° 3 (2000) | https://kurzy.kpi.fei.tuke.sk/zsi/resources/CockburnBookDraft.pdf |
| Cd | A. Cockburn, *Writing Effective Use Cases*, brouillon (Duke) | https://courses.cs.duke.edu/compsci308/spring23/readings/cockburn_use_cases.pdf |
| Cp | A. Cockburn, *Writing Effective Use Cases*, Addison-Wesley 2001, pages d'échantillon | https://ptgmedia.pearsoncmg.com/images/9780201702255/samplepages/0201702258.pdf |
| L3 | C. Larman, *Applying UML and Patterns*, 3ᵉ éd., ch. 6 | https://www.craiglarman.com/wiki/downloads/applying_uml/larman-ch6-applying-evolutionary-use-cases.pdf |
| L2 | C. Larman, *Applying UML and Patterns*, 2ᵉ éd., ch. 5-6 | https://sites.cs.ucsb.edu/~mikec/cs48/project/RequirementsLarman.pdf |
| L2b | C. Larman, 2ᵉ éd., ch. 6 | https://courses.cs.duke.edu/cps108/spring04/readings/usecaseslarman.pdf |
| J | I. Jacobson, I. Spence, K. Bittner, *Use-Case 2.0*, 2011 | https://static1.squarespace.com/static/50c9c50fe4b0a97682fac903/t/53e5dbf2e4b0b053add87200/1407572978732/Use-Case%2B2_0_Jan11.pdf |
| Bi | K. Bittner, I. Spence, *Use Case Modeling*, 2002, ch. 6 | https://ptgmedia.pearsoncmg.com/images/0201709139/samplechapter/bittnerch06.pdf |
| B | K. Bittner, « Why Use Cases Are Not "Functions" », *Rational Edge*, 2000 | https://www.utm.mx/~caff/poo2/Why%20Use%20Cases%20Are%20Not%20Functions.pdf |
| G | E. Gottesdiener, « Top Ten Ways Project Teams Misuse Use Cases », *Rational Edge*, 2002 | https://people.inf.elte.hu/molnarba/Informaciorendszerek_ELTE/Use_case/TopTenWaysJul02.pdf |
| P | L. Probasco, « What Makes a Good Use-Case Name? », *Rational Edge*, 2001 | https://people.inf.elte.hu/molnarba/Informaciorendszerek_ELTE/Use_case/WhatMakesaGoodUseCaseNameMar01.pdf |
| UML | OMG, *UML 2.0 Superstructure*, ch. 16 Use Cases (copie de l'Université d'Ottawa) | https://www.site.uottawa.ca/~tcl/gradtheses/mnojoumian/ThesisFiles/FinalSpec/UML/16.3.6.html |
| FwI | M. Fowler, « Include And Extend », 2003 | https://martinfowler.com/bliki/IncludeAndExtend.html |
| FwU | M. Fowler, « Use Case », 2004 | https://www.martinfowler.com/bliki/UseCase.html |
| Au | L. Audibert, *UML 2*, ch. « Diagramme de cas d'utilisation » | https://laurent-audibert.developpez.com/Cours-UML/?page=diagramme-cas-utilisation |
| Fi | G. Finance, « Use case actor: system timer », UMLChannel, 2012 | https://umlchannel.com/en/uml/item/24-use-case-actor-system-timer |
| A | S. Ambler, *The Elements of UML 2.0 Style*, ch. Use Case Diagrams (extrait) | https://www.cambridge.org/core/books/elements-of-uml-20-style/uml-usecase-diagrams/AFE1429CCB3B3B83DAD1247D1C700850 |
| He | K. Henney, « The pros and cons of use case diagrams » | https://www.techtarget.com/it-infrastructure/news/1273406/The-pros-and-cons-of-use-case-diagrams |

**Non vérifié** (sources inaccessibles ou non lues) :
- le texte final de la spécification UML 2.5.1 (§18.1) ;
- *UML Distilled* (Fowler) ;
- le chapitre 10 de Bittner & Spence ;
- les règles d'Ambler sur agilemodeling.com ;
- Lilly (1999) et Kulak & Guiney.
