"""Parent-side IMPLEMENTATION build check: runs real build/lint/check commands and exits non-zero on any failure."""
import subprocess, sys
BASE = ["docker", "compose", "-f", "compose.yaml", "-f", "reports/loop-control/env/ports.override.yaml"]
STEPS = [
    BASE + ["build"],
    BASE + ["up", "-d", "--wait"],
    BASE + ["exec", "-T", "app", "ruff", "check", "."],
    BASE + ["exec", "-T", "app", "python", "manage.py", "check"],
    BASE + ["exec", "-T", "app", "python", "manage.py", "makemigrations", "--check", "--dry-run"],
]
failed = 0
for cmd in STEPS:
    code = subprocess.run(cmd).returncode
    print(f"[{'PASS' if code == 0 else 'FAIL'}] exit={code} {' '.join(cmd[5:])}", flush=True)
    failed |= code != 0
sys.exit(1 if failed else 0)
