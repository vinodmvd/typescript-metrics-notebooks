"""Generate per-tool Jupyter notebooks (run once; not part of normal workflow)."""
import json
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def cell_md(lines: str) -> dict:
	return {
		"cell_type": "markdown",
		"id": str(uuid.uuid4()),
		"metadata": {},
		"source": [line + "\n" for line in lines.strip("\n").split("\n")],
	}


def cell_code(lines: str) -> dict:
	src = [line + "\n" for line in lines.strip("\n").split("\n")]
	return {
		"cell_type": "code",
		"id": str(uuid.uuid4()),
		"execution_count": None,
		"metadata": {},
		"outputs": [],
		"source": src,
	}


def notebook(*cells: dict) -> dict:
	return {
		"nbformat": 4,
		"nbformat_minor": 5,
		"metadata": {
			"kernelspec": {
				"display_name": "Python 3",
				"language": "python",
				"name": "python3",
			},
			"language_info": {"name": "python", "pygments_lexer": "ipython3"},
		},
		"cells": list(cells),
	}


ROOT_PY = repr(str(ROOT)).replace("\\\\", "/")

common_resolve = rf"""
from pathlib import Path
import os, shutil, subprocess, sys

def _resolve_root():
    cwd = Path.cwd().resolve()
    if (cwd / "package.json").is_file():
        return cwd
    if (cwd.parent / "package.json").is_file():
        return cwd.parent
    return Path({ROOT_PY})

ROOT = _resolve_root()
os.chdir(ROOT)


def run(cmd: list[str], **kw):
    env = kw.pop("env", None) or os.environ.copy()
    cmd = list(cmd)
    resolved = shutil.which(cmd[0])
    if resolved:
        cmd[0] = resolved
    print("$", subprocess.list2cmdline(cmd))
    p = subprocess.run(
        cmd,
        cwd=str(ROOT),
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        **kw,
    )
    if p.stdout:
        sys.stdout.write(p.stdout)
    if p.stderr:
        sys.stderr.write(p.stderr)
    print("exit code:", p.returncode)
    return p.returncode
"""

specs = [
	(
		"01-biome.ipynb",
		"# Biome\n\nRaw CLI output from `biome check .` (formatter + linter).\n",
		common_resolve
		+ """
run(["npx", "--yes", "@biomejs/biome", "check", "."])
""",
	),
	(
		"02-vitest-coverage.ipynb",
		"# Vitest + `@vitest/coverage-v8`\n\nRuns tests with V8 coverage enabled.\n",
		common_resolve
		+ """
run(["npx", "--yes", "vitest", "run", "--coverage"])
""",
	),
	(
		"03-jscpd.ipynb",
		"# jscpd\n\nCopy/paste detection on `src/`.\n",
		common_resolve
		+ """
run(["npx", "--yes", "jscpd", "--min-lines", "3", "--min-tokens", "30", "src"])
""",
	),
	(
		"04-lizard.ipynb",
		"# Lizard\n\nCyclomatic complexity (installs `lizard` via pip if needed).\n",
		common_resolve
		+ """
req = ROOT / "requirements-notebooks.txt"
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "lizard"], check=False)
run([sys.executable, "-m", "lizard", "src", "-V"])
""",
	),
	(
		"05-sonarjs-eslint.ipynb",
		"# SonarJS (ESLint)\n\n`eslint-plugin-sonarjs` is enabled in `eslint.config.js`. Full-project lint.\n",
		common_resolve
		+ """
run(["npx", "--yes", "eslint", "."])
""",
	),
	(
		"06-stryker.ipynb",
		"# Stryker (TypeScript mutation testing)\n\nRuns `stryker run` (may take ~10–60s).\n",
		common_resolve
		+ """
run(["npx", "--yes", "stryker", "run"])
""",
	),
	(
		"07-eslint-security.ipynb",
		"# Security ESLint\n\n`eslint-plugin-security` on `src/security-demo.ts`.\n",
		common_resolve
		+ """
run(["npx", "--yes", "eslint", "src/security-demo.ts"])
""",
	),
	(
		"08-pnpm-audit.ipynb",
		"# pnpm audit\n\nUses `npx pnpm` so a global pnpm install is not required.\n",
		common_resolve
		+ """
run(["npx", "--yes", "pnpm@9", "audit"])
""",
	),
	(
		"09-ts-dataflow-analyzer.ipynb",
		"# Custom TypeScript dataflow (Compiler API)\n\n`scripts/dataflow-analyzer.mjs` emits identifier/symbol JSON.\n",
		common_resolve
		+ """
run(["node", "scripts/dataflow-analyzer.mjs"])
""",
	),
	(
		"10-coverage-delta.ipynb",
		"# Coverage delta\n\nCompares `coverage/baseline-summary.json` vs current `coverage-summary.json` (re-run coverage first).\n",
		common_resolve
		+ """
import shutil

run(["npx", "--yes", "vitest", "run", "--coverage"])
base = ROOT / "coverage" / "baseline-summary.json"
cur = ROOT / "coverage" / "coverage-summary.json"
if cur.is_file() and not base.is_file():
    shutil.copy(cur, base)
run(
    ["node", "scripts/coverage-delta.mjs", str(base), str(cur)],
)
""",
	),
	(
		"11-pydriller.ipynb",
		"# Pydriller\n\nMines this repo’s Git history (installs PyDriller via pip if needed).\n",
		common_resolve
		+ """
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "pydriller"], check=False)
from pydriller import Repository
commits = list(Repository(str(ROOT)).traverse_commits())
print("commit count:", len(commits))
for c in commits[:5]:
    print(c.hash[:8], c.msg.strip().split("\\n")[0])
""",
	),
	(
		"12-tsconfig-paths.ipynb",
		"# tsconfig-paths\n\nRuntime path registration + load of `src/calc.ts` via `tsx`.\n",
		common_resolve
		+ """
run(["npx", "--yes", "tsx", "src/run-with-paths.mts"])
""",
	),
	(
		"13-all-types-definitions.ipynb",
		"# @types / type definitions inventory\n\nLists `@types/*` packages declared in `package.json` and scans `node_modules/@types`.\n",
		common_resolve
		+ """
import json
pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
deps = {}
for k in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
    deps.update(pkg.get(k) or {})
types_pkgs = sorted(k for k in deps if k.startswith("@types/"))
print("from package.json:", types_pkgs)
nm = ROOT / "node_modules" / "@types"
if nm.is_dir():
    print("in node_modules/@types:", sorted(p.name for p in nm.iterdir() if p.is_dir()))
else:
    print("node_modules/@types missing — run pnpm install")
""",
	),
]

out_dir = Path(__file__).resolve().parent
for name, md, code in specs:
	path = out_dir / name
	path.write_text(json.dumps(notebook(cell_md(md), cell_code(code)), indent=1), encoding="utf-8")
	print("wrote", path.relative_to(ROOT))
