"""Top-level Blender entrypoint for the Sign Language Augmentation Mini-Pipeline.

Usage:
    /Applications/Blender.app/Contents/MacOS/Blender --background --python run_pipeline.py -- --num-samples 5 --seed 42 --out out/dataset
"""

import sys
from pathlib import Path

# Ensure project root is in sys.path when running via Blender's internal Python
REPO_ROOT = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.augment.cli import main

if __name__ == "__main__":
    main()
