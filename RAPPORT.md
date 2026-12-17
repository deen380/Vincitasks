# Rapport de TP – CI/CD M1

Nom(s) : Boussari sefou-Deen 
Dépôt : https://github.com/deen380/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification

Ruleset « Protection main », statut Active, cible : branche par défaut (`main`).

| Règle activée | Risque couvert |
|---|---|
| Restrict deletions | Suppression accidentelle ou malveillante de `main`. |
| Block force pushes | Réécriture de l'historique, donc perte de commits déjà relus. |
| Require a pull request before merging (1 approbation) | Code arrivant sur `main` sans avoir été vu par une deuxième personne. |
| Dismiss stale pull request approvals when new commits are pushed | Commit ajouté après la revue et fusionné sous couvert de l'ancienne approbation. |
| Require review from Code Owners | Modification d'un fichier sensible (`.github/workflows/`) sans l'accord de son responsable. |
| Require conversation resolution before merging | Remarque d'un relecteur ignorée au moment de la fusion. |
| Require status checks to pass, branche à jour exigée | Fusion d'un code qui ne passe pas le lint ou les tests. |
| Require signed commits | Commit attribué à un membre de l'équipe par quelqu'un d'autre (nom et email falsifiés). |
| Liste de contournement (bypass list) vide | Compte privilégié ou compromis qui passerait outre les règles. |

### Preuve du refus de push direct

![Push direct sur main refusé (erreur GH013)](Captures/rejeter.png)

Le `git push` vers `main` est rejeté : `GH013: Repository rule violations`, « Changes must be made through a pull request ».

### Première exécution du pipeline (étape 8)

Exécution n°3 du workflow `CI`, à l'ouverture de la PR n°4, au vert.

| Mesure | Durée |
|---|---|
| Durée totale du job | 8 s |
| Étape `pip install` | 3 s |

### Test cassé volontairement (étape 9)

`test_health` modifié pour attendre `"status" == "ko"`.

![PR « changement ok en KO » ouverte, avec le check en échec](Captures/okenkorouge.png)

![Exécution n°9 en échec : le job test se termine avec le code 1](Captures/lignedefaut.png)

- Pipeline déclenché à 14 h 34 min 07, en échec à 14 h 34 min 22 : environ 15 secondes après le push.
- Ligne des logs qui donne la cause :

  ```
  E       AssertionError: assert 'ok' == 'ko'
  FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'
  ```

- Retour au vert après `git revert` (exécution n°10).

![Après le git revert : l'exécution n°10 repasse au vert](Captures/retourauvert.png)

Pourquoi cette durée compte : l'auteur est prévenu pendant qu'il travaille encore sur le changement et corrige aussitôt, avant la revue et avant `main`.

### Workflow en deux jobs avec matrice (étape 10)

![Graphe du workflow : job lint (ruff), puis job test](Captures/jobtest.png)

- Job `Lint (ruff)`, puis job de tests qui en dépend (`needs: lint`).
- Tests exécutés en matrice sur Python 3.11 et 3.12.
- Permissions limitées à `contents: read`.
- Rapport JUnit archivé par `actions/upload-artifact@v4` avec `if: always()` : 2 artefacts par exécution, un par version de Python.

![Artefact téléchargé depuis l'exécution : rapport-tests.zip](Captures/archivage.png)

![Étapes du job Tests (Python 3.11)](Captures/workflow-etapes-test.png)

### Durée de `pip install` avant / après cache (étape 11)

Cache pip de `actions/setup-python` activé (`cache: pip`).

| Job | Sans cache | Premier passage | Second passage |
|---|---|---|---|
| `lint` | 6 s | 3 s | 2 s |
| `test (3.11)` | 4 s | 4 s | 3 s |
| `test (3.12)` | 4 s | 4 s | 3 s |

- Sans cache : exécution sur `main` après la fusion de la PR n°6.
- Premier passage (PR n°7) : « pip cache is not found », cache de 15 Mo enregistré en fin de job.
- Second passage (relance) : « Cache restored successfully » dans les trois jobs.

Gain d'environ une seconde par job. Le cache évite le téléchargement des paquets, pas leur installation, et le projet a peu de dépendances.

### Checks obligatoires et blocage d'une PR en échec (étape 12)

Trois checks exigés, et « Require branches to be up to date before merging » activé :

![Ruleset : checks obligatoires](Captures/ruleset-checks-obligatoires.jpeg)

PR n°9 (`test/pr-en-echec`), avec `test_health` cassé :

![PR n°9 approuvée, checks en échec, bouton Merge grisé](Captures/pr-en-echec-bloquee.jpeg)

La PR est approuvée, mais `Tests (Python 3.11)` échoue et `Tests (Python 3.12)` est annulé (`fail-fast` de la matrice) : le bouton « Merge pull request » est grisé. PR fermée sans fusion.

### Badge et annulation des exécutions obsolètes (étape 13)

- Badge `CI` ajouté en haut du `README.md`.

  ![Badge CI « passing » en haut du README](Captures/badge-ci.png)

- Bloc `concurrency` (`group: ci-${{ github.ref }}`, `cancel-in-progress: true`) : un nouveau commit sur une branche annule l'exécution encore en cours sur cette branche.


### Difficultés rencontrées

- Indentation YAML perdue en copiant `ci.yml` depuis le sujet : les deux premières exécutions ont échoué en 0 s.

  ![Historique des premières exécutions : n°1 et n°2 en échec (YAML invalide), n°3 à n°5 en échec, n°6 au vert](Captures/mesinteraction.png)

- `git revert HEAD` lancé deux fois : le second a annulé le premier, il a fallu un troisième revert.
- PR sur le pipeline impossible à approuver : `CODEOWNERS` ne désignait que l'auteur comme propriétaire de `.github/workflows/`. Corrigé par la PR n°5.
- Commit fait par erreur sur le `main` local, retrouvé dans la branche de fonctionnalité. Corrigé par un rebase.

## Jour 2 – Build, versionnement et déploiement continu

### Image Docker (TP 2A, étapes 1 et 2)

`Dockerfile` multi-stage sur `python:3.12-slim`, utilisateur non root (UID 10001), gunicorn sur le port 8000, `HEALTHCHECK` sur `/health`.

![Contenu du Dockerfile multi-stage](Captures/dock.png)

![Dockerfile et .dockerignore commités sur la branche feat/conteneurisation](Captures/dockerfile.png)

Test en local de `vincitasks:local` (construite avec `APP_VERSION=0.0.1-local`) :

| Vérification | Résultat |
|---|---|
| `curl /health` | `{"status":"ok","version":"0.0.1-local"}` |
| `docker exec vt id` | `uid=10001(vincitasks) gid=10001(vincitasks)` |
| État du `HEALTHCHECK` | `healthy` |

Taille des images (`docker images`) :

| Image de base | Taille |
|---|---|
| `python:3.12-slim` | 196 Mo |
| `python:3.12` | 1,64 Go |

L'image complète est environ 8 fois plus lourde : elle embarque des compilateurs et des outils système inutiles à l'exécution.

### Publication de l'image (TP 2A, étapes 3 et 4)

Workflow `CD` (`.github/workflows/cd.yml`), job `image`, permissions `contents: read` et `packages: write`. Image publiée sur `ghcr.io/clementraoult/vincitasks`.

| Déclencheur | Tags publiés | Durée du job |
|---|---|---|
| Fusion de la PR n°14 dans `main` | `sha-40b0e88` | 42 s |
| Tag git `v1.0.0` | `1.0.0`, `latest`, `sha-40b0e88` | 34 s, couches reprises du cache (`CACHED`) |

Package public sur ghcr.io, avec les trois tags de l'image :

<!-- À AJOUTER : capture de la page Packages sur ghcr.io (tags latest, 1.0.0, sha-...) -->

Tag git `v1.0.0`, posé sur le commit `40b0e88` :

![Tag git v1.0.0 sur GitHub](Captures/tag.png)

Digest de l'image `1.0.0` :

```
sha256:e789d79db3a746dc9fa6e7e4edc109b4b80053a8ac7b73a5fa446d22ed185aca
```

Différence entre un tag et un digest : un tag est un nom lisible que l'on peut déplacer d'une image à une autre, alors qu'un digest est l'empreinte du contenu de l'image et ne peut désigner que celle-là. Ici, le tag `sha-40b0e88` désignait d'abord l'image `sha256:029e698b…` construite depuis `main`, puis l'image `sha256:e789d79d…` après le push du tag `v1.0.0`.

### Environnements de déploiement (TP 2B, étape 5)

| Environnement | Règles de protection | Branches et tags autorisés |
|---|---|---|
| `recette` | aucune | `main`, `v*` |
| `production` | Required reviewers (`deen380`, `landry-sossa`), Prevent self-review activé | `main`, `v*` |

![Liste des environnements : production (2 règles de protection) et recette (1 règle)](Captures/ruletag.png)

![Configuration de l'environnement production](Captures/environnement-production.png)

Le motif de tag avait d'abord été saisi `V*` : il ne s'appliquait à aucun tag, les motifs étant sensibles à la casse. Corrigé en `v*`, il s'applique bien au tag `v1.0.0`.

### Jobs de déploiement et processus complet (TP 2B, étapes 6 et 7)

Le workflow `cd.yml` enchaîne trois jobs : `image` → `deploy-recette` → `deploy-production`. Le job `image` expose la version et la référence de l'image par digest ; les deux déploiements utilisent cette référence, puis lancent le test de fumée sur `/health`.

Exécution déclenchée par la fusion de la PR n°16 (commit `d0ab98f`) :

| Job | Résultat | Durée |
|---|---|---|
| Image (build et push) | succès | 21 s |
| Déploiement recette | succès | 14 s |
| Déploiement production | succès, après approbation | 13 s |

Après la recette, l'exécution s'arrête et attend l'approbation de la production :

![Déploiement production en attente d'approbation](Captures/validationcollabo.png)

L'exécution a été déclenchée par `clementraoult` et approuvée par `landry-sossa` (Prevent self-review). Le déploiement en production a démarré 3 min 47 s après la fin de la recette.

![Exécution terminée](Captures/cd-deploiement-termine.png)

Résumé écrit par le job `deploy-production`, et approbation enregistrée :

![Résumé du déploiement en production et approbation](Captures/cd-resume-production.png)

Image déployée : `ghcr.io/deen380/vincitasks@sha256:eaacb5f184c12a802c34b616a18827cdd6fc6e020c7fa0e909bb09606b48e037`, version `sha-d0ab98f`.

La recette et la production ont déployé le même digest.

### Release automatique (TP 2B, étape 8)

Le job `release` s'exécute après `deploy-production`, uniquement sur un tag (`if: startsWith(github.ref, 'refs/tags/v')`), avec la permission `contents: write`. Il crée la release GitHub avec `gh release create "$GITHUB_REF_NAME" --generate-notes --verify-tag`.

![Exécution du workflow CD sur le tag v1.1.0 : image, recette, production, puis job Release GitHub](Captures/jobrelaseauto.png)

<!-- À AJOUTER : capture de la page Releases avec la release v1.1.0 -->

Pourquoi `v1.1.0` est un incrément mineur : le champ `priorite` est une fonctionnalité ajoutée de façon rétrocompatible. Il est facultatif à la création (valeur par défaut `normale`), donc un client qui ne l'envoie pas fonctionne comme avant. Ce n'est pas un majeur, car rien de l'API existante n'est cassé, et ce n'est pas un correctif, car il s'agit d'une nouvelle fonctionnalité et non d'une correction de bug.

### Workflow de retour arrière (TP 2C, étape 9)

`.github/workflows/rollback.yml` est déclenché à la main (`workflow_dispatch`) avec une entrée obligatoire `version`. Il s'exécute dans l'environnement `production`, donc avec approbation. Il vérifie que l'image `ghcr.io/<depot>:<version>` existe (échec explicite sinon), la déploie avec `scripts/deploy.sh`, puis lance le test de fumée avec cette version.

![Exécution manuelle du workflow Rollback production (environnement production)](Captures/rollback.png)

### Exercice d'incident (TP 2C, étape 10)

Scénario : la 1.1.0 est déclarée défectueuse par le support, retour à la 1.0.0.

| Mesure | Valeur |
|---|---|
| Heure de la décision | 9h222 |
| Heure du test de fumée réussi | 9h 35 |
| Temps de restauration mesuré | 52s |

Deux idées pour réduire ce temps :

- Raccourcir l'attente d'approbation (relecteur d'astreinte notifié immédiatement), car c'est souvent l'étape la plus longue.
- Garder l'ancienne version prête (image déjà tirée sur la cible, déploiement bleu/vert) pour ne plus avoir qu'à rebasculer.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

### Inventaire des secrets (étape 1)

Commandes lancées à la racine du dépôt, sur la branche `securisergit` :

```bash
gitleaks git -v
gitleaks detect -v
bandit -r app wsgi.py
```

- `gitleaks git -v` et `gitleaks detect -v` (ancienne syntaxe) donnent le même résultat : 28 commits analysés, 1 alerte.
- `bandit` 1.9.4 : 111 lignes analysées, 5 alertes (2 de sévérité faible, 3 de sévérité moyenne), dont 2 alertes `B105`.

| Fichier et ligne | Règle (outil) | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:10` (commit `d9c011b`, 15/12/2026) | `generic-api-key` (gitleaks) et `B105` (bandit) | Faux positif | `STORAGE_SECRET_ACCESS_KEY = ""` : la valeur est une chaîne vide, et le champ « Secret » du rapport gitleaks est vide. Aucune clé n'est exposée. L'emplacement est cependant prévu pour en recevoir une (commentaire « TODO : sortir ces valeurs du code avant la mise en production »). |
| `app/config.py:8` | `B105` (bandit) | Faux positif | `SECRET_KEY = ""` : chaîne vide, rien n'est exposé. Même risque latent : si la vraie clé est écrite à cet endroit, elle entrera dans l'historique Git. |

La ligne 9 (`STORAGE_ACCESS_KEY_ID = ""`) n'est signalée par aucun des deux outils : la valeur est vide et son nom ne contient pas de mot sensible comme `secret`, `password` ou `token`.

### Les deux outils trouvent-ils les mêmes choses ?

Non. Seule la ligne `app/config.py:10` est signalée par les deux outils.

| | gitleaks | bandit |
|---|---|---|
| Ce qu'il analyse | Le texte de tous les commits (28), quel que soit le langage | Le code Python actuel, via son arbre syntaxique |
| Critère de détection | Motifs (expressions régulières) et entropie de la valeur | Nom de la variable (`password`, `secret`, `token`…), quelle que soit la valeur |
| Ce qu'il cherche | Des secrets, y compris ceux supprimés depuis | Des failles dans le code |
| Résultat ici | 1 alerte (`config.py:10`) | 5 alertes : 2 × `B105` (`config.py:8` et `config.py:10`) et 3 sans rapport avec les secrets |

Pourquoi cette différence :

- **Périmètre** : gitleaks lit tout l'historique et pas seulement les fichiers actuels, alors que bandit ne regarde que le code Python présent dans le dépôt.
- **Critère** : bandit signale toute chaîne affectée à une variable dont le nom paraît sensible, même vide, d'où les deux `B105`. gitleaks s'appuie sur ses règles, ici `generic-api-key`, avec leurs propres seuils : il ne retient que la ligne 10.
- **Objectif** : bandit est un outil d'analyse statique (SAST) qui cherche aussi des vulnérabilités, gitleaks ne cherche que des secrets. Les deux outils sont donc complémentaires.

Autres alertes de bandit, hors secrets (pour information) :

| Fichier et ligne | Règle | Problème |
|---|---|---|
| `wsgi.py:6` | `B104` | Écoute sur toutes les interfaces (`host="0.0.0.0"`), avec `debug=True` |
| `app/routes.py:72` | `B608` | Requête SQL construite par concaténation avec `q` : risque d'injection SQL |
| `app/routes.py:80` | `B506` | `yaml.load(..., Loader=yaml.Loader)` : peut instancier des objets arbitraires, à remplacer par `yaml.safe_load` |

### Procédure de remédiation (étape 2)

Hypothèse : les valeurs de `app/config.py` (clé secrète de l'application et clés d'accès au stockage) seraient **réelles**. Le dépôt étant public, un secret poussé est considéré comme compromis dès le push.

**Ce qu'on fait en premier : rendre le secret inutilisable.** On le révoque ; le retirer du code ne suffit pas, car il reste dans l'historique et dans toute copie déjà faite.

**Ordre des actions :**

1. **Révoquer** la clé d'accès au stockage chez le fournisseur et en créer une nouvelle ; changer `SECRET_KEY` (les sessions signées avec l'ancienne valeur deviennent invalides, c'est voulu).
2. **Stocker les nouveaux secrets hors du code** : secrets GitHub (par environnement) ou variables d'environnement, lus dans `config.py` avec `os.environ`.
3. **Déployer** avec les nouvelles valeurs, puis vérifier que l'application fonctionne.
4. **Rechercher un usage frauduleux** (voir ci-dessous), sur toute la période entre le commit du 15/12/2026 et la révocation.
5. **Corriger le code** par un nouveau commit et empêcher la récidive : `.env` dans `.gitignore`, gitleaks en pré-commit et dans la CI, secret scanning et push protection de GitHub.
6. **Documenter l'incident** : chronologie, périmètre, actions menées.

**Qui prévenir :**

- le binôme et le responsable de l'équipe, immédiatement ;
- le responsable sécurité de l'organisation ;
- le fournisseur de stockage si un abus est constaté ;
- le DPO si des données personnelles ont pu être lues : une violation de données doit être notifiée à la CNIL dans les 72 h après sa découverte lorsqu'elle présente un risque pour les personnes (RGPD, article 33).

**Comment vérifier qu'il n'y a pas eu d'usage frauduleux :**

- consulter les journaux d'accès du stockage : requêtes depuis des adresses ou des agents inconnus, lectures, écritures ou suppressions en masse ;
- contrôler les objets créés, modifiés ou supprimés, et la liste des clés actives (une clé inconnue est un signal d'alerte) ;
- surveiller la facturation et les quotas (pic de trafic anormal) ;
- examiner les connexions de l'application pour détecter des sessions forgées avec l'ancienne `SECRET_KEY` ;
- regarder les forks et les clones du dépôt public (onglet Insights).

**Faut-il réécrire l'historique Git ?**

| | |
|---|---|
| Avantages | Le secret disparaît de l'historique visible. Les nouveaux clones sont propres. Les outils de scan ne le retrouvent plus dans le dépôt. |
| Risques | Tous les identifiants de commits changent : clones, forks, PR ouvertes, tags (`v1.0.0`, `v1.1.0`) et références `sha-…` des images sont cassés. Il faut un `force push`, donc désactiver temporairement la règle « Block force pushes » du ruleset. Les commits signés sont à refaire. Toute l'équipe doit cloner à nouveau. |
| Ce que cela ne résout pas | Le secret reste valable tant qu'il n'est pas révoqué. Cela n'efface pas les copies déjà faites (forks, clones, caches, commits encore accessibles par leur hash sur GitHub) et ne dit rien sur un usage déjà fait. |

**Décision pour ce dépôt :** si les secrets étaient réels, la révocation passe avant tout et la réécriture de l'historique reste facultative, à envisager seulement si le dépôt est public et que le coût est acceptable. Ici, les valeurs sont des chaînes vides : il n'y a rien à révoquer, et on ne réécrit pas l'historique. La correction passe par un nouveau commit qui lit les valeurs dans l'environnement, avec gitleaks dans la CI pour éviter la récidive.

## Jour 4 – DAST, non-régression, performance du pipeline