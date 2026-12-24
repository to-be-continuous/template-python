# État de l'art Python (2025–2026) — Conception d'un gabarit Copier héritable orienté Harness Engineering (`template-python`)

> **Portée** : Applications, bibliothèques et utilitaires CLI en Python moderne (**3.12, 3.13 et 3.14**).
> **Objectif** : Concevoir un gabarit Copier strict, reproductible (Nix + `uv`) et héritable (`template-python`), superposé à `template-base` et destiné à servir de socle aux gabarits spécialisés (`template-django-python`, `template-fastapi-python`, `template-ml-python`).
> **Date de référence** : Décembre 2026.

---

## 1. Synthèse exécutive

L'écosystème d'outillage Python a connu entre 2025 et fin 2026 sa transformation la plus profonde depuis l'adoption de `pyproject.toml`. Trois mutations structurelles redéfinissent l'état de l'art :

1. **La « Rust-ification » complète de la chaîne d'outils.** Astral (`uv` v0.14, `ruff` v0.17, `ty` 1.0 sorti le 1er décembre 2026) et Meta (`Pyrefly` 1.5+, v1.0 en mai 2026) remplacent des outils historiquement lents, fragmentés et écrits en Python ou Node.js. L'analyse des dépendances (`deptry`), le contrôle de complexité cognitive (`complexipy`), la détection de code mort (`skylos`) et l'analyse architecturale (`tach`) suivent le même mouvement. Résultat : une boucle de rétroaction locale inférieure à la seconde, décisive pour les agents IA autonomes.
2. **La standardisation du packaging et du typage moderne.** Le standard **PEP 735** (`[dependency-groups]`), la stabilisation du backend de construction **`uv_build`** (mi-2025), la disposition **`src/` layout**, la syntaxe générique **PEP 695** (Python 3.12+) et l'évaluation différée native des annotations **PEP 649** + `annotationlib` (Python 3.14) éliminent l'essentiel de la dette historique autour de `setup.py`, `requirements.txt` et `from __future__ import annotations`.
3. **Le basculement du paysage des vérificateurs de types et du SAST libre.** Fin 2026, **`basedpyright` est entré en mode maintenance** (plus de nouvelles fonctionnalités ni de fusions depuis Pyright amont). À l'inverse, **`ty` 1.0**, **`Pyrefly` 1.5+** (100 % de conformité à la suite officielle de typage Python) et **`mypy` 2.5** (parallélisme `--num-workers`, PEP 728, commentaires `# mypy: ignore[code]`) forment le nouveau triptyque de référence. En sécurité SAST, **`Opengrep`** (fork LGPL-2.1 communautaire de Semgrep en OCaml pur) et **`Betterleaks`** (successeur de Gitleaks basé sur l'efficacité des jetons BPE) répondent aux restrictions de licences et aux faux positifs des outils historiques.

### Maturité par discipline en 2026

| Discipline | Niveau de maturité (2026) | Outils dominants | Impact pour `template-python` |
| :--- | :--- | :--- | :--- |
| **Packaging, reproductibilité et formatage** | **Très élevé** | `uv` + `uv_build`, Nix + `treefmt-nix`, `ruff format`, `taplo` | Socle déterministe : Nix fige l'interpréteur et les binaires natifs ; `uv.lock` fige le graphe PyPI (`UV_PYTHON_DOWNLOADS=never`). |
| **Linting et typage statique strict** | **Très élevé** | `ruff check` (`ALL`), `ty 1.0`, `Pyrefly 1.5+`, `mypy 2.5 --strict` | Double filet : vitesse Rust + SARIF natif (`ty` / `Pyrefly`) et conformité plugins (`mypy 2.5`). |
| **Architecture, dépendances et dette** | **Élevé** | `deptry`, `import-linter`, `skylos`, `complexipy` | Prévient la dérive architecturale générée par les LLM (imports transverses, code mort, fonctions sur-imbriquées). |
| **Sécurité SAST, secrets et supply chain** | **Élevé** | `ruff` (`S`), `Opengrep`, `Trivy`, `uv audit`, `Betterleaks`, `Conftest` | Couverture complète sans dépendance SaaS propriétaire, avec sortie SARIF unifiée. |
| **Tests unitaires et typage à l'exécution** | **Très élevé** | `pytest` 9, `pytest-cov` (`sysmon`), `pytest-randomly`, `pytest-beartype` | Exécution parallèle rapide, indépendance d'ordre garantie et validation de types en $\mathcal{O}(1)$ durant les tests. |
| **PBT, fuzzing et mutation testing** | **Moyen-élevé** | `Hypothesis`, `mutmut` v3+, `Atheris` 3.1+, `Schemathesis` | Réservés au palier `--deep` pour vérifier la robustesse logique et la qualité réelle des assertions. |
| **Vérification formelle et contrats** | **Émergent / ciblé** | `CrossHair`, `icontract`, `deal`, `Pysa` (sur Pyrefly), `Nagini` | Fort levier sur la logique critique pure (`CrossHair` + `icontract`) et l'analyse de teinte web (`Pysa` dans les gabarits enfants). |

### Modèle Nix + `uv` retenu (aligné sur l'architecture `template-ansible`)

Le modèle hybride **Nix + `uv`** sépare strictement les responsabilités :

- **Nix (`flake.nix` + `flake-parts`)** fournit l'interpréteur Python exact (`pkgs.python313` ou `pkgs.python314`), les bibliothèques système C/C++ (`stdenv.cc.cc.lib`, `zlib`, `openssl`, `libffi`), les binaires statiques non-Python (`uv`, `ruff`, `ty`, `pyrefly`, `trivy`, `betterleaks`, `opengrep`, `conftest`, `taplo`) et le formateur unifié (`treefmt-nix`).
- **`uv`** gère l'environnement virtuel local (`.venv`), la résolution multiplateforme dans `uv.lock` et les groupes PEP 735. Les variables `UV_PYTHON_DOWNLOADS=never` et `UV_PYTHON="${pkgs.python3}/bin/python"` garantissent que `uv` ne télécharge aucun interpréteur hors du store Nix.
- Pour les déploiements Nix purs ou les images OCI hermétiques, `uv2nix` permet de convertir directement `uv.lock` en dérivations Nix sans rompre le flux quotidien `uv`.

---

## 2. Taxonomie détaillée (8 catégories)

### Catégorie 1 — Packaging, gestion des dépendances, reproductibilité Nix+`uv` et formatage

#### Standardisation moderne : `src/` layout, PEP 735 et `uv_build`

En 2026, tout nouveau projet Python professionnel applique trois conventions strictes :

1. **Disposition `src/<package>/` (`src/` layout).** Cette structure empêche Python d'importer accidentellement le code source brut au lieu du paquet installé lors des tests. Elle garantit que le paquet distribué reflète exactement le comportement testé.
2. **Groupes de dépendances PEP 735 (`[dependency-groups]`).** Standardisé fin 2024 et adopté nativement par `uv`, `pip` et `deptry`, le bloc `[dependency-groups]` sépare les dépendances de développement (`dev`, `lint`, `test`, `security`, `deep`) des dépendances de production (`[project.dependencies]`) et des extras publiés (`[project.optional-dependencies]`). Les groupes PEP 735 ne sont jamais embarqués dans les roues (`.whl`) ni dans les distributions sources (`.tar.gz`).
3. **Backend `uv_build` (ou `hatchling`).** Stabilisé à la mi-2025, `uv_build` (`requires = ["uv_build>=0.9.15"]`) offre des constructions de roues pures Python rapides, déterministes et cohérentes avec `src/` layout sans configuration redondante. `hatchling` reste le choix alternatif lorsque le projet exige des hooks de build personnalisés ou un versionnement dynamique Git (`hatch-vcs`).

#### Verrouillage et hygiène `uv` (`v0.14.0`)

- **`uv sync --locked`** en CI et dans les scripts de vérification : échoue immédiatement si `uv.lock` diverge de `pyproject.toml`.
- **`uv sync --frozen`** dans le `shellHook` Nix ou `.envrc` : synchronise `.venv` instantanément sans vérifier le réseau ni recalculer le graphe.
- **`UV_PYTHON_DOWNLOADS=never`** + **`UV_PYTHON=${pkgs.python3}/bin/python`** : impose l'interpréteur du store Nix. Évitez `UV_NO_MANAGED_PYTHON=1` seul si vous souhaitez conserver le choix explicite de l'interpréteur via `UV_PYTHON`.
- **`NIX_LD` et `NIX_LD_LIBRARY_PATH`** : indispensables sur NixOS pour exécuter sans friction les roues binaires précompilées (NumPy, cryptography, psycopg, PyTorch) installées par `uv`.

#### Formatage unifié : `ruff format`, `taplo` et `treefmt-nix`

- **`ruff format`** remplace totalement `black` et `isort` (combiné aux règles `I` de `ruff check`). Il assure une parité quasi complète avec Black à une vitesse 30× supérieure.
- **`taplo`** formate et valide les fichiers TOML (`pyproject.toml`, `ruff.toml`, `copier.yml` hors TOML).
- **`treefmt-nix`** orchestre `ruff-format`, `ruff-check` (tri des imports), `taplo`, `nixfmt` et `shfmt` derrière une seule commande (`nix fmt` / `treefmt --fail-on-change`), identique entre `template-base`, `template-python` et les gabarits enfants.

#### Extensibilité pour `template-django-python`

Un gabarit enfant comme `template-django-python` ne doit jamais écraser le `pyproject.toml` du parent par substitution textuelle fragile. Deux mécanismes propres coexistent :
1. **Exécution de `uv add` via les `_tasks` Copier** : le gabarit enfant appelle `uv add django ...` et `uv add --group test pytest-django ...`, qui modifient `pyproject.toml` de façon syntaxiquement sûre et régénèrent `uv.lock`.
2. **Fichiers satellites à priorité supérieure** : `ruff.toml` (avec `extend = "pyproject.toml"`) et `pyrefly.toml` (avec `extends = "pyproject.toml"`) permettent d'ajouter des règles spécifiques au framework sans toucher au bloc de base du parent.

---

### Catégorie 2 — Linting sémantique et typage statique strict

#### Linting sémantique : `ruff check` (`v0.17.8`)

`ruff` consolide plus de 800 règles issues de Flake8, isort, pyupgrade (`UP`), bugbear (`B`), flake8-bandit (`S`), flake8-pytest-style (`PT`), pylint (`PL`), pydocstyle (`D`), refurb (`FURB`), flake8-django (`DJ`), flake8-async (`ASYNC`) et flake8-type-checking (`TC`).

- **Stratégie recommandée : `select = ["ALL"]` avec une liste d'exclusions minimale et documentée.** Cette approche garantit l'activation automatique des nouvelles règles et évite les oublis silencieux.
- **Exclusions obligatoires avec `ruff format`** : `COM812`, `COM819`, `ISC001`, `W191`, `E111`, `E114`, `E117`, `D206`, `D300`, `Q000`–`Q004`, ainsi que le choix d'une convention docstring cohérente (`D203` et `D213` ignorées au profit de `D211` et `D212`, alignées sur Google style).
- **Correction automatique et CI** : `ruff check --fix` corrige automatiquement une majorité des règles (`I`, `UP`, `FURB`, `RUF`). En CI, `ruff check --output-format sarif --output-file reports/ruff.sarif` alimente nativement GitHub Code Scanning et GitLab SAST.

#### Paysage 2026 des vérificateurs de types statiques

L'année 2026 marque un tournant historique dans le typage statique Python :

| Outil | Moteur & Version (fin 2026) | Statut & Maturité | Sortie SARIF | Héritage de config | Support Django / Frameworks |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Astral `ty`** | Rust — **`1.0`** (1er déc. 2026) | Production, intégré à la suite Astral (`uv` + `ruff` + `ty`), présent dans Nixpkgs (`pkgs.ty`) | **Natif** (`--output-format sarif`) | `ty.toml` remplace `[tool.ty]` sans `extend` (en déc. 2026) | Support intégré natif (Django, Pydantic, pytest, attrs) + stubs |
| **Meta `Pyrefly`** | Rust — **`1.5+`** (v1.0 mai 2026) | Production massive (Meta, Google en remplacement de Pytype, PyTorch/NumPy/Pandas), `pkgs.pyrefly` | **Natif** (`--output-format sarif`) | **Natif** (`extends = "pyproject.toml"` dans `pyrefly.toml`) | Modélisation native intégrée (Django ORM, Pydantic, tenseurs) |
| **`mypy`** | Python / mypyc — **`2.5.x`** (v2.0 mai 2026, v2.5 déc. 2026) | Très mature ; parallélisme `--num-workers` (×5), PEP 728, `# mypy: ignore[code]` | Via adaptateur (`--output=json` → SARIF) | Limité (`mypy.ini` / `--config-file`) | Référence absolue pour les plugins AST (`django-stubs`, SQLAlchemy) |
| **`basedpyright`** | TypeScript / Node — `1.40.x` | **Mode maintenance fin 2026** (aucune nouvelle fonctionnalité, plus de fusions depuis Pyright) | Via adaptateur (`--outputjson` → SARIF) | **Natif** (`extends` dans `pyrightconfig.json`) | Stubs uniquement (`django-stubs`), sans plugins |

#### Recommandation pour `template-python` : stratégie double-moteur

Ne basez plus un gabarit 2026 neuf sur `basedpyright` en raison de son passage en mode maintenance. Adoptez une **architecture duale complémentaire** :

1. **Vérificateur primaire (porte rapide `--lint`, LSP et SARIF natif) : Astral `ty 1.0`** (ou **`Pyrefly 1.5+`** en option explicite).
   - **`ty 1.0`** offre une cohérence parfaite avec `uv` et `ruff`, une sortie SARIF native, des lignes de base incrémentales (`--update-baseline`) et une vitesse instantanée pour les agents IA.
   - **`Pyrefly 1.5+`** constitue l'alternative supérieure (et le choix privilégié pour les grands monorepos, `template-ml-python` ou les projets exploitant `Pysa`) grâce à sa conformité de 100 % à la suite officielle de typage et à son mot-clé **`extends = "pyproject.toml"`** dans `pyrefly.toml`.
2. **Vérificateur secondaire strict (porte `--lint` complète ou `--security` / CI) : `mypy 2.5 --strict --num-workers=auto`.**
   - `mypy 2.5` apporte la conformité historique de référence, le support PEP 728 (closed `TypedDict`), les plugins de métaprogrammation (`django-stubs` dans `template-django-python`) et les commentaires ciblés `# mypy: ignore[code]` qui permettent une coexistence propre avec `ty` ou `Pyrefly`.

#### Évolution Python 3.12 → 3.14 sur les annotations

- **PEP 695 (Python 3.12+)** : imposez la syntaxe générique moderne (`def first[T](items: Sequence[T]) -> T:`, `type UserId = int`) au lieu de `TypeVar` et `TypeAlias`.
- **PEP 649 & PEP 749 (Python 3.14+)** : l'évaluation différée des annotations par descripteur (`__annotate__`) et le module `annotationlib` rendent `from __future__ import annotations` inutile sur les cibles `>=3.14`. Pour les bibliothèques ciblant 3.12–3.13, conservez la règle Ruff `FA100` avec prudence sur les modèles inspectés au runtime (Pydantic, FastAPI).

---

### Catégorie 3 — Analyse statique avancée, architecture, dépendances et code mort

Les agents IA introduisent fréquemment des dépendances fantômes, des imports croisés qui brisent l'architecture en couches, des fonctions mortes après refactorisation et des blocs imbriqués excessivement complexes.

#### Hygiène des dépendances : `deptry`

- **Rôle** : détecte les dépendances manquantes (`DEP001`), inutilisées (`DEP002`), transitives importées directement (`DEP003`) et de développement importées en production (`DEP004`).
- **Statut 2026** : cœur Rust, support natif de PEP 735 (`[dependency-groups]`), présent dans Nixpkgs (`pkgs.deptry`).
- **Verdict** : **Obligatoire** dans la porte `--lint`.

#### Frontières architecturales : `import-linter` vs `tach`

- **`import-linter`** (Python pur, mature, maintenu activement) : déclare des contrats architecturaux directement dans `pyproject.toml` (`layers`, `independence`, `forbidden`, `acyclic_siblings`). Idéal pour imposer une Architecture Propre (Clean Architecture) ou l'isolation entre applications Django (`orders` ne peut pas importer `customers.models`).
- **`tach`** (`tach-org/tach`, anciennement `gauge-sh/tach`, cœur Rust) : impose des frontières strictes par paquet (`package.yml` + `tach.yml`) avec vérification d'interface publique (`strict: true`, seuls les symboles exportés par `__init__.py` sont importables) et visualisation de graphe (`tach show`). *Attention* : l'activité amont de `tach` a connu des fluctuations ayant donné lieu à des forks communautaires (`dtach`).
- **Verdict** : **`import-linter` par défaut** dans `template-python` pour sa stabilité, sa disponibilité Nixpkgs et sa configuration centralisée. Proposez `tach` / `dtach` en option pour les grands monolithes modulaires nécessitant une encapsulation stricte d'API publique.

#### Détection de code mort : `skylos` vs `vulture`

- **`vulture`** (AST Python classique) : léger et disponible partout, mais génère de nombreux faux positifs sur les décorateurs, fixtures `pytest`, modèles Pydantic, routes FastAPI et modèles/admin Django, obligeant à maintenir un `vulture_whitelist.py`.
- **`skylos`** (cœur Rust + CLI Python) : construit un graphe de références inter-modules, attribue un score de confiance et comprend nativement les motifs de FastAPI, Pydantic, Flask, Click et `pytest`. Il offre en plus un mode différentiel PR (`skylos . --diff origin/main`).
- **Verdict** : **`skylos`** (installé via groupe `lint` dans `uv`) comme détecteur principal de code mort ; `vulture` en repli minimaliste si une dépendance pure Nixpkgs est exigée.

#### Complexité cognitive et cyclomatique : `complexipy` vs `radon` / `xenon`

- **Complexité cyclomatique (McCabe)** : déjà couverte nativement et gratuitement par **Ruff (`C901`)**. `radon` et `xenon` deviennent redondants sauf besoin spécifique d'Indice de Maintenabilité (MI).
- **Complexité cognitive (`complexipy`)** : outil Rust mesurant la charge mentale humaine (pénalisation de l'imbrication `for`/`if`/`try`). Extrêmement efficace pour forcer les LLM à extraire des fonctions courtes et lisibles.
- **Verdict** : **`ruff` (`C901`, seuil ≤ 10)** + **`complexipy`** (seuil ≤ 15) dans la porte `--lint`.

#### Modernisation et couverture de docstrings : `refurb` et `interrogate`

- **`refurb`** : ses règles idiomatiques sont portées dans **Ruff (`FURB`)** avec correction automatique. L'outil autonome n'est plus nécessaire.
- **`interrogate` vs Ruff `D`** : `pydocstyle` est officiellement déprécié au profit de **Ruff (`D`)**. Les règles `D100`–`D107` imposent 100 % de docstrings sur l'API publique (avec `per-file-ignores` sur `tests/**`). Réservez `interrogate` uniquement aux bases de code héritées qui exigent un seuil progressif (`--fail-under=80`).

---

### Catégorie 4 — Sécurité SAST, Policy-as-Code, Secrets et Supply Chain

#### SAST léger vs SAST sémantique : `ruff S`, `bandit`, `Opengrep` et `CodeQL`

1. **`ruff` règles `S` (`flake8-bandit`)** : réimplémentation Rust des contrôles Bandit (injections SQL, `subprocess` avec `shell=True`, `pickle`/`yaml.load`, crypto faible, mots de passe en dur), 20 à 25× plus rapide que Bandit. **Remplace Bandit autonome** pour le développement local et la porte `--lint`.
2. **`Opengrep` (privilégié sur Semgrep CE)** : fin 2024, Semgrep a placé ses règles officielles sous une licence restrictive et bridé certaines métadonnées SARIF (empreintes, métavariables) dans Semgrep Community Edition, qui reste par ailleurs limité à l'analyse de teinte intra-fonction. Début 2025, un consortium de sécurité a créé **`Opengrep`** (LGPL-2.1 strict, réécrit en OCaml pur dans Opengrep 2.0 sans dépendance Python CLI, disponible via `pkgs.opengrep`). Opengrep fournit un SARIF complet et une analyse de teinte inter-fonctions intra-fichier (`--taint-intrafile`, avec mode `--enable-interfile` en maturation).
3. **`CodeQL`** : référence pour l'analyse de flux de données interprocédurale inter-fichiers en Python. Gratuit pour les dépôts publics, soumis à licence GitHub Advanced Security (GHAS) pour les dépôts privés ; à déclencher en CI asynchrone plutôt qu'en local.

#### Supply Chain, vulnérabilités et SBOM : `uv audit`, `Trivy`, `pip-audit` et `cyclonedx-py`

- **`uv audit` + `UV_MALWARE_CHECK=1`** : introduit en juin 2026 (statut preview/expérimental), `uv audit` analyse directement `uv.lock` contre la base OSV et les statuts dépréciés, 4 à 10× plus vite que `pip-audit`. La garde active `[tool.uv.audit] malware-check = true` (`UV_MALWARE_CHECK=1`) bloque les paquets malveillants connus dès `uv sync` / `uv add`.
- **`Trivy`** : analyse nativement **`uv.lock`** (`trivy fs --scanners vuln`), produit des rapports **SARIF** (`--format sarif`) et génère un **SBOM CycloneDX** reproductible (`--format cyclonedx --output sbom.cdx.json uv.lock`).
- **`pip-audit` et `cyclonedx-py`** : `pip-audit` ne lit pas nativement `uv.lock` (il nécessite un export `uv export` ou l'inspection de `.venv`). Conservez `pip-audit` et `cyclonedx-py environment` uniquement comme compléments d'audit de l'environnement installé ou de conformité PyPA.

#### Détection de secrets : `Betterleaks`

Créé par l'auteur original de Gitleaks, **`Betterleaks`** (`pkgs.betterleaks`) remplace les filtres d'entropie de Shannon par un filtre **Token Efficiency (BPE)** qui porte le rappel au-delà de 98 % tout en réduisant drastiquement les faux positifs. Il lit nativement `gitleaks.toml` et génère du SARIF.

#### Policy-as-Code : `OPA / Conftest`

`Conftest` (`pkgs.conftest`) intègre un parseur **TOML** natif. Il valide directement `pyproject.toml`, les fichiers CI et les manifestes Docker contre des politiques Rego (`policy/python.rego`) : présence obligatoire de `requires-python`, backend `uv_build`, `select = ["ALL"]` dans Ruff, activation de `malware-check = true`, interdiction de désactiver globalement les règles `S`.

---

### Catégorie 5 — Tests unitaires, Mocking, Couverture et Runtime Type Checking

#### Socle `pytest` 9 haute performance

- **`pytest` (v9+)** : configuration native dans `[tool.pytest.ini_options]` avec `--strict-markers`, `--strict-config` et `filterwarnings = ["error"]` pour interdire les avertissements silencieux.
- **`pytest-cov` + `coverage.py` (`core = "sysmon"`)** : sur Python 3.12+, l'activation du moteur **`sys.monitoring`** (PEP 669) réduit jusqu'à 50 % le surcoût de couverture. Imposez toujours la couverture de branches (`--cov-branch`, `branch = true`) et un seuil strict (`--cov-fail-under=90`).
- **`pytest-randomly`** : mélange l'ordre des tests à chaque exécution (avec graine reproductible affichée en cas d'échec). Élimine les dépendances cachées entre tests et les fuites d'état global.
- **`pytest-xdist` (`-n auto`)** : parallélise les tests sur tous les cœurs CPU ; `pytest-cov` fusionne automatiquement les fichiers `.coverage.*` des workers.
- **`pytest-timeout`** : coupe tout test bloqué (ex. `--timeout=30`), indispensable pour éviter qu'un agent IA ne reste figé sur une boucle infinie ou un appel réseau non simulé.
- **`pytest-mock`** : expose la fixture `mocker`, garantissant le nettoyage automatique des mocks en fin de test.
- **`syrupy`** : standard moderne pour les tests de snapshots (JSON, structures complexes, sorties CLI).

#### Vérification de types à l'exécution pendant les tests : `beartype` vs `typeguard`

Les vérificateurs statiques ne contrôlent ni les frontières dynamiques (JSON, variables d'environnement, fixtures, ORM) ni les données désérialisées.

- **`pytest-beartype` + `beartype.claw`** : injecte un contrôle de types à l'exécution en complexité **$\mathcal{O}(1)$** (échantillonnage intelligent des grandes collections) via des hooks d'importation, **uniquement pendant `pytest`**, sans aucun décorateur dans le code métier ni pénalité en production.
- **`typeguard`** : valide récursivement **chaque élément** des collections ($\mathcal{O}(N)$). Plus lent sur les gros volumes, mais pertinent pour les modules financiers ou scientifiques critiques où une validation exhaustive s'impose.
- **Verdict** : **`pytest-beartype`** activé par défaut dans `template-python` (`pytest --beartype-packages=<pkg>`) ; `typeguard` optionnel pour les tests critiques à faible volume.

---

### Catégorie 6 — Fuzzing, Property-Based Testing (PBT), Mutation Testing et Chaos

Ces techniques ciblent les défauts que les tests par exemples rédigés par les humains (et surtout par les LLM) manquent systématiquement : cas limites numériques, encodages Unicode, transitions d'état invalides et assertions tautologiques.

- **`Hypothesis` (Python 3.12–3.14)** :
  - Exploite `sys.monitoring` sur Python 3.12+ pour le guidage de couverture.
  - **`hypothesis.extra.ghostwriter`** génère des squelettes de tests de propriétés (aller-retour `roundtrip`, idempotence, équivalence) directement depuis les signatures typées.
  - **Rule-Based Stateful Testing (`RuleBasedStateMachine`)** vérifie des séquences d'opérations sur des systèmes à état (caches, moteurs de règles, dépôts en mémoire) et réduit automatiquement (shrinking) tout contre-exemple minimal.
  - **`HypoFuzz`** prolonge les tests Hypothesis en fuzzing continu guidé par la couverture.
- **`mutmut` v3+ vs `cosmic-ray`** :
  - **`mutmut` v3+** a subi une réécriture architecturale majeure : **mutation schemata** (trampolines évitant de réécrire et recharger des fichiers sur disque par mutant), sélection intelligente des tests par fonction, cache incrémental, parallélisme par `fork` sur Linux/macOS et interface `mutmut browse`.
  - **`cosmic-ray`** souffre d'une configuration lourde et d'une maintenance sporadique.
  - **Verdict** : **`mutmut` v3+** dans la porte `--deep`, ciblé sur `src/<pkg>/` (logique métier pure).
- **`Atheris` (v3.1+)** : fuzzer Google guidé par couverture (libFuzzer), activement maintenu avec roues précompilées pour **Python 3.11 à 3.14** sur Linux/macOS. À activer dans `--deep` pour tout code exposant des parseurs, sérialiseurs ou extensions C/Cython.
- **`Schemathesis`** : bâti sur `Hypothesis`, génère des tests de propriétés et d'état à partir de schémas OpenAPI, GraphQL ou gRPC. Non inclus dans `template-python` minimal, mais conçu comme brique naturelle des gabarits enfants `template-fastapi-python` et `template-django-python` (DRF / Django Ninja).

---

### Catégorie 7 — Vérification formelle, contrats, exécution symbolique et recherche (2022–2026)

| Outil | Paradigme | Statut 2026 | Cas d'usage recommandé |
| :--- | :--- | :--- | :--- |
| **`CrossHair`** | Exécution symbolique + solveur SMT (Z3) | Actif, compatible Python 3.13/3.14, intégration native `Hypothesis` (`hypothesis-crosshair`) | Preuve automatique et découverte de contre-exemples mathématiques sur fonctions pures annotées (`crosshair check src/<pkg>/domain/`). Utilisé dans la recherche récente sur les LLM vérifiés (*SpecPylot*). |
| **`icontract`** | Design by Contract (DbC) strict (`@require`, `@ensure`, `@invariant`) | Mature, écosystème modulaire (`icontract-hypothesis`, `fastapi-icontract`) | Contrats métier riches avec héritage OOP rigoureux et diagnostics d'erreur détaillés ; couplage natif avec `CrossHair`. |
| **`deal`** | DbC tout-en-un (`@pre`, `@post`, `@pure`, `@raises`) | Actif | Code fonctionnel pur où le contrôle des effets de bord (`@deal.pure`) et des exceptions (`@deal.raises`) prime. |
| **`Pysa`** (Meta) | Analyse de teinte statique interprocédurale | En migration architecturale de Pyre (OCaml) vers **Pyrefly (Rust)** | Applications web à grande échelle (modèles Django intégrés) : détection automatisée d'injections SQL, XSS, SSRF et fuites de données. |
| **`Nagini`** (ETH Zurich) | Vérification formelle en logique de séparation (Viper) | Recherche / haute sûreté | Sous-ensemble Python 3 statiquement typé pour preuves de sûreté concurrente et d'absence de *data races* (hors périmètre standard, réservé aux composants critiques). |

**Positionnement dans `template-python`** : fournir `CrossHair` (et optionnellement `icontract`) dans le groupe PEP 735 `deep` et la porte `--deep`, afin de prouver les invariants du domaine pur sans alourdir la boucle rapide `--lint` / `--unit`. Dans `template-django-python`, activer `Pysa` (motorisé par Pyrefly) en CI sécurité.

---

### Catégorie 8 — Harness Engineering pour agents IA & Architecture héritable

#### 1. Portes de vérification silencieuses en cas de succès (`scripts/verify.sh`)

Les agents IA consomment leur fenêtre de contexte inutilement lorsqu'un script de vérification affiche des centaines de lignes de succès. Le harnais `template-python` applique le principe **« silencieux en succès, diagnostique précis en échec »** découpé en 4 paliers progressifs :

| Flag | Budget temps | Outils exécutés | Usage agent IA |
| :--- | :--- | :--- | :--- |
| `--lint` | < 3 s | `uv lock --check`, `treefmt --fail-on-change` (ou `ruff format --check` + `taplo`), `ruff check`, `ty check` (ou `pyrefly check`), `mypy --strict --num-workers=auto`, `deptry`, `complexipy`, `import-linter`, `skylos` | Après chaque édition de fichier. |
| `--unit` | < 15 s | `pytest -q -n auto --randomly-seed=last --timeout=30 --beartype-packages=<pkg> --cov=src/<pkg> --cov-branch --cov-fail-under=90` | Avant chaque commit ou fin de tâche. |
| `--security` | < 30 s | `betterleaks`, `opengrep --taint-intrafile --config policy/`, `uv audit --preview-features audit-command`, `trivy fs --scanners vuln --exit-code 1`, `conftest test -p policy/ pyproject.toml` | Avant création de PR / revue sécurité. |
| `--deep` | 1–10 min | `pytest -m slow` (profil Hypothesis `ci`, 500+ exemples), `mutmut run` (sur logique métier), `crosshair check` (sur modules de domaine), `trivy fs --format cyclonedx` (SBOM) | Pré-release, CI nocturne ou logique critique. |
| `--all` | Cumul | `--lint` + `--unit` + `--security` (et `--deep` si `--include-deep` ou CI nightly) | Validation complète avant fusion. |

#### 2. Règles `.agents/stack-python.md` contre les erreurs fréquentes des LLM

Le fichier `.agents/stack-python.md` injecte des garde-fous courts, impératifs et vérifiables qui ciblent les défauts statistiques des LLM en Python :

1. **Gestion de paquets (`uv`)** : utiliser exclusivement `uv add`, `uv remove`, `uv sync` et `uv run`. Interdire `pip install`, `uv pip install` et l'édition manuelle de `uv.lock`.
2. **Typage strict sans échappatoires** : interdire `Any` non justifié, `# type: ignore` sans code d'erreur ciblé (`# mypy: ignore[...]` / `# ty: ignore[...]`) et les dictionnaires non typés (`dict[str, Any]`) pour les données structurées ; privilégier `@dataclass(frozen=True, slots=True)`, `TypedDict(closed=True)` (PEP 728) ou Pydantic.
3. **Syntaxe Python 3.12+ moderne** : utiliser la syntaxe générique PEP 695 (`def f[T](x: T) -> T:`), les unions natives (`X | None`), `collections.abc` (`Sequence`, `Mapping`) et `pathlib.Path` au lieu de `os.path`. Ne pas ajouter `from __future__ import annotations` si `requires-python >= ">=3.14"`.
4. **Pièges classiques Python** : interdire les valeurs par défaut mutables (`def f(items: list[str] = [])`), les `except:` nus ou `except Exception: pass`, `subprocess` avec `shell=True`, l'horodatage naïf (`datetime.now()` au lieu de `datetime.now(datetime.UTC)`), et les imports relatifs hors paquet (`src/` layout impose des imports absolus).
5. **Déterminisme des tests** : aucun état global mutable partagé entre tests ; toute dépendance temporelle ou aléatoire doit être injectée (vérifié automatiquement par `pytest-randomly`).
6. **Limites structurelles** : garder la complexité cyclomatique ≤ 10 (`C901`), la complexité cognitive ≤ 15 (`complexipy`) et respecter les contrats `import-linter`.

#### 3. Architecture d'héritage profonde (`template-base` → `template-python` → `template-django-python` / `template-fastapi-python` / `template-ml-python`)

La composition de gabarits Copier échoue si un gabarit enfant doit éditer ou écraser les mêmes fichiers que son parent (`pyproject.toml`, `flake.nix`, `scripts/verify.sh`, `AGENTS.md`). L'architecture ci-dessous élimine les conflits de fusion par conception en privilégiant les **points d'extension additifs** :

```text
projet-cible/
├── .copier-answers.base.yml          # Réponses template-base
├── .copier-answers.python.yml        # Réponses template-python
├── .copier-answers.django.yml        # Réponses template-django-python (enfant)
├── flake.nix                         # Charge automatiquement nix/parts/*.nix via flake-parts
├── nix/
│   └── parts/
│       ├── 00-base.nix               # template-base (treefmt, git hooks, shell commun)
│       ├── 10-python.nix             # template-python (python3, uv, ruff, ty, opengrep...)
│       └── 20-django.nix             # Enfant : ajoute postgresql, redis, libgdal, pysa...
├── pyproject.toml                    # Propriété de template-python (dépendances enrichies via uv add)
├── ruff.toml                         # Enfant UNIQUEMENT : extend = "pyproject.toml" + règles DJ
├── pyrefly.toml                      # Enfant UNIQUEMENT (si Pyrefly) : extends = "pyproject.toml"
├── mypy.django.ini                   # Enfant UNIQUEMENT : plugins = ["mypy_django_plugin.main"]
├── policy/
│   ├── python.rego                   # Conftest charge automatiquement tous les *.rego
│   ├── django.rego                   # Enfant : vérifie DEBUG=False, SECURE_SSL_REDIRECT...
│   ├── opengrep-python.yml           # Opengrep charge automatiquement policy/*.yml
│   └── opengrep-django.yml           # Enfant : règles ORM/XSS/CSRF Django
├── scripts/
│   ├── verify.sh                     # Routeur stable (template-base)
│   └── verify.d/
│       ├── 10-python-lint.sh         # template-python (tag: lint)
│       ├── 15-django-lint.sh         # Enfant (tag: lint : manage.py check, migration-linter)
│       ├── 20-python-unit.sh         # template-python (tag: unit)
│       ├── 25-django-unit.sh         # Enfant (tag: unit : pytest-django + migrations)
│       ├── 30-python-security.sh     # template-python (tag: security)
│       ├── 35-django-security.sh     # Enfant (tag: security : check --deploy, Pysa)
│       └── 40-python-deep.sh         # template-python (tag: deep)
└── .agents/
    ├── base.md                       # template-base
    ├── stack-python.md               # template-python
    └── stack-django.md               # Enfant (spécialise sans affaiblir le parent)
```

##### Mécanismes clés d'héritabilité Copier

1. **Fichiers de réponses distincts (`_answers_file`)** : chaque couche écrit son propre fichier `.copier-answers.<layer>.yml`, autorisant des mises à jour indépendantes (`copier update -a .copier-answers.python.yml`) sans écraser les réponses Django.
2. **Héritage Ruff zéro-conflit** : dans un même répertoire, Ruff privilégie `ruff.toml` sur `pyproject.toml`. `template-python` place sa configuration dans `[tool.ruff]` de `pyproject.toml`. L'enfant dépose un `ruff.toml` qui déclare `extend = "pyproject.toml"` puis ajoute `[lint] extend-select = ["DJ"]` et ses `per-file-ignores` (`migrations/*.py`).
3. **Héritage du vérificateur de types** :
   - Avec **`Pyrefly`**, `pyrefly.toml` supporte nativement `extends = "pyproject.toml"` (zéro duplication).
   - Avec **`ty`**, `ty.toml` remplace `[tool.ty]` sans `extend` en 2026 : le gabarit enfant peut soit invoquer `ty check --config-file ty.django.toml` depuis `15-django-lint.sh`, soit déléguer les vérifications spécifiques Django ORM à `mypy --config-file mypy.django.ini` (avec `mypy_django_plugin.main`).
4. **Paramètres `copier.yml` pensés pour l'héritage** :
   - `project_type`: `package | cli | app` — adapte `[build-system]` (`uv_build` pour `package`/`cli` vs `tool.uv.package = false` pour une application déployée non distribuée sur PyPI) et `[project.scripts]` (point d'entrée CLI).
   - `include_starter_code`: `bool` (défaut `true` en usage autonome, **`false` lorsqu'un gabarit enfant superpose `template-python`**) — évite que le module exemple `src/<pkg>/core.py` du parent ne collisionne avec le squelette Django (`manage.py`, `config/settings/`) ou FastAPI (`main.py`, `routers/`).
   - `type_checker`: `ty | pyrefly` (défaut `ty`, avec `mypy` en vérificateur strict complémentaire).
   - `python_version`: `"3.13"` ou `"3.14"` (pilote `pkgs.python313`/`pkgs.python314`, `requires-python`, `target-version` Ruff et l'usage ou non de `from __future__ import annotations`).
5. **Enrichissement des dépendances sans conflit** : le gabarit enfant utilise une `_tasks` Copier idempotente (`uv add ... && uv add --group dev ...`) plutôt qu'un gabarit Jinja du `pyproject.toml`, préservant intégralement la configuration parente.

---

## 3. Matrice comparative synthétique

| Outil | Catégorie | Maturité (2026) | Auto-fix | SARIF | Nixpkgs / `uv` | Coût / Licence | Verdict `template-python` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`uv` + `uv_build`** | 1 — Packaging | Production (v0.14) | N/A | Non | `pkgs.uv` | Apache-2.0 / MIT | **Cœur (obligatoire)** |
| **`ruff` (check + format)** | 1, 2, 4 — Format / Lint / SAST | Production (v0.17) | **Oui** | **Natif** | `pkgs.ruff` | MIT | **Cœur (obligatoire)** |
| **`taplo`** | 1 — Formatage TOML | Production | **Oui** | Non | `pkgs.taplo` | MIT | **Cœur (`treefmt-nix`)** |
| **`ty` (Astral)** | 2 — Typage statique | Production (v1.0, déc. 2026) | Partiel (`--add-ignore`) | **Natif** | `pkgs.ty` / `uv` | MIT | **Cœur primaire (défaut)** |
| **`Pyrefly` (Meta)** | 2 — Typage statique | Production (v1.5+, 100 % spec) | `infer` / `suppress` | **Natif** | `pkgs.pyrefly` / `uv` | MIT | **Cœur primaire alternatif (recommandé monorepo/ML/héritage)** |
| **`mypy` 2.5** | 2 — Typage statique | Très mature (v2.5) | Non | Adaptateur JSON | `uv` / Nixpkgs | MIT | **Cœur secondaire strict & plugins (`django-stubs`)** |
| **`basedpyright`** | 2 — Typage statique | **Mode maintenance** (fin 2026) | Non | Adaptateur JSON | `pkgs.basedpyright` | MIT | **Déconseillé en neuf** |
| **`deptry`** | 3 — Dépendances | Production (Rust) | Non | Non (JSON) | `pkgs.deptry` / `uv` | MIT | **Cœur (`--lint`)** |
| **`import-linter`** | 3 — Architecture | Très mature | Non | Non | Nixpkgs / `uv` | BSD-2-Clause | **Cœur (`--lint`)** |
| **`tach` / `dtach`** | 3 — Architecture | Moyen (forks) | `tach sync` | Non | `uv` (PyPI) | MIT | **Optionnel (grands monolithes)** |
| **`skylos`** | 3 — Code mort | Actif (Rust) | Non | Oui / JSON | `uv` (PyPI) | Apache-2.0 | **Cœur (`--lint`, remplace Vulture)** |
| **`vulture`** | 3 — Code mort | Mature (bruit frameworks) | Non | Non | Nixpkgs / `uv` | MIT | **Repli uniquement** |
| **`complexipy`** | 3 — Complexité cognitive | Actif (Rust) | Non | Non (JSON) | `uv` (PyPI) | MIT | **Cœur (`--lint`)** |
| **`radon` / `xenon`** | 3 — Complexité cyclomatique | Mature | Non | Non | Nixpkgs / `uv` | MIT | **Redondant** (couvert par Ruff `C901`) |
| **`refurb`** | 3 — Idiomatique | Subsumé | N/A | Non | `uv` | GPL-3.0 | **Remplacé par Ruff `FURB`** |
| **`interrogate`** | 3 — Couverture docstrings | Stable | Non | Non | Nixpkgs / `uv` | MIT | **Optionnel** (Ruff `D` suffit en neuf) |
| **`bandit`** | 4 — SAST AST | Mature / lent | Non | Via plugin | Nixpkgs / `uv` | Apache-2.0 | **Remplacé par Ruff `S`** |
| **`Opengrep`** | 4 — SAST sémantique | Production (v2.0 OCaml) | Oui (règles `fix:`) | **Natif complet** | `pkgs.opengrep` | LGPL-2.1 | **Cœur (`--security`)** |
| **`Semgrep CE / Pro`** | 4 — SAST sémantique | Mature (licence bridée CE) | Oui | Bridé (CE) / Complet (Pro) | Nixpkgs / `uv` | LGPL-2.1 + Rules License / Payant | **Remplacé par Opengrep** (sauf licence Pro) |
| **`CodeQL`** | 4 — SAST inter-fichiers | Production | Non | **Natif** | CI GitHub | Gratuit public / GHAS privé | **Optionnel CI asynchrone** |
| **`uv audit`** | 4 — SCA vulnérabilités | Preview (juin 2026) | Non | JSON | `pkgs.uv` | Apache-2.0 / MIT | **Cœur (`--security`) + `malware-check`** |
| **`Trivy`** | 4 — SCA + SBOM | Production | Non | **Natif** | `pkgs.trivy` | Apache-2.0 | **Cœur (`--security` + SBOM CycloneDX)** |
| **`pip-audit` / `cyclonedx-py`** | 4 — SCA / SBOM venv | Mature | `--fix` (`pip-audit`) | Non (JSON/CDX) | Nixpkgs / `uv` | Apache-2.0 | **Complément environnement installé** |
| **`Betterleaks`** | 4 — Secrets | Production | Non | **Natif** | `pkgs.betterleaks` | MIT | **Cœur (`--security` + pre-commit)** |
| **`OPA / Conftest`** | 4 — Policy-as-Code | Production | Non | **Natif** | `pkgs.conftest` | Apache-2.0 | **Cœur (`--security`, parse TOML natif)** |
| **`pytest` + `cov` + `randomly` + `xdist` + `timeout` + `mock`** | 5 — Tests unitaires | Très mature | Non | JUnit XML | `uv` | MIT | **Cœur (`--unit`)** |
| **`pytest-beartype`** | 5 — Typage runtime tests | Production | Non | Non | `uv` | MIT | **Cœur (`--unit`)** |
| **`typeguard`** | 5 — Typage runtime exhaustif | Mature | Non | Non | `uv` | MIT | **Optionnel (données critiques)** |
| **`syrupy`** | 5 — Snapshots | Production | `--snapshot-update` | Non | `uv` | Apache-2.0 | **Optionnel / inclus groupe `test`** |
| **`Hypothesis`** | 6 — Property-Based Testing | Très mature | Non | Non | `uv` | MPL-2.0 | **Cœur (`--unit` léger + `--deep` intensif)** |
| **`mutmut` v3+** | 6 — Mutation testing | Production (réécriture v3) | `mutmut apply` | Non | `uv` | BSD-3-Clause | **Cœur (`--deep`, logique métier)** |
| **`cosmic-ray`** | 6 — Mutation testing | Faible maintenance | Non | Non | `uv` | MIT | **Écarté** (remplacé par `mutmut` v3) |
| **`Atheris` 3.1+** | 6 — Fuzzing libFuzzer | Actif (Py 3.11–3.14) | Non | Non | `uv` (wheels) | Apache-2.0 | **Optionnel `--deep` (parseurs / C-ext)** |
| **`Schemathesis`** | 6 — Fuzzing API | Production | Non | Non | `uv` | MIT | **Gabarits enfants (FastAPI / Django)** |
| **`CrossHair` + `icontract`** | 7 — Exécution symbolique / DbC | Actif (Py 3.13–3.14) | Non | Non | `uv` | MIT | **Cœur optionnel (`--deep`, domaine pur)** |
| **`Pysa` (sur Pyrefly)** | 7 — Analyse de teinte | En migration Rust | Non | Oui | Meta / CI | MIT | **Gabarit enfant `template-django-python`** |
| **`Nagini`** | 7 — Preuve formelle Viper | Recherche | Non | Non | Spécialisé | MPL-2.0 | **Hors socle standard** |

---

## 4. Angles morts majeurs de l'écosystème Python en 2026

Même avec la chaîne d'outils 2026 la plus stricte, six angles morts structurels persistent et doivent être compensés par le design du harnais :

1. **Frontière de sécurité dynamique et métaprogrammation.** Aucun vérificateur de types (`ty`, `Pyrefly`, `mypy`) ne garantit la sûreté absolue face à `getattr`, `setattr`, aux métaclasses, aux requêtes ORM dynamiques ou à la désérialisation JSON/YAML. Seule la combinaison **validation explicite aux frontières** (Pydantic / `cattrs`) + **`pytest-beartype`** + **tests de propriétés (`Hypothesis`)** réduit ce risque.
2. **Analyse de teinte inter-fichiers véritablement open source.** Opengrep progresse rapidement sur `--enable-interfile`, mais la couverture inter-fichiers mature reste aujourd'hui dominée par des solutions lourdes ou commerciales (`CodeQL` GHAS, `Semgrep Pro`) ou en cours de migration (`Pysa` vers Pyrefly).
3. **Transition du libre-threading (Python 3.13t / 3.14t sans GIL).** Les outils statiques standards ne détectent pas les *data races* sur les objets mutables partagés entre threads (seule la recherche comme `Nagini` l'aborde sur un sous-ensemble). Les gabarits doivent imposer l'immutabilité par défaut (`frozen=True`) et des tests de concurrence ciblés lorsque le mode sans GIL est activé.
4. **Dérive des binaires natifs sur NixOS.** Malgré `uv.lock`, les roues PyPI précompilées (`manylinux`) lient dynamiquement des bibliothèques système hors store Nix. Sans `NIX_LD` + `NIX_LD_LIBRARY_PATH` (ou `uv2nix`), un projet passant en CI Ubuntu casse localement sur NixOS.
5. **Bruit des faux positifs sur les frameworks dynamiques.** L'activation simultanée de `ruff ALL`, `skylos` et `mypy --strict` sur Django ou FastAPI sans profils d'extension dédiés pousse les développeurs et les agents IA à multiplier les `# noqa` et `# type: ignore`. D'où l'importance vitale des surcharges ciblées par gabarit enfant (`ruff.toml`, `mypy.django.ini`).
6. **Écosystème de configuration non encore unifié pour l'héritage.** Contrairement à `ruff.toml` (`extend`) et `pyrefly.toml` (`extends`), `ty.toml` (fin 2026) et `pyproject.toml` lui-même ne proposent pas d'héritage natif entre fichiers. Le gabarit parent doit donc anticiper les points d'extension (hooks `verify.d/`, `nix/parts/`, `policy/`, `uv add`) dès le premier jour.

---

## 5. Architecture de référence et snippets de configuration concrets

### 5.1 `pyproject.toml` de référence (`template-python`)

```toml
[build-system]
requires = ["uv_build>=0.9.15"]
build-backend = "uv_build"

[project]
name = "example-service"
version = "0.1.0"
description = "Strict modern Python package."
readme = "README.md"
requires-python = ">=3.13"
dependencies = []

[dependency-groups]
lint = [
  "complexipy>=4.0",
  "deptry>=0.23",
  "import-linter>=2.3",
  "mypy>=2.5",
  "skylos>=1.0",
]
test = [
  "hypothesis>=6.130",
  "pytest>=9.0",
  "pytest-beartype>=0.2",
  "pytest-cov>=6.1",
  "pytest-mock>=3.14",
  "pytest-randomly>=3.16",
  "pytest-timeout>=2.4",
  "pytest-xdist>=3.6",
  "syrupy>=4.9",
]
deep = [
  "crosshair-tool>=0.0.85",
  "icontract>=2.7",
  "mutmut>=3.2",
]
dev = [
  { include-group = "lint" },
  { include-group = "test" },
]

[tool.uv]
# Prevent accidental network fetches of standalone Python builds inside Nix.
python-downloads = "never"

[tool.uv.audit]
# Block known malicious PyPI packages during sync and add operations.
malware-check = true

[tool.ruff]
target-version = "py313"
line-length = 100
src = ["src", "tests"]

[tool.ruff.format]
docstring-code-format = true

[tool.ruff.lint]
select = ["ALL"]
ignore = [
  # Disable rules that conflict with ruff format.
  "COM812",
  "COM819",
  "D206",
  "D300",
  "E111",
  "E114",
  "E117",
  "ISC001",
  "Q000",
  "Q001",
  "Q002",
  "Q003",
  "Q004",
  "W191",
  # Keep Google docstring convention (D211 + D212).
  "D203",
  "D213",
]

[tool.ruff.lint.mccabe]
max-complexity = 10

[tool.ruff.lint.pydocstyle]
convention = "google"

[tool.ruff.lint.per-file-ignores]
"tests/**/*.py" = [
  "D",       # Skip docstring rules in tests.
  "PLR2004", # Allow literal test values.
  "S101",    # Allow assert statements in pytest.
]

[tool.ty.environment]
python-version = "3.13"

[tool.ty.rules]
# Escalate core soundness diagnostics to hard errors.
unresolved-import = "error"
unresolved-reference = "error"
invalid-argument-type = "error"
invalid-return-type = "error"

[tool.mypy]
python_version = "3.13"
strict = true
warn_unreachable = true
enable_error_code = ["ignore-without-code", "redundant-expr", "truthy-bool"]
mypy_path = ["src"]

[tool.deptry]
pep621_dev_dependency_groups = ["dev", "lint", "test", "deep"]

[tool.importlinter]
root_package = "example_service"

[[tool.importlinter.contracts]]
name = "Keep domain independent from adapters"
type = "layers"
layers = [
  "example_service.adapters",
  "example_service.application",
  "example_service.domain",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = [
  "--strict-markers",
  "--strict-config",
  "--timeout=30",
]
filterwarnings = ["error"]
markers = [
  "slow: mark long-running property or integration tests.",
]

[tool.coverage.run]
# Use Python 3.12+ sys.monitoring core for low-overhead branch coverage.
core = "sysmon"
branch = true
source = ["src/example_service"]

[tool.coverage.report]
fail_under = 90
show_missing = true
exclude_lines = [
  "pragma: no cover",
  "if TYPE_CHECKING:",
  "raise NotImplementedError",
  "@overload",
]

[tool.mutmut]
paths_to_mutate = ["src/example_service/domain"]
tests_dir = ["tests"]
```

### 5.2 Extension zéro-conflit dans un gabarit enfant (`template-django-python`)

Le gabarit enfant ajoute `ruff.toml` à la racine sans modifier `[tool.ruff]` dans `pyproject.toml` :

```toml
# ruff.toml (owned by template-django-python)
# Extend parent rules from pyproject.toml without merge conflicts.
extend = "pyproject.toml"

[lint]
extend-select = ["DJ"]

[lint.per-file-ignores]
"**/migrations/*.py" = ["ALL"]
"manage.py" = ["INP001", "PLC0415"]
```

Et, si la pile retient `Pyrefly` comme vérificateur primaire, l'enfant dépose `pyrefly.toml` :

```toml
# pyrefly.toml (owned by template-django-python)
# Inherit base Python settings and enable Django search paths.
extends = "pyproject.toml"

project-includes = ["src", "tests"]
project-excludes = ["**/migrations/**"]
```

### 5.3 Module Nix héritable (`nix/parts/10-python.nix`)

```nix
{ inputs, ... }:
{
  perSystem =
    { pkgs, lib, ... }:
    let
      python = pkgs.python313;
      nativeLibs = with pkgs; [
        stdenv.cc.cc.lib
        zlib
        openssl
        libffi
      ];
    in
    {
      # Register Python and TOML formatters in the shared treefmt-nix config.
      treefmt.programs = {
        ruff-format.enable = true;
        ruff-check.enable = true;
        taplo.enable = true;
      };

      devShells.default = pkgs.mkShell {
        packages = with pkgs; [
          python
          uv
          ruff
          ty
          betterleaks
          opengrep
          trivy
          conftest
          taplo
        ] ++ nativeLibs;

        env = {
          # Force uv to use the Nix store interpreter without external downloads.
          UV_PYTHON_DOWNLOADS = "never";
          UV_PYTHON = "${python}/bin/python";
          UV_MALWARE_CHECK = "1";
          NIX_LD = pkgs.stdenv.bintools.dynamicLinker;
          NIX_LD_LIBRARY_PATH = lib.makeLibraryPath nativeLibs;
        };

        shellHook = ''
          # Synchronize local virtualenv silently when a lockfile exists.
          if [ -f uv.lock ]; then
            uv sync --frozen --quiet
          fi
        '';
      };
    };
}
```

### 5.4 Politique Rego pour `pyproject.toml` (`policy/python.rego`)

```rego
package python.pyproject

# Require Python 3.12 or newer.
deny contains msg if {
  not input.project["requires-python"]
  msg := "pyproject.toml must declare project.requires-python."
}

# Require Ruff ALL rule selection as baseline.
deny contains msg if {
  not "ALL" in input.tool.ruff.lint.select
  msg := "tool.ruff.lint.select must include 'ALL'."
}

# Enforce active malware protection in uv.
deny contains msg if {
  not input.tool.uv.audit["malware-check"] == true
  msg := "tool.uv.audit.malware-check must be set to true."
}

# Forbid disabling the entire flake8-bandit security group.
deny contains msg if {
  some ignored in input.tool.ruff.lint.ignore
  ignored == "S"
  msg := "tool.ruff.lint.ignore must not disable the entire 'S' security rule group."
}
```

### 5.5 Hook de harnais silencieux en succès (`scripts/verify.d/10-python-lint.sh`)

```bash
#!/usr/bin/env bash
# PHASE: lint
# Run fast static checks and stay silent when all checks pass.
set -euo pipefail

run_silent() {
  local label="$1"
  shift
  local output
  if ! output="$("$@" 2>&1)"; then
    printf 'FAIL [%s]\n%s\n' "$label" "$output" >&2
    return 1
  fi
}

run_silent "uv-lock" uv lock --check
run_silent "ruff-format" ruff format --check .
run_silent "ruff-check" ruff check .
run_silent "ty-check" ty check
run_silent "mypy-strict" uv run --no-sync mypy --num-workers=auto src tests
run_silent "deptry" uv run --no-sync deptry .
run_silent "complexipy" uv run --no-sync complexipy src --max-complexity-allowed 15
run_silent "import-linter" uv run --no-sync lint-imports
run_silent "skylos" uv run --no-sync skylos src
```

### 5.6 Mapping des hooks de vérification (`scripts/verify.d/`)

| Script | Phase (`verify.sh`) | Responsabilité |
| :--- | :--- | :--- |
| `10-python-lint.sh` | `--lint` | Verrou `uv`, formatage, Ruff `ALL`, `ty`, `mypy --strict`, `deptry`, `complexipy`, `import-linter`, `skylos` |
| `20-python-unit.sh` | `--unit` | `pytest -q -n auto --beartype-packages=<pkg> --cov --cov-branch --cov-fail-under=90` (hors `-m slow`) |
| `30-python-security.sh` | `--security` | `betterleaks`, `opengrep --taint-intrafile --config policy/`, `uv audit --preview-features audit-command`, `trivy fs --scanners vuln --exit-code 1`, `conftest test -p policy/ pyproject.toml` |
| `40-python-deep.sh` | `--deep` | `pytest -m slow` (profil Hypothesis `ci`), `mutmut run`, `crosshair check`, génération SBOM `trivy fs --format cyclonedx` |
| `15/25/35-<framework>-*.sh` | Extension enfant | Surcharges propres à `template-django-python` (`manage.py check --deploy`, `pytest-django`, `Pysa`) ou `template-fastapi-python` (`Schemathesis`) sans toucher aux scripts parents |
