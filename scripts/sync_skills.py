"""Skopíruje skilly z .agents/skills (Codex) do .claude/skills (Claude Code).

    python scripts/sync_skills.py
"""

import shutil
from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent
ZDROJ = KOREN / ".agents" / "skills"
CIEL = KOREN / ".claude" / "skills"

if __name__ == "__main__":
    if CIEL.exists():
        shutil.rmtree(CIEL)
    shutil.copytree(ZDROJ, CIEL)
    print("Skopírované:", ", ".join(sorted(p.name for p in CIEL.iterdir())))
