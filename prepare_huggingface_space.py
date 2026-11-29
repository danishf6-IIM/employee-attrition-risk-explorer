"""Assemble the public Hugging Face Space from tested project artifacts."""

from pathlib import Path
from shutil import copy2, copytree, rmtree


ROOT = Path(__file__).parent
SPACE = ROOT / "hf_space"


def main():
    artifacts = SPACE / "artifacts"
    if artifacts.exists():
        rmtree(artifacts)
    copy2(ROOT / "app.py", SPACE / "app.py")
    copytree(ROOT / "artifacts", artifacts)
    print(f"Prepared Hugging Face Space files in {SPACE}")


if __name__ == "__main__":
    main()
