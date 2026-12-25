# Implementation Plan — `template-python`

> This plan uses the state of the art in [docs/STATE_OF_THE_ART.md](docs/STATE_OF_THE_ART.md), the *harness engineering* base (`template-base`), and the conventions of `template-ansible` and `nix-template`.

## 1. Goal and Inheritance Contract (3 Layers — for example, future `template-django-python`)

`template-python` is a strict Copier template for **modern Python (3.13 / 3.14)** projects (`package`, `cli`, or `app`). It also works from day one as a parent base for future specialized templates (`template-django-python`, `template-fastapi-python`, `template-ml-python`):

- **Inherits from `template-base`**: Copier overlays it without submodules and with **zero file conflicts**.
- **Supports clean child inheritance**: A future `template-django-python` overlays its own files. It never overwrites `flake.nix`, `scripts/verify-python.sh`, `.agents/stack-python.md`, or parent policies.

| Layer | Copier Answers File | Role |
|---|---|---|
| 1. `template-base` | `.copier-answers.yml` | Generic harness (AGENTS, hooks, worktrees, `verify.sh`) |
| 2. `template-python` | `.copier-answers.python.yml` | Nix+`uv` base, `ruff`, `ty`/`pyrefly` + `mypy`, `deptry`, `import-linter`, `pytest` + `Hypothesis` |
| 3. `template-django-python` | `.copier-answers.django-python.yml` | Django dependencies (`uv add`), `ruff.toml` (`extend`), `nix/parts/20-django.nix`, `verify.d/` hooks, `policy/django.rego` |

### Dedicated Inheritance Mechanisms (Validated for Django and FastAPI)
1. **Modular Nix `flake-parts` (`nix/parts/`)**: `flake.nix` automatically loads `nix/parts/*.nix`. It loads `00-harness.nix` and `10-python.nix`, then `20-django.nix` can add `postgresql`, `redis`, `DJANGO_SETTINGS_MODULE`, and similar items.
2. **Ruff override without overwrites**: `template-python` puts its Ruff configuration in `[tool.ruff]` inside `pyproject.toml`. A child template (`template-django-python`) adds a `ruff.toml` file with `extend = "pyproject.toml"` and `[lint] extend-select = ["DJ"]`. Ruff reads `ruff.toml` first and keeps all parent rules.
3. **Type-checker override**: This template natively supports `pyrefly` (which supports `extends = "pyproject.toml"` in `pyrefly.toml`) and `ty` (Astral 1.x). It pairs them with `mypy --strict`, which supports `django-stubs` and `pydantic` plugins for child templates.
4. **Clean child dependencies with `uv`**: `pyproject.toml` defines structured PEP 735 groups (`[dependency-groups]`: `lint`, `test`, `deep`, `dev`). A child template adds packages through `_tasks` (`uv add django ...`) with no template conflict on `pyproject.toml`.
5. **Additive check hooks and policies**: Child templates add check scripts in `scripts/verify.d/{lint,unit,security,deep}/*.sh` and policies in `policy/*.rego` or `policy/semgrep-*.yml`.
6. **Conflict-free agent and ignore rules**: `.agents/stack-python.md` coexists with `.agents/stack-django.md`. `.gitignore.d/10-python.ignore` syncs into `.git/info/exclude`.
7. **`include_starter_code` option (`bool`, default `true`)**: An application child (`template-django-python`) applies `template-python` with `include_starter_code=false`. This prevents file conflicts in `src/` and `tests/`.

## 2. Copier Variables (`copier.yml`)

- `_subdirectory: template`
- `_templates_suffix: .jinja`
- `_answers_file: .copier-answers.python.yml`
- `project_type`: `package` | `cli` | `app` (default `package`)
- `project_name`: `str` matching `^[a-z][a-z0-9_-]*$`
- `package_name`: `str` matching `^[a-z][a-z0-9_]*$` (module name under `src/`)
- `project_description`: `str`
- `author`: `str` (default `Pythonpoison48`)
- `license`: `str` (default `MIT`)
- `default_branch`: `str` (default `main`)
- `python_version`: `"3.13"` | `"3.14"` (default `"3.13"`)
- `type_checker`: `ty` | `pyrefly` (default `ty`)
- `min_coverage`: `int` (default `90`)
- `include_starter_code`: `bool` (default `true`)
- `ci_provider`: `both` | `github` | `gitlab` | `none` (default `both`)
- `binary_cache`: `cachix` | `attic` | `harmonia` | `niks3` | `none` (default `cachix`)

## 3. Repository and Generated File Tree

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
    ├── src/{{ package_name }}/                   (if include_starter_code)
    │   ├── __init__.py.jinja
    │   ├── py.typed
    │   ├── core.py.jinja
    │   └── cli.py.jinja                          (if project_type == cli)
    ├── tests/                                    (if include_starter_code)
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
    ├── .github/                                  (if ci_provider in [github, both])
    │   ├── zizmor.yml
    │   ├── actions/setup-nix-python/action.yml.jinja
    │   └── workflows/{ci,lint,unit,security,deep}-python.yml.jinja
    └── .gitlab-ci.yml + .gitlab/ci/python-*.yml  (if ci_provider in [gitlab, both])
```

## 4. Quality Gate Layers (`./scripts/verify-python.sh`)

All gates follow the **silent on success** rule and set `NIX_ABORT_ON_WARN=true`.

1. **`--lint`** (fast, < 10 s):
   - Nix/Shell/YAML/CI base: `nix fmt -- --fail-on-change` (which runs `ruff-format`, `taplo`, `nixfmt --strict`, and `shfmt`), `statix`, `deadnix --fail`, `check-nixf.sh`, `flake-checker`, `shellcheck --severity=style`, `yamllint -s`, `betterleaks dir . --redact`, `gitlab-ci` schema, `actionlint`, and `zizmor --persona=pedantic`.
   - Python static checks: `uv lock --check`, `ruff check .` (`select = ["ALL"]` with minimal documented exclusions), primary type checker (`ty check` or `pyrefly check`), `uv run mypy` (`--strict`), `deptry .`, `vulture src --min-confidence 80`, `uv run lint-imports` (`import-linter`), and `uv run complexipy src --max-complexity-allowed 15`.
   - Hooks in `scripts/verify.d/lint/*.sh`.
2. **`--unit`**:
   - `uv run pytest` with `pytest-cov` (`--cov-branch --cov-fail-under={{ min_coverage }}`, `core = "sysmon"`), `pytest-randomly`, `pytest-timeout`, `pytest-beartype` (`--beartype-packages={{ package_name }}`), and the fast `Hypothesis` profile.
   - Hooks in `scripts/verify.d/unit/*.sh`.
3. **`--security`**:
   - `ruff check --select S --output-format sarif -o ruff-security.sarif .` (Bandit security rules).
   - `semgrep` on all `policy/semgrep-*.yml` files (shell injection, `eval`/`exec`, `pickle`, `yaml.load`, `verify=False`, raw SQL).
   - `conftest test --policy policy pyproject.toml` (checks `pyproject.toml` compliance, PEP 735 groups, `requires-python`, and no forbidden disabled rules).
   - `trivy fs` on `uv.lock`: creates a CycloneDX SBOM (`sbom-python.cdx.json`) and scans for CVEs and secrets (`--severity HIGH,CRITICAL --exit-code 1` + SARIF).
   - `pip-audit --locked` (or an audit of locked dependencies).
   - Hooks in `scripts/verify.d/security/*.sh`.
4. **`--deep`** (intensive PBT, mutation testing, symbolic execution):
   - `Hypothesis` with the `ci` profile (`HYPOTHESIS_PROFILE=ci uv run pytest tests/test_properties.py`).
   - `uv run crosshair check src/{{ package_name }}` (SMT/Z3 symbolic check on contracts and postconditions).
   - `uv run mutmut run` (if active and installed, on core modules).
   - Hooks in `scripts/verify.d/deep/*.sh`.
5. **`--all`**: Runs `--lint`, `--unit`, `--security`, and `--deep`.

## 5. Verified Nix Packages (`nixos-unstable`) and `uv`

- `00-harness.nix`: Shared base (18 verified tools).
- `10-python.nix`: `python313` (or `python314`), `uv`, `ruff`, `ty`, `pyrefly`, `deptry`, `pip-audit`, `python3Packages.vulture`, plus `UV_PYTHON`, `UV_PYTHON_DOWNLOADS=never`, and `UV_LINK_MODE=copy`.
- `uv` groups (`[dependency-groups]` in `pyproject.toml`):
  - `lint`: `mypy`, `import-linter`, `complexipy`
  - `test`: `pytest`, `pytest-cov`, `pytest-randomly`, `pytest-xdist`, `pytest-timeout`, `pytest-mock`, `beartype`, `pytest-beartype`, `hypothesis`, `syrupy`
  - `deep`: `crosshair-tool`, `icontract`, `mutmut`
  - `dev`: `{include-group = "lint"}`, `{include-group = "test"}`
- `treefmt`: `programs.nixfmt` (`strict = true`), `programs.shfmt`, `programs.taplo`, `programs.ruff-format`.

## 6. Test and Validation Plan (`tests/test_template.py`)

1. Render `package` (`type_checker=ty`, `python_version=3.13`, `ci_provider=both`).
2. Render `cli` (`type_checker=pyrefly`, `python_version=3.14`, `ci_provider=none`).
3. Render `app` with `include_starter_code=false`.
4. **Two-layer overlay test**: Overlay `template-base` and `template-python` with zero conflicts.
5. **Three-layer inheritance test (simulated `template-django-python`)**: Add `ruff.toml` (`extend = "pyproject.toml"` and `extend-select = ["DJ"]`), `nix/parts/20-django.nix`, `scripts/verify.d/lint/50-django.sh`, `policy/django.rego`, `policy/semgrep-django.yml`, `.agents/stack-django.md`, and `.gitignore.d/20-django.ignore`. Then run full checks: `nix flake update`, `uv lock`, `uv sync --frozen`, `nix flake check`, and `./scripts/verify-python.sh` with `--lint`, `--unit`, `--security`, and `--deep`.
