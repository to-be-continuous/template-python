#!/usr/bin/env python3
"""Render template-python variants and validate 2-layer and 3-layer inheritance."""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

TEMPLATE_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_BASE_ROOT = TEMPLATE_ROOT.parent / "template-base"

TEMPLATE_BASE_OWNED_FILES = {
    ".agents/goal-template.md",
    ".agents/subagent-common.md",
    ".copier-answers.yml",
    ".githooks/pre-commit",
    ".githooks/pre-push",
    ".gitignore",
    ".worktreeinclude",
    "AGENTS.md",
    "agent-state/issues.json",
    "lefthook.yml",
    "scripts/new-worktree.sh",
    "scripts/verify.sh",
}


def clean_env_for(cmd: list[str]) -> dict[str, str]:
    """Strip Guix host LD_LIBRARY_PATH when invoking Nix binaries."""
    env = os.environ.copy()
    if cmd and cmd[0] == "nix" and "/gnu/store/" in env.get("LD_LIBRARY_PATH", ""):
        env.pop("LD_LIBRARY_PATH", None)
    return env


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run a subprocess and raise with stdout/stderr on failure."""
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        env=clean_env_for(cmd),
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}) in {cwd}: {' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def snapshot_files(root: Path) -> dict[str, bytes]:
    """Return relative paths and raw bytes of all non-.git files under root."""
    result: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        if ".git" in path.parts or not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        result[rel] = path.read_bytes()
    return result


def render_template(
    src: Path, dest: Path, data: dict[str, str], *, force: bool = True
) -> None:
    """Copy a Copier template from src into dest using explicit answers."""
    cmd = ["copier", "copy", "--defaults", "--vcs-ref=HEAD"]
    if force:
        cmd.append("--force")
    for key, val in data.items():
        cmd.extend(["-d", f"{key}={val}"])
    cmd.extend([str(src), str(dest)])
    run(cmd, cwd=src)


def assert_no_template_base_collisions(root: Path) -> None:
    """Ensure template-python alone never creates any template-base owned file."""
    rendered = set(snapshot_files(root))
    collisions = rendered & TEMPLATE_BASE_OWNED_FILES
    assert not collisions, (
        f"template-python collided with template-base files: {sorted(collisions)}"
    )


def assert_package_both_layout(root: Path) -> None:
    """Verify Variant 1: package + ty + 3.13 + ci_provider=both."""
    required = [
        ".agents/stack-python.md",
        ".copier-answers.python.yml",
        ".envrc",
        ".github/actions/setup-nix-python/action.yml",
        ".github/workflows/ci-python.yml",
        ".github/workflows/deep-python.yml",
        ".github/workflows/lint-python.yml",
        ".github/workflows/security-python.yml",
        ".github/workflows/unit-python.yml",
        ".github/zizmor.yml",
        ".gitignore.d/10-python.ignore",
        ".gitlab-ci.yml",
        ".gitlab/ci/python-base.yml",
        ".gitlab/ci/python-deep.yml",
        ".gitlab/ci/python-lint.yml",
        ".gitlab/ci/python-security.yml",
        ".gitlab/ci/python-unit.yml",
        ".yamllint.yml",
        "LICENSE",
        "README.md",
        "flake.nix",
        "nix/parts/00-harness.nix",
        "nix/parts/10-python.nix",
        "policy/python.rego",
        "policy/semgrep-python.yml",
        "pyproject.toml",
        "scripts/check-nixf.sh",
        "scripts/verify-python.sh",
        "scripts/verify.d/deep/.gitkeep",
        "scripts/verify.d/lint/.gitkeep",
        "scripts/verify.d/security/.gitkeep",
        "scripts/verify.d/unit/.gitkeep",
        "src/demo_pkg/__init__.py",
        "src/demo_pkg/core.py",
        "src/demo_pkg/py.typed",
        "statix.toml",
        "tests/conftest.py",
        "tests/test_core.py",
        "tests/test_properties.py",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing package file: {rel}"
    assert not (root / "src/demo_pkg/cli.py").exists(), (
        "cli.py must not exist for package"
    )
    assert os.access(root / "scripts/verify-python.sh", os.X_OK), (
        "verify-python.sh not executable"
    )
    assert os.access(root / "scripts/check-nixf.sh", os.X_OK), (
        "check-nixf.sh not executable"
    )
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert "[tool.ty.environment]" in pyproject
    assert "[tool.pyrefly]" not in pyproject
    assert 'build-backend = "uv_build"' in pyproject
    assert_no_template_base_collisions(root)


def assert_cli_pyrefly_layout(root: Path) -> None:
    """Verify Variant 2: cli + pyrefly + 3.14 + ci_provider=none."""
    required = [
        ".agents/stack-python.md",
        ".copier-answers.python.yml",
        ".gitignore.d/10-python.ignore",
        "flake.nix",
        "nix/parts/00-harness.nix",
        "nix/parts/10-python.nix",
        "policy/python.rego",
        "policy/semgrep-python.yml",
        "pyproject.toml",
        "scripts/verify-python.sh",
        "src/demo_cli/__init__.py",
        "src/demo_cli/cli.py",
        "src/demo_cli/core.py",
        "src/demo_cli/py.typed",
        "tests/conftest.py",
        "tests/test_core.py",
        "tests/test_properties.py",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing cli file: {rel}"
    assert not (root / ".github").exists(), (
        ".github/ must not exist when ci_provider=none"
    )
    assert not (root / ".gitlab").exists(), (
        ".gitlab/ must not exist when ci_provider=none"
    )
    assert not (root / ".gitlab-ci.yml").exists(), (
        ".gitlab-ci.yml must not exist when ci_provider=none"
    )
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert "[tool.pyrefly]" in pyproject
    assert "[tool.ty.environment]" not in pyproject
    assert "[project.scripts]" in pyproject
    assert 'requires-python = ">=3.14"' in pyproject
    nix_py = (root / "nix/parts/10-python.nix").read_text(encoding="utf-8")
    assert "pkgs.python314" in nix_py
    assert_no_template_base_collisions(root)


def assert_app_no_starter_layout(root: Path) -> None:
    """Verify Variant 3: app + include_starter_code=false + ci_provider=gitlab."""
    required = [
        ".agents/stack-python.md",
        ".copier-answers.python.yml",
        ".gitlab-ci.yml",
        ".gitlab/ci/python-base.yml",
        ".gitlab/ci/python-deep.yml",
        ".gitlab/ci/python-lint.yml",
        ".gitlab/ci/python-security.yml",
        ".gitlab/ci/python-unit.yml",
        "flake.nix",
        "nix/parts/00-harness.nix",
        "nix/parts/10-python.nix",
        "policy/python.rego",
        "policy/semgrep-python.yml",
        "pyproject.toml",
        "scripts/verify-python.sh",
    ]
    for rel in required:
        assert (root / rel).is_file(), f"Missing app file: {rel}"
    assert not (root / "src").exists(), (
        "src/ must not exist when include_starter_code=false"
    )
    assert not (root / "tests").exists(), (
        "tests/ must not exist when include_starter_code=false"
    )
    assert not (root / ".github").exists(), (
        ".github/ must not exist when ci_provider=gitlab"
    )
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    assert "package = false" in pyproject
    assert "[build-system]" not in pyproject
    assert_no_template_base_collisions(root)


def apply_simulated_django_child(root: Path) -> None:
    """Overlay a simulated 3rd-layer template-django-python child with zero conflicts."""
    (root / "ruff.toml").write_text(
        'extend = "pyproject.toml"\n\n[lint]\nextend-select = ["DJ"]\n',
        encoding="utf-8",
    )

    (root / "nix/parts/20-django.nix").write_text(
        "{\n"
        "  perSystem = { pkgs, ... }: {\n"
        "    harness = {\n"
        "      packages = [ pkgs.sqlite ];\n"
        "      env = {\n"
        '        DJANGO_SETTINGS_MODULE = "demo_pkg.settings";\n'
        "      };\n"
        "    };\n"
        "  };\n"
        "}\n",
        encoding="utf-8",
    )

    hook_path = root / "scripts/verify.d/lint/50-django.sh"
    hook_path.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "\n"
        'if [[ ${DJANGO_SETTINGS_MODULE:-} != "demo_pkg.settings" ]]; then\n'
        '  echo "Missing DJANGO_SETTINGS_MODULE from nix/parts/20-django.nix"\n'
        "  exit 1\n"
        "fi\n"
        "command -v sqlite3 >/dev/null\n"
        'echo "django-hook-ok"\n',
        encoding="utf-8",
    )
    hook_path.chmod(
        hook_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
    )

    (root / "policy/django.rego").write_text(
        "package main\n"
        "\n"
        "import rego.v1\n"
        "\n"
        "deny contains msg if {\n"
        "\tnot input.tool.ruff.lint.select\n"
        '\tmsg := "Django child requires parent Ruff lint rules."\n'
        "}\n",
        encoding="utf-8",
    )

    (root / "policy/semgrep-django.yml").write_text(
        "rules:\n"
        "  - id: django-no-mark-safe-format\n"
        "    languages: [python]\n"
        "    severity: ERROR\n"
        "    message: Do not pass formatted strings to mark_safe(); use format_html() instead.\n"
        '    pattern: mark_safe(f"...")\n'
        "    paths:\n"
        "      exclude:\n"
        '        - ".venv/"\n'
        '        - ".direnv/"\n'
        '        - "mutants/"\n'
        '        - "policy/"\n',
        encoding="utf-8",
    )

    (root / ".agents/stack-django.md").write_text(
        "# Stack Rules — Django Child Layer\n\n"
        "- Never bypass parent Python rules in `.agents/stack-python.md`.\n",
        encoding="utf-8",
    )

    (root / ".gitignore.d/20-django.ignore").write_text(
        "# Managed by simulated template-django-python\ndb.sqlite3\nstaticfiles/\n",
        encoding="utf-8",
    )


def init_git_and_nix(target: Path) -> None:
    """Initialize git repo, generate flake.lock and uv.lock, and sync venv."""
    run(["git", "init", "-b", "main"], cwd=target)
    run(["git", "config", "user.name", "CI"], cwd=target)
    run(["git", "config", "user.email", "ci@example.invalid"], cwd=target)
    run(["git", "add", "."], cwd=target)
    run(["nix", "flake", "update"], cwd=target)
    run(["git", "add", "flake.lock"], cwd=target)
    run(["nix", "flake", "check"], cwd=target)
    run(["nix", "develop", "--command", "uv", "lock"], cwd=target)
    run(["nix", "develop", "--command", "uv", "sync", "--frozen"], cwd=target)


def main() -> int:
    """Render and validate all variants plus 2-layer and 3-layer inheritance."""
    with tempfile.TemporaryDirectory(prefix="template-python-test-") as tmp:
        tmp_path = Path(tmp)

        # 1. Variant 1: package + ty + 3.13 + ci_provider=both
        pkg_dir = tmp_path / "demo-pkg"
        render_template(
            TEMPLATE_ROOT,
            pkg_dir,
            {
                "project_type": "package",
                "project_name": "demo-pkg",
                "package_name": "demo_pkg",
                "project_description": "Demo strict Python package",
                "python_version": "3.13",
                "type_checker": "ty",
                "ci_provider": "both",
            },
        )
        assert_package_both_layout(pkg_dir)
        print("PASS [render-variant-1-package-ty-3.13-both]")

        # 2. Variant 2: cli + pyrefly + 3.14 + ci_provider=none
        cli_dir = tmp_path / "demo-cli"
        render_template(
            TEMPLATE_ROOT,
            cli_dir,
            {
                "project_type": "cli",
                "project_name": "demo-cli",
                "package_name": "demo_cli",
                "project_description": "Demo strict Python CLI",
                "python_version": "3.14",
                "type_checker": "pyrefly",
                "ci_provider": "none",
            },
        )
        assert_cli_pyrefly_layout(cli_dir)
        print("PASS [render-variant-2-cli-pyrefly-3.14-none]")

        # 3. Variant 3: app + include_starter_code=false + ci_provider=gitlab
        app_dir = tmp_path / "demo-app"
        render_template(
            TEMPLATE_ROOT,
            app_dir,
            {
                "project_type": "app",
                "project_name": "demo-app",
                "package_name": "demo_app",
                "project_description": "Demo strict Python app without starter code",
                "python_version": "3.13",
                "type_checker": "ty",
                "include_starter_code": "false",
                "ci_provider": "gitlab",
            },
        )
        assert_app_no_starter_layout(app_dir)
        print("PASS [render-variant-3-app-no-starter-gitlab]")

        # 4. 2-layer overlay test (template-base + template-python, zero conflicts)
        layered_dir = tmp_path / "demo-layered"
        if TEMPLATE_BASE_ROOT.is_dir():
            render_template(
                TEMPLATE_BASE_ROOT,
                layered_dir,
                {
                    "project_name": "demo-pkg",
                    "project_description": "Demo 3-layer strict Python project",
                    "lint_command": "./scripts/verify-python.sh --lint",
                    "test_command": "./scripts/verify-python.sh --unit",
                },
            )
            base_snapshot = snapshot_files(layered_dir)
            render_template(
                TEMPLATE_ROOT,
                layered_dir,
                {
                    "project_type": "package",
                    "project_name": "demo-pkg",
                    "package_name": "demo_pkg",
                    "project_description": "Demo 3-layer strict Python project",
                    "python_version": "3.13",
                    "type_checker": "ty",
                    "ci_provider": "both",
                },
                force=False,
            )
            after_snapshot = snapshot_files(layered_dir)
            for rel, content in base_snapshot.items():
                assert after_snapshot.get(rel) == content, (
                    f"2-layer conflict: template-python modified template-base file {rel}"
                )
            assert (layered_dir / "AGENTS.md").is_file()
            assert (layered_dir / "scripts/verify.sh").is_file()
            assert (layered_dir / ".gitignore").is_file()
            assert (layered_dir / ".copier-answers.python.yml").is_file()
            assert (layered_dir / ".agents/stack-python.md").is_file()
            print("PASS [overlay-2-layer-zero-conflict]")
        else:
            shutil.copytree(pkg_dir, layered_dir)
            print("PASS [overlay-2-layer-static-check-only]")

        # 5. 3-layer simulated template-django-python child inheritance
        apply_simulated_django_child(layered_dir)
        print("PASS [overlay-3-layer-simulated-django-child]")

        if shutil.which("nix"):
            # Real Nix + uv + verify-python.sh on 3-layer overlay
            init_git_and_nix(layered_dir)

            # Verify shellHook synced both .gitignore.d fragments into .git/info/exclude
            exclude_text = (layered_dir / ".git/info/exclude").read_text(
                encoding="utf-8"
            )
            assert "# from .gitignore.d/10-python.ignore" in exclude_text
            assert "# from .gitignore.d/20-django.ignore" in exclude_text
            assert "db.sqlite3" in exclude_text
            print("PASS [gitignore-d-sync-idempotent]")

            lint_proc = run(
                ["nix", "develop", "--command", "./scripts/verify-python.sh", "--lint"],
                cwd=layered_dir,
            )
            assert "PASS [hook:lint:50-django]" in lint_proc.stdout, lint_proc.stdout
            run(
                ["nix", "develop", "--command", "./scripts/verify-python.sh", "--unit"],
                cwd=layered_dir,
            )
            run(
                [
                    "nix",
                    "develop",
                    "--command",
                    "./scripts/verify-python.sh",
                    "--security",
                ],
                cwd=layered_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-python.sh", "--deep"],
                cwd=layered_dir,
            )
            if (layered_dir / "scripts/verify.sh").is_file():
                run(
                    ["nix", "develop", "--command", "./scripts/verify.sh"],
                    cwd=layered_dir,
                )
            print("PASS [gates-3-layer-package-ty-3.13]")

            # Real Nix + uv + verify-python.sh on Variant 2 (cli + pyrefly + 3.14)
            init_git_and_nix(cli_dir)
            lint_cli = run(
                ["nix", "develop", "--command", "./scripts/verify-python.sh", "--lint"],
                cwd=cli_dir,
            )
            assert "PASS [pyrefly]" in lint_cli.stdout, lint_cli.stdout
            run(
                ["nix", "develop", "--command", "./scripts/verify-python.sh", "--unit"],
                cwd=cli_dir,
            )
            run(
                [
                    "nix",
                    "develop",
                    "--command",
                    "./scripts/verify-python.sh",
                    "--security",
                ],
                cwd=cli_dir,
            )
            run(
                ["nix", "develop", "--command", "./scripts/verify-python.sh", "--deep"],
                cwd=cli_dir,
            )
            print("PASS [gates-variant-2-cli-pyrefly-3.14]")

            # Real Nix + uv + verify-python.sh on Variant 3 (app + no-starter + gitlab)
            init_git_and_nix(app_dir)
            run(
                ["nix", "develop", "--command", "./scripts/verify-python.sh", "--lint"],
                cwd=app_dir,
            )
            run(
                [
                    "nix",
                    "develop",
                    "--command",
                    "./scripts/verify-python.sh",
                    "--security",
                ],
                cwd=app_dir,
            )
            print("PASS [gates-variant-3-app-no-starter-gitlab]")

    return 0


if __name__ == "__main__":
    sys.exit(main())
