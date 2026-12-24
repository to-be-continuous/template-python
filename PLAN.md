# Plan d'implémentation — `template-python`

> Basé sur l'état de l'art [docs/STATE_OF_THE_ART.md](docs/STATE_OF_THE_ART.md), sur le socle de *harness engineering* (`template-base`) et sur les conventions établies par `template-ansible` et `nix-template`.

## 1. Objectif et contrat d'héritage (3 couches — ex. futur `template-django-python`)

`template-python` est un template Copier strict pour tout projet **Python moderne (3.13 / 3.14)** (`package`, `cli`, ou `app`), conçu dès le premier jour comme socle parent de futurs templates spécialisés (`template-django-python`, `template-fastapi-python`, `template-ml-python`) :

- **Hérite de `template-base`** par superposition Copier sans submodule et avec **zéro conflit de fichiers**.
- **Est héritable sans friction** : un futur `template-django-python` superpose ses propres fichiers sans jamais écraser `flake.nix`, `scripts/verify-python.sh`, `.agents/stack-python.md` ou les politiques parentes.

| Couche | Fichier de réponses Copier | Rôle |
|---|---|---|
| 1. `template-base` | `.copier-answers.yml` | Harness générique (AGENTS, hooks, worktrees, `verify.sh`) |
| 2. `template-python` | `.copier-answers.python.yml` | Socle Nix+`uv`, `ruff`, `ty`/`pyrefly` + `mypy`, `deptry`, `import-linter`, `pytest` + `Hypothesis` |
| 3. `template-django-python` | `.copier-answers.django-python.yml` | Dépendances Django (`uv add`), `ruff.toml` (`extend`), `nix/parts/20-django.nix`, hooks `verify.d/`, `policy/django.rego` |

### Mécanismes d'héritabilité dédiés (validés pour Django/FastAPI)
1. **Nix `flake-parts` modulaire (`nix/parts/`)** : `flake.nix` charge automatiquement `nix/parts/*.nix` (`00-harness.nix`, `10-python.nix`, puis `20-django.nix` ajoutant `postgresql`, `redis`, `DJANGO_SETTINGS_MODULE`, etc.).
2. **Surcharge Ruff sans écrasement** : `template-python` place sa configuration Ruff dans `[tool.ruff]` de `pyproject.toml`. Un template enfant (`template-django-python`) dépose un `ruff.toml` contenant `extend = "pyproject.toml"` + `[lint] extend-select = ["DJ"]` (Ruff priorise `ruff.toml` tout en héritant de toutes les règles parentes).
3. **Surcharge du vérificateur de types** : support natif de `pyrefly` (supporte `extends = "pyproject.toml"` dans `pyrefly.toml`) et de `ty` (Astral 1.x), doublés de `mypy --strict` (plugins `django-stubs` / `pydantic` pour les enfants).
4. **Dépendances enfant propres via `uv`** : groupes PEP 735 structurés (`[dependency-groups]` : `lint`, `test`, `deep`, `dev`) ; un enfant ajoute ses paquets via `_tasks` (`uv add django ...`) sans conflit de template sur `pyproject.toml`.
5. **Hooks de vérification additifs (`scripts/verify.d/{lint,unit,security,deep}/*.sh`)** et **politiques extensibles (`policy/*.rego`, `policy/semgrep-*.yml`)**.
6. **Règles agent & ignore sans collision** : `.agents/stack-python.md` (coexiste avec `.agents/stack-django.md`) et `.gitignore.d/10-python.ignore` (synchronisé dans `.git/info/exclude`).
7. **Option `include_starter_code`** (`bool`, défaut `true`) : un enfant applicatif (`template-django-python`) applique `template-python` avec `include_starter_code=false` pour éviter tout conflit dans `src/` et `tests/`.

## 2. Variables Copier (`copier.yml`)

- `_subdirectory: template`
- `_templates_suffix: .jinja`
- `_answers_file: .copier-answers.python.yml`
- `project_type`: `package` | `cli` | `app` (défaut `package`)
- `project_name`: `str` validé `^[a-z][a-z0-9_-]*$`
- `package_name`: `str` validé `^[a-z][a-z0-9_]*$` (nom du module sous `src/`)
- `project_description`: `str`
- `author`: `str` (défaut `Pythonpoison48`)
- `license`: `str` (défaut `MIT`)
- `default_branch`: `str` (défaut `main`)
- `python_version`: `"3.13"` | `"3.14"` (défaut `"3.13"`)
- `type_checker`: `ty` | `pyrefly` (défaut `ty`)
- `min_coverage`: `int` (défaut `90`)
- `include_starter_code`: `bool` (défaut `true`)
- `ci_provider`: `both` | `github` | `gitlab` | `none` (défaut `both`)
- `binary_cache`: `cachix` | `attic` | `harmonia` | `niks3` | `none` (défaut `cachix`)

## 3. Arborescence du dépôt et des fichiers générés

```text
template-python/
├── copier.yml
├── LICENSE
├── PLAN.md
├── README.md
├── docs/STATE_OF_THE_ART.md
├── .gitignore
├── .github/
│   ├── workflows/test-template.yml
│   └── zizmor.yml
├── tests/test_template.py
└── template/
    ├── {{ _copier_conf.answers_file }}.jinja
    ├── .agents/stack-python.md.jinja
    ├── .envrc
    ├── .gitignore.d/10-python.ignore
    ├── .yamllint.yml
    ├── LICENSE.jinja
    ├── README.md.jinja
    ├── pyproject.toml.jinja
    ├── statix.toml
    ├── flake.nix.jinja
    ├── nix/parts/
    │   ├── 00-harness.nix
    │   └── 10-python.nix.jinja
    ├── src/{{ package_name }}/                   (si include_starter_code)
    │   ├── __init__.py.jinja
    │   ├── py.typed
    │   ├── core.py.jinja
    │   └── cli.py.jinja                          (si project_type == cli)
    ├── tests/                                    (si include_starter_code)
    │   ├── conftest.py
    │   ├── test_core.py.jinja
    │   └── test_properties.py.jinja              (Hypothesis PBT)
    ├── policy/
    │   ├── python.rego.jinja
    │   └── semgrep-python.yml
    ├── scripts/
    │   ├── check-nixf.sh
    │   ├── verify-python.sh.jinja
    │   └── verify.d/{lint,unit,security,deep}/.gitkeep
    ├── .github/                                  (si ci_provider in [github, both])
    │   ├── zizmor.yml
    │   ├── actions/setup-nix-python/action.yml.jinja
    │   └── workflows/{ci,lint,unit,security,deep}-python.yml.jinja
    └── .gitlab-ci.yml + .gitlab/ci/python-*.yml  (si ci_provider in [gitlab, both])
```

## 4. Couches de *quality gates* (`./scripts/verify-python.sh`)

Toutes les portes appliquent la règle du **succès silencieux** et `NIX_ABORT_ON_WARN=true`.

1. **`--lint`** (rapide, < 10 s) :
   - Socle Nix/Shell/YAML/CI (`nix fmt -- --fail-on-change` incluant `ruff-format`, `taplo`, `nixfmt --strict`, `shfmt`; `statix`, `deadnix --fail`, `check-nixf.sh`, `flake-checker`, `shellcheck --severity=style`, `yamllint -s`, `betterleaks dir . --redact`, `gitlab-ci` schema, `actionlint`, `zizmor --persona=pedantic`).
   - Statique Python : `uv lock --check`, `ruff check .` (`select = ["ALL"]` avec exclusions documentées minimales), type-checker primaire (`ty check` ou `pyrefly check`), `uv run mypy` (`--strict`), `deptry .`, `vulture src --min-confidence 80`, `uv run lint-imports` (`import-linter`), `uv run complexipy src --max-complexity-allowed 15`.
   - Hooks `scripts/verify.d/lint/*.sh`.
2. **`--unit`** :
   - `uv run pytest` avec `pytest-cov` (`--cov-branch --cov-fail-under={{ min_coverage }}`, `core = "sysmon"`), `pytest-randomly`, `pytest-timeout`, `pytest-beartype` (`--beartype-packages={{ package_name }}`), profil rapide `Hypothesis`.
   - Hooks `scripts/verify.d/unit/*.sh`.
3. **`--security`** :
   - `ruff check --select S --output-format sarif -o ruff-security.sarif .` (règles sécurité Bandit).
   - `semgrep` sur tous les `policy/semgrep-*.yml` (injection shell, `eval`/`exec`, `pickle`, `yaml.load`, `verify=False`, SQL brut).
   - `conftest test --policy policy pyproject.toml` (vérifie la conformité `pyproject.toml`, groupes PEP 735, `requires-python`, absence de règles désactivées interdites).
   - `trivy fs` sur `uv.lock` : génération SBOM CycloneDX (`sbom-python.cdx.json`) + scan CVE/secrets (`--severity HIGH,CRITICAL --exit-code 1` + SARIF).
   - `pip-audit --locked` (ou audit sur dépendances verrouillées).
   - Hooks `scripts/verify.d/security/*.sh`.
4. **`--deep`** (PBT poussé, mutation testing, exécution symbolique) :
   - `Hypothesis` profil `ci` (`HYPOTHESIS_PROFILE=ci uv run pytest tests/test_properties.py`).
   - `uv run crosshair check src/{{ package_name }}` (vérification symbolique SMT/Z3 sur les contrats/postconditions).
   - `uv run mutmut run` (si activé/présent, sur les modules cœur).
   - Hooks `scripts/verify.d/deep/*.sh`.
5. **`--all`** : exécute `--lint`, `--unit`, `--security`, `--deep`.

## 5. Paquets Nix vérifiés (`nixos-unstable`) + `uv`

- `00-harness.nix` : socle commun (18 outils vérifiés).
- `10-python.nix` : `python313` (ou `python314`), `uv`, `ruff`, `ty`, `pyrefly`, `deptry`, `pip-audit`, `python3Packages.vulture` + variables `UV_PYTHON`, `UV_PYTHON_DOWNLOADS=never`, `UV_LINK_MODE=copy`.
- Groupes `uv` (`[dependency-groups]` dans `pyproject.toml`) :
  - `lint` : `mypy`, `import-linter`, `complexipy`
  - `test` : `pytest`, `pytest-cov`, `pytest-randomly`, `pytest-xdist`, `pytest-timeout`, `pytest-mock`, `beartype`, `pytest-beartype`, `hypothesis`, `syrupy`
  - `deep` : `crosshair-tool`, `icontract`, `mutmut`
  - `dev` : `{include-group = "lint"}`, `{include-group = "test"}`
- `treefmt` : `programs.nixfmt` (`strict = true`), `programs.shfmt`, `programs.taplo`, `programs.ruff-format`.

## 6. Plan de tests et validation (`tests/test_template.py`)

1. Rendu `package` (`type_checker=ty`, `python_version=3.13`, `ci_provider=both`).
2. Rendu `cli` (`type_checker=pyrefly`, `python_version=3.14`, `ci_provider=none`).
3. Rendu `app` avec `include_starter_code=false`.
4. **Test de superposition 2 couches** (`template-base` + `template-python`, zéro conflit).
5. **Test d'héritage 3 couches (simulation `template-django-python`)** : ajout de `ruff.toml` (`extend = "pyproject.toml"` + `extend-select = ["DJ"]`), `nix/parts/20-django.nix`, `scripts/verify.d/lint/50-django.sh`, `policy/django.rego`, `policy/semgrep-django.yml`, `.agents/stack-django.md`, `.gitignore.d/20-django.ignore` + validation réelle `nix flake update`, `uv lock`, `uv sync --frozen`, `nix flake check`, `./scripts/verify-python.sh --lint`, `--unit`, `--security`, `--deep`.
