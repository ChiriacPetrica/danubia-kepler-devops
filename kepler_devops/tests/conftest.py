import sys
from pathlib import Path

# Let tests import gate, common, trace, ... from kepler_devops/scripts
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
