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

![Push direct sur main refusé (erreur GH013)](Captures/refuser.jpeg)

Le `git push` vers `main` est rejeté : `GH013: Repository rule violations`, « Changes must be made through a pull request ».

### Première exécution du pipeline (étape 8)

Exécution n°3 du workflow `CI`, à l'ouverture de la PR n°4, au vert.

| Mesure | Durée |
|---|---|
| Durée totale du job | 8 s |
| Étape `pip install` | 3 s |

### Test cassé volontairement (étape 9)

`test_health` modifié pour attendre `"status" == "ko"`.

![Exécutions du workflow : n°3 au vert, n°4 et n°5 en échec](Captures/okenkorouge.jpeg)

- Pipeline déclenché à 14 h 34 min 07, en échec à 14 h 34 min 22 : environ 15 secondes après le push.
- Ligne des logs qui donne la cause :

  ```
  E       AssertionError: assert 'ok' == 'ko'
  FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'
  ```

- Retour au vert après `git revert` (exécution n°6).

Pourquoi cette durée compte : l'auteur est prévenu pendant qu'il travaille encore sur le changement et corrige aussitôt, avant la revue et avant `main`.

### Workflow en deux jobs avec matrice (étape 10)

![Graphe du workflow : Lint (ruff), puis la matrice de tests, 2 artefacts](Captures/lignedefaut.png)

- Job `Lint (ruff)`, puis job de tests qui en dépend (`needs: lint`).
- Tests exécutés en matrice sur Python 3.11 et 3.12.
- Permissions limitées à `contents: read`.
- Rapport JUnit archivé par `actions/upload-artifact@v4` avec `if: always()` : 2 artefacts par exécution, un par version de Python.

![Étapes du job Tests (Python 3.11)](Captures/jobtest.png)

### Durée de `pip install` avant / après cache (étape 11)

Cache pip de `actions/setup-python` activé (`cache: pip`).

| Job | Sans cache | Premier passage | Second passage |
|---|---|---|---|
| `lint` | 6 s | 3 s | 2 s |
| `test  | 4 s | 4 s | 3 s |
| `test  | 4 s | 4 s | 3 s |

- Sans cache : exécution sur `main` après la fusion de la PR n°6.
- Premier passage (PR n°7) : « pip cache is not found », cache de 15 Mo enregistré en fin de job.
- Second passage (relance) : « Cache restored successfully » dans les trois jobs.

Gain d'environ une seconde par job. Le cache évite le téléchargement des paquets, pas leur installation, et le projet a peu de dépendances.

### Checks obligatoires et blocage d'une PR en échec (étape 12)

Trois checks exigés, et « Require branches to be up to date before merging » activé :

![MES INteractions](Captures/mesinteraction.jpeg)

 :

![PR n°9 approuvée, checks en échec, bouton Merge grisé](Captures/pr-en-echec-bloquee.jpeg)

La PR est approuvée, mais `Tests (Python 3.11)` échoue et `Tests (Python 3.12)` est annulé (`fail-fast` de la matrice) : le bouton « Merge pull request » est grisé. PR fermée sans fusion.

### Badge et annulation des exécutions obsolètes (étape 13)

- Badge `CI` ajouté en haut du `README.md`.

  ![Badge CI « passing » en haut du README](captures/badge-ci.png)

- Bloc `concurrency` (`group: ci-${{ github.ref }}`, `cancel-in-progress: true`) : un nouveau commit sur une branche annule l'exécution encore en cours sur cette branche.

### Difficultés rencontrées

- Indentation YAML perdue en copiant `ci.yml` depuis le sujet : les deux premières exécutions ont échoué en 0 s.
- `git revert HEAD` lancé deux fois : le second a annulé le premier, il a fallu un troisième revert.
- PR sur le pipeline impossible à approuver : `CODEOWNERS` ne désignait que l'auteur comme propriétaire de `.github/workflows/`. Corrigé par la PR n°5.
- Commit fait par erreur sur le `main` local, retrouvé dans la branche de fonctionnalité. Corrigé par un rebase.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
