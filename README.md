# template-python

Strict, reproducible, and inheritable Copier template for modern **Python 3.13 / 3.14** projects (`package`, `cli`, or `app`). Designed to overlay cleanly on top of `template-base` with zero file conflicts and to act as a composable parent layer for framework-specific child templates (`template-django-python`, `template-fastapi-python`, `template-ml-python`).

## 3-Layer Zero-Conflict Architecture

| Layer | Answers File | Ownership |
| :--- | :--- | :--- |
| 1. `template-base` | `.copier-answers.yml` | Generic harness (`AGENTS.md`, `.gitignore`, `.githooks/`, `lefthook.yml`, `scripts/verify.sh`, worktrees) |
| 2. `template-python` | `.copier-answers.python.yml` | Modular Nix + `uv`, `pyproject.toml`, `ruff`, `ty`/`pyrefly` + `mypy`, `deptry`, `import-linter`, `pytest` + `Hypothesis`, OPA/Semgrep/Trivy |
| 3. Child template (e.g. `template-django-python`) | `.copier-answers.django-python.yml` | `ruff.toml` (`extend = "pyproject.toml"`), `nix/parts/20-*.nix`, `scripts/verify.d/*/*.sh`, `policy/*.rego`, `policy/semgrep-*.yml`, `.agents/stack-*.md`, `.gitignore.d/20-*.ignore` |

### Inheritability Mechanisms

- **Auto-discovered `flake-parts` modules (`nix/parts/*.nix`)**: `00-harness.nix` defines composable `perSystem.harness.{mkShell,packages,nativeBuildInputs,buildInputs,env,shellHook,hardeningDisable}` options; `10-python.nix` contributes the Python toolchain; child layers drop `20-*.nix` without touching `flake.nix`.
- **Idempotent ignore fragments (`.gitignore.d/*.ignore`)**: synced into `.git/info/exclude` inside the `00-harness.nix` shell hook so layers never fight over `.gitignore`.
- **Zero-conflict Ruff and type-checker overrides**: base rules live in `[tool.ruff]` inside `pyproject.toml`; child templates add `ruff.toml` with `extend = "pyproject.toml"` (and `pyrefly.toml` with `extends = "pyproject.toml"` when using Pyrefly).
- **Additive verification hooks (`scripts/verify.d/{lint,unit,security,deep}/*.sh`)** and **additive policies (`policy/*.rego`, `policy/semgrep-*.yml`)**.
- **`include_starter_code: false`**: allows child framework templates to omit `src/` and `tests/` starter modules cleanly.

## Quality Gates (`./scripts/verify-python.sh`)

All gates enforce silent-on-success (`PASS`/`FAIL`) output and `NIX_ABORT_ON_WARN=true`.

1. **`--lint`**: `treefmt` (`nixfmt --strict`, `shfmt`, `taplo`, `ruff-format`), `statix`, `deadnix --fail`, `nixf-tidy`, `flake-checker`, `shellcheck --severity=style`, `yamllint -s`, `betterleaks dir`, `gitlab-ci` schema, `actionlint`, `zizmor --persona=pedantic`, `uv lock --check`, `ruff check`, `ty` or `pyrefly`, `mypy --strict`, `deptry`, `vulture`, `lint-imports`, `complexipy`, plus `scripts/verify.d/lint/*.sh`.
2. **`--unit`**: `pytest` with branch coverage (`core = "sysmon"`, `--cov-fail-under`), `pytest-randomly`, `pytest-timeout`, `pytest-beartype`, fast Hypothesis profile, plus `scripts/verify.d/unit/*.sh`.
3. **`--security`**: `ruff --select S` (SARIF), `semgrep` over all `policy/semgrep-*.yml`, `conftest` over all `policy/*.rego`, `trivy fs` CycloneDX SBOM + CVE/secret scan (SARIF), `uv audit --locked`, plus `scripts/verify.d/security/*.sh`.
4. **`--deep`**: Hypothesis `ci` profile, `crosshair check`, `mutmut` (when configured), plus `scripts/verify.d/deep/*.sh`.
5. **`--all`**: runs `--lint`, `--unit`, `--security`, and `--deep` in order.

## Usage with `template-base`

```bash
# 1. Apply the base agent harness
copier copy gh:to-be-continuous/template-base ./my-project \
  -d lint_command="./scripts/verify-python.sh --lint" \
  -d test_command="./scripts/verify-python.sh --unit"

# 2. Overlay template-python (zero file conflicts)
copier copy gh:to-be-continuous/template-python ./my-project

# 3. Initialize Git, lockfiles, and hooks
cd ./my-project
git init && git add .
nix flake update
nix develop --command uv lock
nix develop --command uv sync --frozen
nix develop --command lefthook install

# 4. Run quality gates
nix develop --command ./scripts/verify-python.sh --lint
nix develop --command ./scripts/verify-python.sh --unit
nix develop --command ./scripts/verify-python.sh --security
nix develop --command ./scripts/verify-python.sh --deep
```

## Independent Layer Updates

```bash
copier update -a .copier-answers.yml
copier update -a .copier-answers.python.yml
```
