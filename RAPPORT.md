# Rapport de TP – CI/CD M1

Nom(s) : Boussari Sefou-Deen
Dépôt : https://github.com/deen380/Vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles de protection choisies et justification

Ruleset « proteger main », statut Active, cible : branche par défaut (`main`).

| Règle activée | Risque couvert |
|---|---|
| Restrict deletions | Suppression accidentelle ou malveillante de `main`. |
| Block force pushes | Réécriture de l'historique, donc perte de commits déjà relus. |
| Require a pull request before merging | Code arrivant sur `main` sans passer par une PR. |
| Dismiss stale pull request approvals when new commits are pushed | Commit ajouté après la revue et fusionné sous couvert de l'ancienne approbation. |
| Require review from Code Owners | Modification d'un fichier sensible (`.github/workflows/`) sans l'accord de son responsable. |
| Require conversation resolution before merging | Remarque d'un relecteur ignorée au moment de la fusion. |
| Require status checks to pass | Fusion d'un code qui ne passe pas le lint, les tests ou les contrôles de sécurité. |

Fichier `.github/CODEOWNERS` : `@deen380`, `@landry-sossa` et `@clementraoult` sur tout le dépôt, `@deen380` sur `.github/workflows/`.

### Preuve du refus de push direct

![Push direct sur main refusé (erreur GH013)](Captures/rejeter.png)

Le `git push` vers `main` est rejeté : `GH013: Repository rule violations`, « Changes must be made through a pull request ».

### Premier pipeline (étapes 8 et 10)

Workflow `CI` (`.github/workflows/ci.yml`), déclenché sur les PR et sur `main`.

- Job `lint` (`ruff check .`), puis job `test` qui en dépend (`needs: lint`).
- Python 3.12, cache pip de `actions/setup-python` (`cache: pip`).
- Rapport JUnit archivé par `actions/upload-artifact` avec `if: always()` : il est disponible même quand les tests échouent.

![Graphe du workflow : job lint, puis job test, 1 artefact](Captures/jobtest.png)

![Artefact téléchargé depuis l'exécution : rapport-tests.zip](Captures/archivage.png)

### Test cassé volontairement (étape 9)

`test_health` modifié pour attendre `"status" == "ko"`, dans la PR n°6 « changement ok en KO ».

![PR n°6 ouverte, avec le check en échec](Captures/okenkorouge.png)

![Exécution n°9 en échec : le job test se termine avec le code 1](Captures/lignedefaut.png)

- Exécution n°9 : en échec 22 secondes après son déclenchement.
- Retour au vert après `git revert` (exécution n°10).

![Après le git revert, les exécutions repassent au vert](Captures/retourauvert.png)

Pourquoi cette durée compte : l'auteur est prévenu pendant qu'il travaille encore sur le changement et corrige aussitôt, avant la revue et avant `main`.

### Difficultés rencontrées

- Les cinq premières exécutions du workflow ont échoué avant la première au vert (n°6).

  ![Historique des premières exécutions](Captures/mesinteraction.png)

- PR sur le pipeline impossible à approuver tant que `CODEOWNERS` ne désignait que l'auteur comme propriétaire de `.github/workflows/`.

## Jour 2 – Build, versionnement et déploiement continu

### Image Docker (TP 2A, étapes 1 et 2)

`Dockerfile` multi-stage sur `python:3.12-slim`, utilisateur non root (UID 10001), gunicorn sur le port 8000, `HEALTHCHECK` sur `/health`.

![Contenu du Dockerfile multi-stage](Captures/dock.png)

![Dockerfile et .dockerignore commités sur la branche feat/conteneurisation](Captures/dockerfile.png)

### Publication de l'image (TP 2A, étapes 3 et 4)

Workflow `CD` (`.github/workflows/cd.yml`), job `image`, permissions `contents: read` et `packages: write`. Image publiée sur `ghcr.io/deen380/vincitasks`.

Tag git `v1.0.0`, posé sur le commit `1fdaac4` (fusion de la PR n°13) :

![Tag git v1.0.0 sur GitHub](Captures/tag.png)

Différence entre un tag et un digest : un tag est un nom lisible que l'on peut déplacer d'une image à une autre, alors qu'un digest est l'empreinte du contenu de l'image et ne peut désigner que celle-là.

### Environnements de déploiement (TP 2B, étape 5)

Deux environnements : `recette` (1 règle de protection) et `production` (2 règles de protection, dont l'approbation par un relecteur).

![Liste des environnements : production et recette](Captures/ruletag.png)

### Jobs de déploiement et processus complet (TP 2B, étapes 6 et 7)

Le workflow `cd.yml` enchaîne `image` → `deploy-recette` → `deploy-production`, puis `release` sur un tag. Les deux déploiements utilisent l'image construite par le job `image` et lancent le test de fumée sur `/health`.

Après la recette, l'exécution s'arrête et attend l'approbation de la production :

![Déploiement production en attente d'approbation](Captures/validationcollabo.png)

Première tentative sur le tag `v1.0.0` : image construite, mais déploiement recette en échec. Corrigé ensuite, puis exécution complète sur le tag `v1.1.0` (17/12/2026) :

| Job | Résultat | Durée |
|---|---|---|
| Image (build et push) | succès | 27 s |
| Déploiement recette | succès | 11 s |
| Déploiement production | succès, après approbation | 11 s |
| Release GitHub | succès | 11 s |

### Release automatique (TP 2B, étape 8)

Le job `release` s'exécute après `deploy-production`, uniquement sur un tag `v*`, avec la permission `contents: write`. La release `v1.1.0` a été créée par le pipeline le 17/12/2026.

![Exécution du workflow CD sur le tag v1.1.0, avec le job Release GitHub](Captures/jobrelaseauto.png)

Pourquoi `v1.1.0` est un incrément mineur : le champ `priorite` est une fonctionnalité ajoutée de façon rétrocompatible (facultatif, valeur par défaut `normale`). Rien de l'API existante n'est cassé, et ce n'est pas une correction de bug.

### Workflow de retour arrière (TP 2C, étapes 9 et 10)

`.github/workflows/rollback.yml` est déclenché à la main (`workflow_dispatch`) avec une entrée `version`. Il s'exécute dans l'environnement `production`, déploie l'image demandée puis lance le test de fumée.

![Exécution manuelle du workflow Rollback production](Captures/rollback.png)

Exercice d'incident du 17/12/2026 : exécution terminée avec succès, **52 secondes** entre le déclenchement et la fin du test de fumée.

Deux idées pour réduire ce temps :

- Raccourcir l'attente d'approbation (relecteur d'astreinte prévenu immédiatement).
- Garder l'ancienne version prête sur la cible pour n'avoir qu'à rebasculer.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

### Inventaire des secrets (TP 3A, étape 1)

`gitleaks detect -v` sur tout l'historique : 2 fuites, toutes deux dans le commit `d9c011b` (import du code de départ).

| Fichier et ligne | Règle gitleaks | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:9` | `aws-access-token` | Vrai secret | Identifiant de clé d'accès au format AWS (`AKIA…`), écrit en dur dans `STORAGE_ACCESS_KEY_ID`. |
| `app/config.py:10` | `generic-api-key` | Vrai secret | Clé secrète associée, écrite en dur dans `STORAGE_SECRET_ACCESS_KEY`. |

`bandit -r app wsgi.py` : 5 alertes (2 de sévérité faible, 3 de sévérité moyenne), dont 2 alertes `B105` sur `app/config.py` (`SECRET_KEY` et `STORAGE_SECRET_ACCESS_KEY`).

Les deux outils ne trouvent pas la même chose :

- gitleaks lit le texte de tous les commits et reconnaît la **forme de la valeur** (préfixe `AKIA`, chaîne à forte entropie).
- bandit lit le **code Python actuel** et se fie au **nom de la variable** (`secret`, `password`, `token`…). Il voit `SECRET_KEY`, que gitleaks ne signale pas, mais pas `STORAGE_ACCESS_KEY_ID`.

### Procédure de remédiation (TP 3A, étape 2)

Le dépôt est public : les secrets du commit `d9c011b` sont considérés comme compromis.

**Ce qu'on fait en premier : révoquer.** Retirer le secret du code ne suffit pas, il reste dans l'historique et dans toute copie déjà faite.

Ordre des actions :

1. Révoquer la clé d'accès au stockage chez le fournisseur et en créer une nouvelle, changer `SECRET_KEY`.
2. Stocker les nouvelles valeurs hors du code : variables d'environnement et secrets GitHub.
3. Déployer avec les nouvelles valeurs et vérifier que l'application fonctionne.
4. Rechercher un usage frauduleux entre le commit et la révocation.
5. Corriger le code et empêcher la récidive : gitleaks dans le pipeline et en pre-commit, Push protection.
6. Documenter l'incident.

**Qui prévenir :** le binôme et le responsable de l'équipe, le responsable sécurité (RSSI), le fournisseur de stockage en cas d'abus, le DPO si des données personnelles ont pu être lues (notification à la CNIL sous 72 heures).

**Comment vérifier qu'il n'y a pas eu d'usage frauduleux :** journaux d'accès du stockage (adresses inconnues, lectures ou suppressions en masse), liste des clés actives, facturation, sessions de l'application anormales.

**Faut-il réécrire l'historique Git ?**

| | |
|---|---|
| Avantages | Le secret disparaît de l'historique visible, les nouveaux clones sont propres. |
| Risques | Tous les identifiants de commits changent : clones, PR ouvertes et tags (`v1.0.0`, `v1.1.0`) sont cassés. Il faut un force push, donc désactiver la règle « Block force pushes ». |
| Ce que cela ne résout pas | Le secret reste valable tant qu'il n'est pas révoqué, et les copies déjà faites (forks, clones, caches) existent toujours. |

Décision ici : révocation et rotation suffisent, l'historique n'est pas réécrit.

### Externalisation des secrets (TP 3A, étape 3)

- `app/config.py` : les valeurs en dur sont remplacées par `os.environ.get("NOM", "")`.
- `cd.yml` : le job `deploy-production` passe `SECRET_KEY` depuis le secret d'environnement (`secrets.SECRET_KEY`).

### gitleaks en CI et en pre-commit (TP 3A, étape 4)

- Workflow `.github/workflows/security.yml`, job `Secrets (gitleaks)`.
- `.gitleaksignore` : empreinte du secret révoqué du commit `d9c011b`.
- Hook pre-commit : `gitleaks` (v8.24.3) dans `.pre-commit-config.yaml`, activé avec `pre-commit install`. Un commit contenant un faux jeton `ghp_` est refusé (règle `github-pat`) :

![Commit d'un faux jeton refusé par le hook gitleaks](Captures/precommitfautjeton.png)

- Secret Protection et Push protection activés sur le dépôt :

![Secret Protection et Push protection activés](Captures/secretprotection.png)

### Durcissement des workflows (TP 3A, étape 5)

Appliqué aux quatre workflows (`ci`, `cd`, `rollback`, `security`) :

- `permissions: {}` au niveau du workflow, puis les droits minimaux job par job.
- `persist-credentials: false` sur les `actions/checkout`.
- Actions épinglées par SHA de commit, version en commentaire : `actions/checkout@11d5960a… # v4.4.0`, `actions/setup-python@a26af69b… # v5.6.0`, `aquasecurity/trivy-action@ed142fd0…`.

### Dependabot (TP 3A, étape 6)

`.github/dependabot.yml` : écosystèmes `pip`, `github-actions` et `docker`, fréquence hebdomadaire.

Dependabot a ouvert 11 PR (n°24 à 34), non fusionnées :

![Les 11 PR ouvertes par Dependabot](Captures/security.yml.png)

| Écosystème | PR | Mises à jour proposées |
|---|---|---|
| `pip` | 5 | requests 2.34.2, werkzeug 3.1.9, pytest 9.2.0, gunicorn 27.0.1, flask 3.1.3 |
| `github-actions` | 5 | gitleaks-action 3, setup-python 7.1.0, metadata-action 6, build-push-action 7, login-action 4 |
| `docker` | 1 | python 3.15-slim |

Seule la PR flask 3.1.3 a un check en échec (2 sur 3).

### Pipeline de sécurité (TP 3B, étape 7)

`security.yml` : déclencheurs `push` sur `main`, `pull_request`, `schedule` hebdomadaire et `workflow_dispatch`. Cinq jobs en parallèle. Première exécution, sur la PR n°35 :

| Job | Outil | Bloquant | Résultat |
|---|---|---|---|
| `Secrets (gitleaks)` | gitleaks | oui | succès |
| `SAST (Semgrep)` | Semgrep | non | succès, rapport SARIF envoyé |
| `SAST (Bandit)` | Bandit | oui | échec : 3 alertes Medium |
| `SCA (pip-audit et Trivy)` | pip-audit et Trivy | oui | échec : 25 vulnérabilités dans 4 paquets |
| `Image (Trivy et SBOM)` | Trivy et SBOM CycloneDX | oui | échec : 11 vulnérabilités HIGH dans l'image |

Problèmes détectés :

| Outil | Règle ou CVE | Fichier ou paquet | Sévérité |
|---|---|---|---|
| Bandit | B104, écoute sur toutes les interfaces | `wsgi.py:6` | Medium |
| Bandit | B608, injection SQL | `app/routes.py:72` | Medium |
| Bandit | B506, `yaml.load` non sûr | `app/routes.py:80` | Medium |
| pip-audit | PYSEC-2026-2151 | flask 3.0.3 | non fournie |
| pip-audit | PYSEC-2026-1860, 2044, 2045, 2046, 2320, 3417, 4312 | werkzeug 3.0.3 | non fournie |
| pip-audit | PYSEC-2026-1471, 1472, 1475 | jinja2 3.1.4 | non fournie |
| pip-audit | PYSEC-2026-1872, 1873, 2275 | requests 2.31.0 | non fournie |
| Trivy (image) | CVE-2026-136270 | glibc | HIGH |
| Trivy (image) | CVE-2026-107494, CVE-2026-124709 | OpenSSL | HIGH |
| Trivy (image) | CVE-2026-124851 | libzstd1 | HIGH |
| Trivy (image) | CVE-2026-150246 | login.defs, passwd | HIGH |

Onglet Security › Code scanning : 17 alertes Semgrep ouvertes après cette première exécution, 14 après la fusion des corrections.

### Contrôles obligatoires (TP 3B, étape 8)

Six checks exigés par le ruleset : `lint`, `test`, `Secrets (gitleaks)`, `SAST (Bandit)`, `SCA (pip-audit et Trivy)` et `Image (Trivy et SBOM)`. Semgrep reste non bloquant.

Sur la PR n°36, tant que les checks `SCA` et `Image` sont en échec, la fusion est bloquée, même avec les corrections du code :

![PR n°36 : SCA et Image en échec, avant les étapes 10 et 11](Captures/errortrivy.png)

### Correction du code (TP 3C, étape 9)

Branche `fix/securite`, PR n°36. Tests de non-régression écrits d'abord dans `tests/test_security.py`, constatés en échec, puis code corrigé.

| Faille | Test de non-régression | Correction |
|---|---|---|
| Injection SQL dans la recherche (`app/routes.py`) | `?q=' OR '1'='1` ne renvoie aucune tâche | Requête paramétrée (`LIKE ?`) |
| `yaml.load` dans l'import (`app/routes.py`) | Un document `!!python/object/apply:os.system` est refusé (400) | `yaml.safe_load`, 400 si le YAML est invalide ou n'est pas une liste |
| Serveur de développement (`wsgi.py`) | Ni `debug=True` ni `0.0.0.0` dans `wsgi.py` | `app.run(host="127.0.0.1", port=8000)` |

Avant correction, les 3 tests échouent :

![Les trois tests de non-régression en échec avant correction](Captures/testnonregression.png)

Après correction, `12 passed` et `ruff` sans erreur :

![Corrections appliquées, 12 tests au vert](Captures/correctioncode.png)

Sur la PR n°36, le check `SAST (Bandit)` passe au vert.

### Mise à jour des dépendances (TP 3C, étape 10)

Versions choisies d'après les correctifs indiqués par pip-audit et les PR Dependabot :

| Paquet | Avant | Après |
|---|---|---|
| Flask | 3.0.3 | 3.1.3 |
| Werkzeug | 3.0.3 | 3.1.9 |
| Jinja2 | 3.1.4 | 3.1.6 |
| requests | 2.31.0 | 2.33.0 |

`gunicorn` et `PyYAML` ne changent pas. Le check `SCA (pip-audit et Trivy)` passe au vert, les tests aussi.

### Image et exception documentée (TP 3C, étape 11)

Les 11 vulnérabilités HIGH de l'image venaient de paquets Debian déjà corrigés en amont. Elles sont appliquées par une ligne ajoutée dans l'image finale du `Dockerfile` :

```dockerfile
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*
```

Le check `Image (Trivy et SBOM)` passe au vert. Aucune vulnérabilité ne reste sans correctif : `.trivyignore` contient donc une exception fictive, en commentaire, pour montrer le format :

```
# Identifiant   : CVE-2026-00000
# Justification : bibliothèque présente dans l image de base, jamais appelée par l application
# Validé par    : Clément Raoult (@clementraoult)
# Expiration    : 2027-01-17 (30 jours maximum, règle R8)
# CVE-2026-00000 exp:2027-01-17
```

PR n°36 : les huit checks au vert, approuvée par `clementraoult`, fusionnée le 18/12/2026. Le workflow `Security` passe aussi sur `main`.

### Matrice de conformité PSSI (TP 3C, étape 12)

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| R1 | gitleaks sur l'historique, hook pre-commit, Push protection | `security.yml`, job `secrets` (check requis) ; poste du développeur ; GitHub | Résultat du check sur chaque PR | Les secrets d'origine restent dans l'historique (révoqués). Le délai de révocation n'est pas mesuré par le pipeline. |
| R2 | PR obligatoire avec revue d'un code owner ; approbation de l'environnement `production` | Ruleset « proteger main » ; job `deploy-production` de `cd.yml` | Historique des PR, approbation tracée dans l'exécution | Peu de relecteurs. Le workflow Rollback passe par l'approbation, mais sans PR. |
| R3 | pip-audit, Trivy sur les fichiers et sur l'image (HIGH et CRITICAL) | `security.yml`, jobs `sca` et `image` (checks requis) | Résultat des checks, journaux des jobs | Une vulnérabilité publiée après la fusion n'est vue qu'à l'analyse hebdomadaire ou par Dependabot. |
| R4 | Bandit, bloquant à partir de la sévérité moyenne ; Semgrep en rapport | `security.yml`, jobs `bandit` (check requis) et `sast` | Résultat du check, alertes dans Security › Code scanning | Semgrep n'est pas bloquant : 14 alertes restent ouvertes dans Code scanning. |
| R5 | Analyse Trivy de l'image ; `Dockerfile` sur `python:3.12-slim` avec un utilisateur non root | `security.yml`, job `image` (check requis) | Journal du job | L'image analysée est construite dans `security.yml`, ce n'est pas celle publiée par `cd.yml`. |
| R6 | SBOM au format CycloneDX | `security.yml`, job `image` | Artefact SBOM, conservé 90 jours | Le SBOM n'est pas attaché à la release ni à l'image publiée. |
| R7 | `permissions: {}` puis droits job par job, `persist-credentials: false`, secret `SECRET_KEY` | Les quatre workflows | Fichiers des workflows versionnés | Aucun contrôle bloquant ne vérifie les permissions d'un nouveau workflow. |
| R8 | Format d'exception dans `.trivyignore` : identifiant, justification, validé par, expiration | Fichier versionné, modifié par PR | Historique git et revue de la PR | La durée de 30 jours et la validation ne sont pas vérifiées automatiquement. |
| R9 | **Non couverte** | | | Proposition : analyse dynamique (OWASP ZAP baseline) de la recette, bloquante avant la production. |
| R10 | Rétention de 90 jours fixée sur l'artefact SBOM | `security.yml`, job `image` | Artefact et journaux des exécutions | Couverte en partie : la rétention des journaux dépend du réglage du dépôt. |
