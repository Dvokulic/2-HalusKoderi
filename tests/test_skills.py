from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent


def test_skilly_su_zosynchronizovane():
    zdroj = sorted((KOREN / ".agents" / "skills").glob("*/SKILL.md"))
    assert zdroj, "žiadne skilly v .agents/skills"
    for s in zdroj:
        kopia = KOREN / ".claude" / "skills" / s.parent.name / "SKILL.md"
        assert kopia.exists() and kopia.read_text(encoding="utf-8") == s.read_text(encoding="utf-8"), \
            f"{s.parent.name}: spusti python scripts/sync_skills.py"


def test_skilly_maju_meno_a_popis():
    for s in (KOREN / ".agents" / "skills").glob("*/SKILL.md"):
        hlava = s.read_text(encoding="utf-8").split("---")[1]
        assert f"name: {s.parent.name}" in hlava
        assert "description:" in hlava
