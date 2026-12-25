# Python State of the Art (2025–2026) — Design of an Inheritable, Harness-Engineering Copier Template (`template-python`)

> **Scope**: Applications, libraries, and CLI tools in modern Python (**3.12, 3.13, and 3.14**).
> **Goal**: Design a strict, reproducible (Nix + `uv`), and inheritable Copier template (`template-python`). It overlays `template-base` and acts as a base for specialized templates (`template-django-python`, `template-fastapi-python`, `template-ml-python`).
> **Reference date**: December 2026.

---

## 1. Executive Summary

Between 2025 and late 2026, Python tooling went through its largest change since `pyproject.toml`. Three structural shifts define the new state of the art:

1. **Full "Rust-ification" of the toolchain.** Tools from Astral (`uv` v0.14, `ruff` v0.17, `ty` 1.0 from December 1, 2026) and Meta (`Pyrefly` 1.5+, v1.0 in May 2026) replace slow Python and Node.js tools. Dependency checks (`deptry`), cognitive complexity (`complexipy`), dead-code detection (`skylos`), and architecture checks (`tach`) follow the same shift. As a result, local feedback takes less than one second. This speed is critical for autonomous AI agents.
2. **Standardized modern packaging and typing.** Several standards remove most legacy debt around `setup.py`, `requirements.txt`, and `from __future__ import annotations`. These standards include **PEP 735** (`[dependency-groups]`), the stable **`uv_build`** build backend (mid-2025), and the **`src/` layout**. They also include **PEP 695** generic syntax (Python 3.12+) and **PEP 649** native deferred annotations with `annotationlib` (Python 3.14).
3. **A new landscape for type checkers and open-source SAST.** In late 2026, **`basedpyright` entered maintenance mode** with no new features or upstream Pyright merges. Three tools now lead static typing: **`ty` 1.0**, **`Pyrefly` 1.5+**, and **`mypy` 2.5**. `Pyrefly` passes 100% of the official Python typing suite, and `mypy` adds `--num-workers` parallelism, PEP 728, and `# mypy: ignore[code]`. For SAST and secret scanning, **`Opengrep`** (community LGPL-2.1 Semgrep fork in pure OCaml) and **`Betterleaks`** (Gitleaks successor using BPE token efficiency) lead the shift. They fix the license limits and false positives of older tools.

### Maturity by Discipline in 2026

| Discipline | Maturity Level (2026) | Leading Tools | Impact on `template-python` |
| :--- | :--- | :--- | :--- |
| **Packaging, reproducibility, and formatting** | **Very high** | `uv` + `uv_build`, Nix + `treefmt-nix`, `ruff format`, `taplo` | Deterministic base: Nix pins the interpreter and native binaries; `uv.lock` pins the PyPI graph (`UV_PYTHON_DOWNLOADS=never`). |
| **Linting and strict static typing** | **Very high** | `ruff check` (`ALL`), `ty 1.0`, `Pyrefly 1.5+`, `mypy 2.5 --strict` | Dual safety net: Rust speed and native SARIF (`ty` / `Pyrefly`) plus plugin support (`mypy 2.5`). |
| **Architecture, dependencies, and tech debt** | **High** | `deptry`, `import-linter`, `skylos`, `complexipy` | Stops LLM-driven architecture drift (cross-layer imports, dead code, deeply nested functions). |
| **SAST security, secrets, and supply chain** | **High** | `ruff` (`S`), `Opengrep`, `Trivy`, `uv audit`, `Betterleaks`, `Conftest` | Full coverage with no proprietary SaaS lock-in and unified SARIF output. |
| **Unit tests and runtime type checking** | **Very high** | `pytest` 9, `pytest-cov` (`sysmon`), `pytest-randomly`, `pytest-beartype` | Fast parallel runs, order-independent tests, and $\mathcal{O}(1)$ runtime type checks during tests. |
| **PBT, fuzzing, and mutation testing** | **Medium-high** | `Hypothesis`, `mutmut` v3+, `Atheris` 3.1+, `Schemathesis` | Reserved for the `--deep` gate to check logic safety and real assertion strength. |
| **Formal verification and contracts** | **Emerging / targeted** | `CrossHair`, `icontract`, `deal`, `Pysa` (on Pyrefly), `Nagini` | High value on pure critical logic (`CrossHair` + `icontract`) and web taint analysis (`Pysa` in child templates). |

### Chosen Nix + `uv` Model (Aligned with `template-ansible`)

The hybrid **Nix + `uv`** model cleanly separates responsibilities:

- **Nix (`flake.nix` + `flake-parts`)** supplies the exact Python interpreter (`pkgs.python313` or `pkgs.python314`) and C/C++ system libraries (`stdenv.cc.cc.lib`, `zlib`, `openssl`, `libffi`). It also supplies non-Python static binaries (`uv`, `ruff`, `ty`, `pyrefly`, `trivy`, `betterleaks`, `opengrep`, `conftest`, `taplo`) and the shared formatter (`treefmt-nix`).
- **`uv`** manages the local virtual environment (`.venv`), cross-platform resolution in `uv.lock`, and PEP 735 groups. The variables `UV_PYTHON_DOWNLOADS=never` and `UV_PYTHON="${pkgs.python3}/bin/python"` make sure `uv` never downloads an interpreter outside the Nix store.
- For pure Nix deployments or hermetic OCI images, `uv2nix` converts `uv.lock` directly into Nix derivations without breaking the daily `uv` workflow.

---

## 2. Detailed Taxonomy (8 Categories)

### Category 1 — Packaging, Dependency Management, Nix+`uv` Reproducibility, and Formatting

#### Modern Standardization: `src/` Layout, PEP 735, and `uv_build`

In 2026, every new professional Python project follows three strict conventions:

1. **`src/<package>/` layout (`src/` layout).** This layout stops Python from accidentally importing raw source code instead of the installed package during tests. It makes sure the distributed package matches the tested behavior.
2. **PEP 735 dependency groups (`[dependency-groups]`).** PEP 735 became a standard in late 2024, and `uv`, `pip`, and `deptry` support it natively. It separates development dependencies (`dev`, `lint`, `test`, `security`, `deep`) from runtime dependencies (`[project.dependencies]`) and published extras (`[project.optional-dependencies]`). PEP 735 groups never enter wheels (`.whl`) or source distributions (`.tar.gz`).
3. **`uv_build` backend (or `hatchling`).** Since mid-2025, `uv_build` (`requires = ["uv_build>=0.9.15"]`) builds pure Python wheels quickly and deterministically. It works cleanly with the `src/` layout without extra configuration. Use `hatchling` instead when a project needs custom build hooks or Git-based dynamic versions (`hatch-vcs`).

#### `uv` Locking and Hygiene (`v0.14.0`)

- **`uv sync --locked`** in CI and check scripts: Fails immediately if `uv.lock` does not match `pyproject.toml`.
- **`uv sync --frozen`** in the Nix `shellHook` or `.envrc`: Syncs `.venv` immediately without network checks or graph recalculation.
- **`UV_PYTHON_DOWNLOADS=never`** + **`UV_PYTHON=${pkgs.python3}/bin/python`**: Forces the Nix store interpreter. Do not use `UV_NO_MANAGED_PYTHON=1` alone if you want explicit interpreter selection through `UV_PYTHON`.
- **`NIX_LD` and `NIX_LD_LIBRARY_PATH`**: NixOS needs these variables to run precompiled binary wheels (NumPy, cryptography, psycopg, PyTorch) installed by `uv` without errors.

#### Unified Formatting: `ruff format`, `taplo`, and `treefmt-nix`

- **`ruff format`** completely replaces `black` and `isort` (when combined with `ruff check` `I` rules). It matches Black formatting closely and runs 30× faster.
- **`taplo`** formats and validates TOML files (`pyproject.toml`, `ruff.toml`; `copier.yml` is YAML, not TOML).
- **`treefmt-nix`** runs `ruff-format`, `ruff-check` (import sorting), `taplo`, `nixfmt`, and `shfmt` behind one command (`nix fmt` / `treefmt --fail-on-change`). This command stays identical across `template-base`, `template-python`, and child templates.

#### Extensibility for `template-django-python`

A child template such as `template-django-python` must never overwrite the parent `pyproject.toml` with fragile text edits. Two clean mechanisms work together:
1. **Run `uv add` in Copier `_tasks`**: The child template runs `uv add django ...` and `uv add --group test pytest-django ...`. This updates `pyproject.toml` safely and rebuilds `uv.lock`.
2. **Higher-priority companion files**: `ruff.toml` (with `extend = "pyproject.toml"`) and `pyrefly.toml` (with `extends = "pyproject.toml"`) add framework rules without touching the parent base block.

---

### Category 2 — Semantic Linting and Strict Static Typing

#### Semantic Linting: `ruff check` (`v0.17.8`)

`ruff` combines more than 800 rules from Flake8, isort, pyupgrade (`UP`), bugbear (`B`), flake8-bandit (`S`), and flake8-pytest-style (`PT`). It also includes pylint (`PL`), pydocstyle (`D`), refurb (`FURB`), flake8-django (`DJ`), flake8-async (`ASYNC`), and flake8-type-checking (`TC`).

- **Recommended strategy: `select = ["ALL"]` with a minimal documented ignore list.** This activates new rules automatically and prevents silent gaps.
- **Required exclusions with `ruff format`**: Ignore `COM812`, `COM819`, `ISC001`, `W191`, `E111`, `E114`, `E117`, `D206`, `D300`, and `Q000`–`Q004`. Choose one docstring style: ignore `D203` and `D213`, and keep `D211` and `D212` (Google style).
- **Auto-fix and CI**: `ruff check --fix` automatically fixes most rules (`I`, `UP`, `FURB`, `RUF`). In CI, `ruff check --output-format sarif --output-file reports/ruff.sarif` feeds GitHub Code Scanning and GitLab SAST natively.

#### 2026 Static Type-Checker Landscape

2026 marks a major shift in Python static typing:

| Tool | Engine & Version (late 2026) | Status & Maturity | SARIF Output | Config Inheritance | Django / Framework Support |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Astral `ty`** | Rust — **`1.0`** (Dec 1, 2026) | Production; part of the Astral suite (`uv` + `ruff` + `ty`); in Nixpkgs (`pkgs.ty`) | **Native** (`--output-format sarif`) | `ty.toml` replaces `[tool.ty]` without `extend` (as of Dec 2026) | Built-in support (Django, Pydantic, pytest, attrs) + stubs |
| **Meta `Pyrefly`** | Rust — **`1.5+`** (v1.0 May 2026) | Large-scale production (Meta, Google replacing Pytype, PyTorch/NumPy/Pandas); `pkgs.pyrefly` | **Native** (`--output-format sarif`) | **Native** (`extends = "pyproject.toml"` in `pyrefly.toml`) | Built-in modeling (Django ORM, Pydantic, tensors) |
| **`mypy`** | Python / mypyc — **`2.5.x`** (v2.0 May 2026, v2.5 Dec 2026) | Very mature; `--num-workers` parallelism (×5), PEP 728, `# mypy: ignore[code]` | Through adapter (`--output=json` → SARIF) | Limited (`mypy.ini` / `--config-file`) | Reference standard for AST plugins (`django-stubs`, SQLAlchemy) |
| **`basedpyright`** | TypeScript / Node — `1.40.x` | **Maintenance mode in late 2026** (no new features, no upstream Pyright merges) | Through adapter (`--outputjson` → SARIF) | **Native** (`extends` in `pyrightconfig.json`) | Stubs only (`django-stubs`), no plugins |

#### Recommendation for `template-python`: Dual-Engine Strategy

Do not base a new 2026 template on `basedpyright` because it is in maintenance mode. Use a **complementary dual-engine design**:

1. **Primary checker (fast `--lint` gate, LSP, and native SARIF): Astral `ty 1.0`** (or **`Pyrefly 1.5+`** as an explicit option).
   - **`ty 1.0`** integrates cleanly with `uv` and `ruff`. It gives native SARIF output, incremental baselines (`--update-baseline`), and instant speed for AI agents.
   - **`Pyrefly 1.5+`** is the stronger option for large monorepos, `template-ml-python`, and projects using `Pysa`. It passes 100% of the official typing suite and supports **`extends = "pyproject.toml"`** in `pyrefly.toml`.
2. **Strict secondary checker (full `--lint` gate, `--security`, or CI): `mypy 2.5 --strict --num-workers=auto`.**
   - `mypy 2.5` gives reference compliance, PEP 728 support (closed `TypedDict`), and metaprogramming plugins (`django-stubs` in `template-django-python`). Its targeted `# mypy: ignore[code]` comments coexist cleanly with `ty` or `Pyrefly`.

#### Annotation Changes from Python 3.12 to 3.14

- **PEP 695 (Python 3.12+)**: Use modern generic syntax (`def first[T](items: Sequence[T]) -> T:`, `type UserId = int`) instead of `TypeVar` and `TypeAlias`.
- **PEP 649 & PEP 749 (Python 3.14+)**: Deferred descriptor evaluation (`__annotate__`) and `annotationlib` make `from __future__ import annotations` unnecessary for `>=3.14` targets. For libraries targeting 3.12–3.13, use Ruff rule `FA100` carefully on models that frameworks inspect at runtime (Pydantic, FastAPI).

---

### Category 3 — Advanced Static Analysis, Architecture, Dependencies, and Dead Code

AI agents often introduce phantom dependencies, cross-layer imports that break layered design, dead functions after refactoring, and overly nested code blocks.

#### Dependency Hygiene: `deptry`

- **Role**: Finds missing dependencies (`DEP001`), unused dependencies (`DEP002`), directly imported transitive dependencies (`DEP003`), and dev dependencies imported in production (`DEP004`).
- **2026 status**: Rust core, native PEP 735 (`[dependency-groups]`) support, available in Nixpkgs (`pkgs.deptry`).
- **Verdict**: **Required** in the `--lint` gate.

#### Architecture Boundaries: `import-linter` vs `tach`

- **`import-linter`** (pure Python, mature, actively maintained): Declares architecture contracts directly in `pyproject.toml` (`layers`, `independence`, `forbidden`, `acyclic_siblings`). It enforces Clean Architecture or isolation between Django apps (for example, `orders` cannot import `customers.models`).
- **`tach`** (`tach-org/tach`, formerly `gauge-sh/tach`, Rust core): Enforces strict per-package boundaries (`package.yml` + `tach.yml`). It checks public interfaces (`strict: true` allows imports only from `__init__.py`) and draws dependency graphs (`tach show`). *Note*: Upstream activity in `tach` fluctuated and led to community forks (`dtach`).
- **Verdict**: Use **`import-linter` by default** in `template-python` for its stability, Nixpkgs availability, and central configuration. Keep `tach` / `dtach` optional for large modular monoliths that need strict public API boundaries.

#### Dead-Code Detection: `skylos` vs `vulture`

- **`vulture`** (classic Python AST): Lightweight and widely available, but creates many false positives on decorators, `pytest` fixtures, Pydantic models, and FastAPI routes. It also struggles with Django models and admin classes, so you must keep a `vulture_whitelist.py` file.
- **`skylos`** (Rust core + Python CLI): Builds a cross-module reference graph and assigns confidence scores. It natively understands FastAPI, Pydantic, Flask, Click, and `pytest` patterns. It also supports PR diff mode (`skylos . --diff origin/main`).
- **Verdict**: Use **`skylos`** (installed through the `uv` `lint` group) as the primary dead-code finder. Keep `vulture` only as a fallback when you need a pure Nixpkgs tool.

#### Cognitive and Cyclomatic Complexity: `complexipy` vs `radon` / `xenon`

- **Cyclomatic complexity (McCabe)**: **Ruff (`C901`)** already covers this natively at zero extra cost. `radon` and `xenon` are redundant unless you specifically need the Maintainability Index (MI).
- **Cognitive complexity (`complexipy`)**: This Rust tool measures human mental load by penalizing nested `for`, `if`, and `try` blocks. It strongly pushes LLMs to split code into short, readable functions.
- **Verdict**: Run **`ruff` (`C901`, limit ≤ 10)** and **`complexipy`** (limit ≤ 15) in the `--lint` gate.

#### Modernization and Docstring Coverage: `refurb` and `interrogate`

- **`refurb`**: **Ruff (`FURB`)** now includes its idiomatic rules with auto-fix. You no longer need the standalone tool.
- **`interrogate` vs Ruff `D`**: **Ruff (`D`)** officially replaces the deprecated `pydocstyle`. Rules `D100`–`D107` check for 100% docstrings on the public API (with `per-file-ignores` on `tests/**`). Use `interrogate` only on legacy codebases that need a gradual threshold (`--fail-under=80`).

---

### Category 4 — SAST Security, Policy-as-Code, Secrets, and Supply Chain

#### Lightweight SAST vs Semantic SAST: `ruff S`, `bandit`, `Opengrep`, and `CodeQL`

1. **`ruff` `S` rules (`flake8-bandit`)**: This Rust reimplementation of Bandit checks SQL injection, `subprocess` with `shell=True`, `pickle`/`yaml.load`, weak crypto, and hardcoded passwords. It runs 20 to 25× faster than Bandit. It **replaces standalone Bandit** for local work and the `--lint` gate.
2. **`Opengrep` (preferred over Semgrep CE)**: In late 2024, Semgrep put its official rules under a restrictive license. It also limited some SARIF metadata (fingerprints, metavariables) in Semgrep Community Edition. Semgrep CE also limits taint analysis to single functions. In early 2025, a security consortium created **`Opengrep`** (strict LGPL-2.1). Opengrep 2.0 uses pure OCaml with no Python CLI dependency and is available as `pkgs.opengrep`. Opengrep gives full SARIF output and cross-function intra-file taint analysis (`--taint-intrafile`), with `--enable-interfile` maturing.
3. **`CodeQL`**: This is the reference tool for cross-file interprocedural dataflow analysis in Python. It is free for public repositories and needs a GitHub Advanced Security (GHAS) license for private repositories. Run it asynchronously in CI rather than locally.

#### Supply Chain, Vulnerabilities, and SBOM: `uv audit`, `Trivy`, `pip-audit`, and `cyclonedx-py`

- **`uv audit` + `UV_MALWARE_CHECK=1`**: Added in June 2026 (preview/experimental), `uv audit` checks `uv.lock` directly against the OSV database and deprecated statuses. It runs 4 to 10× faster than `pip-audit`. The active guard `[tool.uv.audit] malware-check = true` (`UV_MALWARE_CHECK=1`) blocks known malicious packages during `uv sync` and `uv add`.
- **`Trivy`**: Reads **`uv.lock`** natively (`trivy fs --scanners vuln`), outputs **SARIF** reports (`--format sarif`), and creates a reproducible **CycloneDX SBOM** (`--format cyclonedx --output sbom.cdx.json uv.lock`).
- **`pip-audit` and `cyclonedx-py`**: `pip-audit` does not read `uv.lock` natively; it needs a `uv export` file or a `.venv` scan. Keep `pip-audit` and `cyclonedx-py environment` only as extra checks on the installed environment or for PyPA compliance.

#### Secret Detection: `Betterleaks`

The original creator of Gitleaks built **`Betterleaks`** (`pkgs.betterleaks`). It replaces Shannon entropy filters with a **Token Efficiency (BPE)** filter that pushes recall above 98% and sharply lowers false positives. It reads `gitleaks.toml` natively and outputs SARIF.

#### Policy-as-Code: `OPA / Conftest`

`Conftest` (`pkgs.conftest`) has a native **TOML** parser. It checks `pyproject.toml`, CI files, and Docker manifests directly against Rego policies (`policy/python.rego`). These policies check for `requires-python`, the `uv_build` backend, Ruff `select = ["ALL"]`, `malware-check = true`, and no global disable of `S` rules.

---

### Category 5 — Unit Testing, Mocking, Coverage, and Runtime Type Checking

#### High-Performance `pytest` 9 Base

- **`pytest` (v9+)**: Configure it natively in `[tool.pytest.ini_options]` with `--strict-markers`, `--strict-config`, and `filterwarnings = ["error"]` to stop silent warnings.
- **`pytest-cov` + `coverage.py` (`core = "sysmon"`)**: On Python 3.12+, the **`sys.monitoring`** engine (PEP 669) cuts coverage overhead by up to 50%. Always turn on branch coverage (`--cov-branch`, `branch = true`) and set a strict minimum (`--cov-fail-under=90`).
- **`pytest-randomly`**: Shuffles test order on every run and prints a reproducible seed on failure. This catches hidden test dependencies and global state leaks.
- **`pytest-xdist` (`-n auto`)**: Runs tests in parallel across all CPU cores. `pytest-cov` merges worker `.coverage.*` files automatically.
- **`pytest-timeout`**: Stops hung tests (for example, `--timeout=30`). This stops an AI agent from hanging on an infinite loop or unmocked network call.
- **`pytest-mock`**: Gives the `mocker` fixture, which cleans up all mocks automatically when each test ends.
- **`syrupy`**: Modern standard for snapshot tests (JSON, complex structures, CLI output).

#### Runtime Type Checking During Tests: `beartype` vs `typeguard`

Static type checkers do not validate dynamic boundaries (JSON, environment variables, fixtures, ORM queries) or deserialized data.

- **`pytest-beartype` + `beartype.claw`**: Injects **$\mathcal{O}(1)$** runtime type checks (smart sampling on large collections) through import hooks. It runs **only during `pytest`**, with no decorators in business code and zero production overhead.
- **`typeguard`**: Checks **every element** in collections recursively ($\mathcal{O}(N)$). It is slower on large datasets, but useful for critical financial or scientific modules that need full validation.
- **Verdict**: Turn on **`pytest-beartype`** by default in `template-python` (`pytest --beartype-packages=<pkg>`). Keep `typeguard` optional for critical low-volume tests.

---

### Category 6 — Fuzzing, Property-Based Testing (PBT), Mutation Testing, and Chaos

These methods find bugs that human and LLM example-based tests routinely miss: numeric edge cases, Unicode encodings, invalid state transitions, and tautological assertions.

- **`Hypothesis` (Python 3.12–3.14)**:
  - Uses `sys.monitoring` on Python 3.12+ for coverage guidance.
  - **`hypothesis.extra.ghostwriter`** generates property test skeletons (`roundtrip`, idempotence, equivalence) directly from typed signatures.
  - **Rule-Based Stateful Testing (`RuleBasedStateMachine`)** tests operation sequences on stateful systems (caches, rule engines, in-memory stores). It automatically shrinks failures to a minimal counterexample.
  - **`HypoFuzz`** extends Hypothesis tests into continuous coverage-guided fuzzing.
- **`mutmut` v3+ vs `cosmic-ray`**:
  - **`mutmut` v3+** introduced a major architecture rewrite. It uses **mutation schemata** (trampolines that avoid rewriting and reloading disk files per mutant). It also adds smart per-function test selection, incremental caching, `fork`-based parallelism on Linux/macOS, and the `mutmut browse` UI.
  - **`cosmic-ray`** needs heavy configuration and gets sporadic maintenance.
  - **Verdict**: Run **`mutmut` v3+** in the `--deep` gate, targeting `src/<pkg>/` (pure business logic).
- **`Atheris` (v3.1+)**: Google's coverage-guided fuzzer (libFuzzer). Google actively maintains it with prebuilt wheels for **Python 3.11 to 3.14** on Linux/macOS. Turn it on in `--deep` for parsers, serializers, or C/Cython extensions.
- **`Schemathesis`**: Builds on `Hypothesis` to generate property and stateful tests from OpenAPI, GraphQL, or gRPC schemas. Minimal `template-python` omits it, but child templates (`template-fastapi-python` and `template-django-python` with DRF or Django Ninja) include it naturally.

---

### Category 7 — Formal Verification, Contracts, Symbolic Execution, and Research (2022–2026)

| Tool | Paradigm | 2026 Status | Recommended Use Case |
| :--- | :--- | :--- | :--- |
| **`CrossHair`** | Symbolic execution + SMT solver (Z3) | Active, supports Python 3.13/3.14, native `Hypothesis` integration (`hypothesis-crosshair`) | Automatic proofs and math counterexamples on typed pure functions (`crosshair check src/<pkg>/domain/`). Used in recent verified-LLM research (*SpecPylot*). |
| **`icontract`** | Strict Design by Contract (DbC) (`@require`, `@ensure`, `@invariant`) | Mature, modular ecosystem (`icontract-hypothesis`, `fastapi-icontract`) | Rich business contracts with strict OOP inheritance and clear error diagnostics; pairs natively with `CrossHair`. |
| **`deal`** | All-in-one DbC (`@pre`, `@post`, `@pure`, `@raises`) | Active | Pure functional code where side-effect control (`@deal.pure`) and exception control (`@deal.raises`) matter most. |
| **`Pysa`** (Meta) | Interprocedural static taint analysis | Migrating from Pyre (OCaml) to **Pyrefly (Rust)** | Large-scale web apps (built-in Django models): automatic detection of SQL injection, XSS, SSRF, and data leaks. |
| **`Nagini`** (ETH Zurich) | Formal verification in separation logic (Viper) | Research / high-assurance | Statically typed Python 3 subset for concurrency safety and *data race* proofs (outside standard scope; for critical components only). |

**Role in `template-python`**: Put `CrossHair` (and optionally `icontract`) in the PEP 735 `deep` group and the `--deep` gate. This proves pure domain invariants without slowing down the fast `--lint` and `--unit` loops. In `template-django-python`, turn on `Pysa` (powered by Pyrefly) in security CI.

---

### Category 8 — Harness Engineering for AI Agents and Inheritable Architecture

#### 1. Silent-on-Success Verification Gates (`scripts/verify.sh`)

AI agents waste context window tokens when a check script prints hundreds of passing lines. The `template-python` harness follows the **"silent on success, precise diagnostics on failure"** rule across 4 progressive tiers:

| Flag | Time Budget | Tools Run | AI Agent Usage |
| :--- | :--- | :--- | :--- |
| `--lint` | < 3 s | `uv lock --check`, `treefmt --fail-on-change` (or `ruff format --check` + `taplo`), `ruff check`, `ty check` (or `pyrefly check`), `mypy --strict --num-workers=auto`, `deptry`, `complexipy`, `import-linter`, `skylos` | After every file edit. |
| `--unit` | < 15 s | `pytest -q -n auto --randomly-seed=last --timeout=30 --beartype-packages=<pkg> --cov=src/<pkg> --cov-branch --cov-fail-under=90` | Before every commit or task completion. |
| `--security` | < 30 s | `betterleaks`, `opengrep --taint-intrafile --config policy/`, `uv audit --preview-features audit-command`, `trivy fs --scanners vuln --exit-code 1`, `conftest test -p policy/ pyproject.toml` | Before opening a PR or security review. |
| `--deep` | 1–10 min | `pytest -m slow` (Hypothesis `ci` profile, 500+ examples), `mutmut run` (on business logic), `crosshair check` (on domain modules), `trivy fs --format cyclonedx` (SBOM) | Pre-release, nightly CI, or critical logic. |
| `--all` | Combined | `--lint` + `--unit` + `--security` (plus `--deep` with `--include-deep` or nightly CI) | Full check before merge. |

#### 2. `.agents/stack-python.md` Rules Against Common LLM Mistakes

The `.agents/stack-python.md` file gives short, imperative, verifiable rules targeting common LLM mistakes in Python:

1. **Package management (`uv`)**: Use only `uv add`, `uv remove`, `uv sync`, and `uv run`. Do not run `pip install` or `uv pip install`, and do not edit `uv.lock` manually.
2. **Strict typing with no escape hatches**: Do not use unjustified `Any` or bare `# type: ignore` without an error code (`# mypy: ignore[...]` / `# ty: ignore[...]`). Do not use untyped dicts (`dict[str, Any]`) for structured data. Use `@dataclass(frozen=True, slots=True)`, `TypedDict(closed=True)` (PEP 728), or Pydantic instead.
3. **Modern Python 3.12+ syntax**: Use PEP 695 generic syntax (`def f[T](x: T) -> T:`), native unions (`X | None`), `collections.abc` (`Sequence`, `Mapping`), and `pathlib.Path` instead of `os.path`. Do not add `from __future__ import annotations` when `requires-python >= ">=3.14"`.
4. **Classic Python traps**: Do not use mutable defaults (`def f(items: list[str] = [])`), bare `except:`, or `except Exception: pass`. Do not use `subprocess` with `shell=True` or naive timestamps (`datetime.now()` instead of `datetime.now(datetime.UTC)`). Do not use relative imports outside the package (`src/` layout needs absolute imports).
5. **Deterministic tests**: Do not share mutable global state between tests. Inject all time and random dependencies (`pytest-randomly` checks this automatically).
6. **Structural limits**: Keep cyclomatic complexity ≤ 10 (`C901`), keep cognitive complexity ≤ 15 (`complexipy`), and follow all `import-linter` contracts.

#### 3. Deep Inheritance Architecture (`template-base` → `template-python` → `template-django-python` / `template-fastapi-python` / `template-ml-python`)

Copier template composition fails if a child template edits or overwrites parent files (`pyproject.toml`, `flake.nix`, `scripts/verify.sh`, `AGENTS.md`). The layout below prevents merge conflicts by design through **additive extension points**:

```text
target-project/
├── .copier-answers.base.yml          # template-base answers
├── .copier-answers.python.yml        # template-python answers
├── .copier-answers.django.yml        # template-django-python answers (child)
├── flake.nix                         # Auto-loads nix/parts/*.nix through flake-parts
├── nix/
│   └── parts/
│       ├── 00-base.nix               # template-base (treefmt, git hooks, shared shell)
│       ├── 10-python.nix             # template-python (python3, uv, ruff, ty, opengrep...)
│       └── 20-django.nix             # Child: adds postgresql, redis, libgdal, pysa...
├── pyproject.toml                    # Owned by template-python (child adds deps with uv add)
├── ruff.toml                         # Child ONLY: extend = "pyproject.toml" + DJ rules
├── pyrefly.toml                      # Child ONLY (if Pyrefly): extends = "pyproject.toml"
├── mypy.django.ini                   # Child ONLY: plugins = ["mypy_django_plugin.main"]
├── policy/
│   ├── python.rego                   # Conftest auto-loads all *.rego files
│   ├── django.rego                   # Child: checks DEBUG=False, SECURE_SSL_REDIRECT...
│   ├── opengrep-python.yml           # Opengrep auto-loads policy/*.yml
│   └── opengrep-django.yml           # Child: Django ORM/XSS/CSRF rules
├── scripts/
│   ├── verify.sh                     # Stable router (template-base)
│   └── verify.d/
│       ├── 10-python-lint.sh         # template-python (tag: lint)
│       ├── 15-django-lint.sh         # Child (tag: lint: manage.py check, migration-linter)
│       ├── 20-python-unit.sh         # template-python (tag: unit)
│       ├── 25-django-unit.sh         # Child (tag: unit: pytest-django + migrations)
│       ├── 30-python-security.sh     # template-python (tag: security)
│       ├── 35-django-security.sh     # Child (tag: security: check --deploy, Pysa)
│       └── 40-python-deep.sh         # template-python (tag: deep)
└── .agents/
    ├── base.md                       # template-base
    ├── stack-python.md               # template-python
    └── stack-django.md               # Child (adds rules without weakening parent)
```

##### Key Copier Inheritance Mechanisms

1. **Separate answers files (`_answers_file`)**: Each layer writes its own `.copier-answers.<layer>.yml` file. This lets you run independent updates (`copier update -a .copier-answers.python.yml`) without overwriting Django answers.
2. **Conflict-free Ruff inheritance**: In the same directory, Ruff gives priority to `ruff.toml` over `pyproject.toml`. `template-python` puts its config in `[tool.ruff]` inside `pyproject.toml`. The child adds `ruff.toml` with `extend = "pyproject.toml"`, `[lint] extend-select = ["DJ"]`, and its own `per-file-ignores` (`migrations/*.py`).
3. **Type-checker inheritance**:
   - With **`Pyrefly`**, `pyrefly.toml` natively supports `extends = "pyproject.toml"` with zero duplication.
   - With **`ty`**, `ty.toml` replaces `[tool.ty]` without `extend` in 2026. The child template can run `ty check --config-file ty.django.toml` from `15-django-lint.sh`, or delegate Django ORM checks to `mypy --config-file mypy.django.ini` (with `mypy_django_plugin.main`).
4. **`copier.yml` options designed for inheritance**:
   - `project_type`: `package | cli | app` — selects `[build-system]` (`uv_build` for `package`/`cli` vs `tool.uv.package = false` for a deployed app not published to PyPI) and `[project.scripts]` (CLI entry point).
   - `include_starter_code`: `bool` (default `true` for standalone use; **`false` when a child template overlays `template-python`**). This stops the parent example `src/<pkg>/core.py` from conflicting with Django (`manage.py`, `config/settings/`) or FastAPI (`main.py`, `routers/`).
   - `type_checker`: `ty | pyrefly` (default `ty`, paired with `mypy` as a strict secondary checker).
   - `python_version`: `"3.13"` or `"3.14"` — drives `pkgs.python313`/`pkgs.python314`, `requires-python`, Ruff `target-version`, and whether to use `from __future__ import annotations`.
5. **Conflict-free dependency additions**: The child template uses an idempotent Copier `_tasks` command (`uv add ... && uv add --group dev ...`) instead of rendering a Jinja `pyproject.toml`. This keeps the parent configuration completely intact.

---

## 3. Summary Comparison Matrix

| Tool | Category | Maturity (2026) | Auto-fix | SARIF | Nixpkgs / `uv` | Cost / License | `template-python` Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`uv` + `uv_build`** | 1 — Packaging | Production (v0.14) | N/A | No | `pkgs.uv` | Apache-2.0 / MIT | **Core (required)** |
| **`ruff` (check + format)** | 1, 2, 4 — Format / Lint / SAST | Production (v0.17) | **Yes** | **Native** | `pkgs.ruff` | MIT | **Core (required)** |
| **`taplo`** | 1 — TOML Formatting | Production | **Yes** | No | `pkgs.taplo` | MIT | **Core (`treefmt-nix`)** |
| **`ty` (Astral)** | 2 — Static Typing | Production (v1.0, Dec 2026) | Partial (`--add-ignore`) | **Native** | `pkgs.ty` / `uv` | MIT | **Primary core (default)** |
| **`Pyrefly` (Meta)** | 2 — Static Typing | Production (v1.5+, 100% spec) | `infer` / `suppress` | **Native** | `pkgs.pyrefly` / `uv` | MIT | **Alternate primary core (best for monorepos/ML/inheritance)** |
| **`mypy` 2.5** | 2 — Static Typing | Very mature (v2.5) | No | JSON adapter | `uv` / Nixpkgs | MIT | **Strict secondary core & plugins (`django-stubs`)** |
| **`basedpyright`** | 2 — Static Typing | **Maintenance mode** (late 2026) | No | JSON adapter | `pkgs.basedpyright` | MIT | **Not recommended for new projects** |
| **`deptry`** | 3 — Dependencies | Production (Rust) | No | No (JSON) | `pkgs.deptry` / `uv` | MIT | **Core (`--lint`)** |
| **`import-linter`** | 3 — Architecture | Very mature | No | No | Nixpkgs / `uv` | BSD-2-Clause | **Core (`--lint`)** |
| **`tach` / `dtach`** | 3 — Architecture | Medium (forks) | `tach sync` | No | `uv` (PyPI) | MIT | **Optional (large monoliths)** |
| **`skylos`** | 3 — Dead Code | Active (Rust) | No | Yes / JSON | `uv` (PyPI) | Apache-2.0 | **Core (`--lint`, replaces Vulture)** |
| **`vulture`** | 3 — Dead Code | Mature (framework noise) | No | No | Nixpkgs / `uv` | MIT | **Fallback only** |
| **`complexipy`** | 3 — Cognitive Complexity | Active (Rust) | No | No (JSON) | `uv` (PyPI) | MIT | **Core (`--lint`)** |
| **`radon` / `xenon`** | 3 — Cyclomatic Complexity | Mature | No | No | Nixpkgs / `uv` | MIT | **Redundant** (covered by Ruff `C901`) |
| **`refurb`** | 3 — Idioms | Merged into Ruff | N/A | No | `uv` | GPL-3.0 | **Replaced by Ruff `FURB`** |
| **`interrogate`** | 3 — Docstring Coverage | Stable | No | No | Nixpkgs / `uv` | MIT | **Optional** (Ruff `D` is enough for new code) |
| **`bandit`** | 4 — AST SAST | Mature / slow | No | With plugin | Nixpkgs / `uv` | Apache-2.0 | **Replaced by Ruff `S`** |
| **`Opengrep`** | 4 — Semantic SAST | Production (v2.0 OCaml) | Yes (`fix:` rules) | **Full native** | `pkgs.opengrep` | LGPL-2.1 | **Core (`--security`)** |
| **`Semgrep CE / Pro`** | 4 — Semantic SAST | Mature (limited CE license) | Yes | Limited (CE) / Full (Pro) | Nixpkgs / `uv` | LGPL-2.1 + Rules License / Paid | **Replaced by Opengrep** (unless Pro license) |
| **`CodeQL`** | 4 — Cross-File SAST | Production | No | **Native** | GitHub CI | Free public / Paid GHAS private | **Optional async CI** |
| **`uv audit`** | 4 — Vulnerability SCA | Preview (June 2026) | No | JSON | `pkgs.uv` | Apache-2.0 / MIT | **Core (`--security`) + `malware-check`** |
| **`Trivy`** | 4 — SCA + SBOM | Production | No | **Native** | `pkgs.trivy` | Apache-2.0 | **Core (`--security` + CycloneDX SBOM)** |
| **`pip-audit` / `cyclonedx-py`** | 4 — Venv SCA / SBOM | Mature | `--fix` (`pip-audit`) | No (JSON/CDX) | Nixpkgs / `uv` | Apache-2.0 | **Complement for installed environment** |
| **`Betterleaks`** | 4 — Secrets | Production | No | **Native** | `pkgs.betterleaks` | MIT | **Core (`--security` + pre-commit)** |
| **`OPA / Conftest`** | 4 — Policy-as-Code | Production | No | **Native** | `pkgs.conftest` | Apache-2.0 | **Core (`--security`, native TOML parser)** |
| **`pytest` + `cov` + `randomly` + `xdist` + `timeout` + `mock`** | 5 — Unit Tests | Very mature | No | JUnit XML | `uv` | MIT | **Core (`--unit`)** |
| **`pytest-beartype`** | 5 — Runtime Test Typing | Production | No | No | `uv` | MIT | **Core (`--unit`)** |
| **`typeguard`** | 5 — Full Runtime Typing | Mature | No | No | `uv` | MIT | **Optional (critical data)** |
| **`syrupy`** | 5 — Snapshots | Production | `--snapshot-update` | No | `uv` | Apache-2.0 | **Optional / in `test` group** |
| **`Hypothesis`** | 6 — Property-Based Testing | Very mature | No | No | `uv` | MPL-2.0 | **Core (light `--unit` + deep `--deep`)** |
| **`mutmut` v3+** | 6 — Mutation Testing | Production (v3 rewrite) | `mutmut apply` | No | `uv` | BSD-3-Clause | **Core (`--deep`, business logic)** |
| **`cosmic-ray`** | 6 — Mutation Testing | Low maintenance | No | No | `uv` | MIT | **Dropped** (replaced by `mutmut` v3) |
| **`Atheris` 3.1+** | 6 — libFuzzer Fuzzing | Active (Py 3.11–3.14) | No | No | `uv` (wheels) | Apache-2.0 | **Optional `--deep` (parsers / C-ext)** |
| **`Schemathesis`** | 6 — API Fuzzing | Production | No | No | `uv` | MIT | **Child templates (FastAPI / Django)** |
| **`CrossHair` + `icontract`** | 7 — Symbolic Execution / DbC | Active (Py 3.13–3.14) | No | No | `uv` | MIT | **Optional core (`--deep`, pure domain)** |
| **`Pysa` (on Pyrefly)** | 7 — Taint Analysis | Migrating to Rust | No | Yes | Meta / CI | MIT | **Child template `template-django-python`** |
| **`Nagini`** | 7 — Viper Formal Proof | Research | No | No | Specialized | MPL-2.0 | **Outside standard base** |

---

## 4. Major Blind Spots of the Python Ecosystem in 2026

Even with the strictest 2026 toolchain, six structural blind spots remain. The harness design must handle them:

1. **Dynamic security boundaries and metaprogramming.** No static type checker (`ty`, `Pyrefly`, `mypy`) proves full safety for `getattr`, `setattr`, or metaclasses. Static checkers also miss dynamic ORM queries and JSON/YAML deserialization. Only **explicit boundary validation** (Pydantic / `cattrs`), **`pytest-beartype`**, and **property-based tests (`Hypothesis`)** lower this risk.
2. **True open-source cross-file taint analysis.** Opengrep advances quickly on `--enable-interfile`. Still, mature cross-file coverage depends mostly on heavy or paid tools (`CodeQL` GHAS, `Semgrep Pro`) or tools still migrating (`Pysa` to Pyrefly).
3. **Free-threading transition (GIL-free Python 3.13t / 3.14t).** Standard static tools do not detect *data races* on mutable objects shared across threads. Only research tools like `Nagini` cover a subset. Templates must use immutability by default (`frozen=True`) and run targeted concurrency tests when free-threading is active.
4. **Native binary drift on NixOS.** Even with `uv.lock`, precompiled PyPI wheels (`manylinux`) dynamically link system libraries outside the Nix store. Without `NIX_LD` and `NIX_LD_LIBRARY_PATH` (or `uv2nix`), a project that passes on Ubuntu CI fails locally on NixOS.
5. **False-positive noise on dynamic frameworks.** Running `ruff ALL`, `skylos`, and `mypy --strict` on Django or FastAPI without framework profiles creates noise. This noise pushes developers and AI agents to add `# noqa` and `# type: ignore`. Targeted child-template overrides (`ruff.toml`, `mypy.django.ini`) prevent this problem.
6. **Non-unified config inheritance across tools.** Unlike `ruff.toml` (`extend`) and `pyrefly.toml` (`extends`), `ty.toml` (late 2026) and `pyproject.toml` do not support native cross-file inheritance. The parent template must plan extension points (`verify.d/` hooks, `nix/parts/`, `policy/`, `uv add`) from day one.

---

## 5. Reference Architecture and Concrete Configuration Snippets

### 5.1 Reference `pyproject.toml` (`template-python`)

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

### 5.2 Zero-Conflict Extension in a Child Template (`template-django-python`)

The child template adds `ruff.toml` at the repository root without changing `[tool.ruff]` in `pyproject.toml`:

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

If the stack uses `Pyrefly` as the primary checker, the child adds `pyrefly.toml`:

```toml
# pyrefly.toml (owned by template-django-python)
# Inherit base Python settings and enable Django search paths.
extends = "pyproject.toml"

project-includes = ["src", "tests"]
project-excludes = ["**/migrations/**"]
```

### 5.3 Inheritable Nix Module (`nix/parts/10-python.nix`)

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

### 5.4 Rego Policy for `pyproject.toml` (`policy/python.rego`)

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

### 5.5 Silent-on-Success Harness Hook (`scripts/verify.d/10-python-lint.sh`)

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

### 5.6 Verification Hook Mapping (`scripts/verify.d/`)

| Script | Phase (`verify.sh`) | Responsibility |
| :--- | :--- | :--- |
| `10-python-lint.sh` | `--lint` | `uv` lockfile, formatting, Ruff `ALL`, `ty`, `mypy --strict`, `deptry`, `complexipy`, `import-linter`, `skylos` |
| `20-python-unit.sh` | `--unit` | `pytest -q -n auto --beartype-packages=<pkg> --cov --cov-branch --cov-fail-under=90` (excluding `-m slow`) |
| `30-python-security.sh` | `--security` | `betterleaks`, `opengrep --taint-intrafile --config policy/`, `uv audit --preview-features audit-command`, `trivy fs --scanners vuln --exit-code 1`, `conftest test -p policy/ pyproject.toml` |
| `40-python-deep.sh` | `--deep` | `pytest -m slow` (Hypothesis `ci` profile), `mutmut run`, `crosshair check`, `trivy fs --format cyclonedx` SBOM generation |
| `15/25/35-<framework>-*.sh` | Child extension | Overrides for `template-django-python` (`manage.py check --deploy`, `pytest-django`, `Pysa`) or `template-fastapi-python` (`Schemathesis`) without changing parent scripts |
