"""Launch TouchGuard Studio from an unpacked release or source checkout."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent/"src"))
from touchguard.studio.service import main

if __name__ == "__main__":
    main()
