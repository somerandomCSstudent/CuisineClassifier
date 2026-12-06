from __future__ import annotations
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEMANTIC = ROOT / "data" / "semantic"
FILES = (
    "semantic_rules.json",
    "ingredient_semantic_types.csv",
    "semantic_query_terms.csv",
)


def copy_configurations():
    """Copies semantic configuration into every existing generated bundle."""
    roots = [ROOT / "data" / "knowledge_bases", ROOT / "data" / "build"]
    targets = []
    for base in roots:
        if not base.exists():
            continue
        for manifest in base.rglob("manifest.json"):
            bundle = manifest.parent
            for name in FILES:
                shutil.copy2(SEMANTIC / name, bundle / name)
            targets.append(bundle)
    return targets


if __name__ == "__main__":
    copied = copy_configurations()
    print(f"Semantic configuration installed into {len(copied)} existing bundle(s).")
