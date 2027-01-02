"""Where the study's inputs and outputs live. Nothing under DATA is committed: it holds prices."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.abspath(os.environ.get("MOMENTUM500_DATA", os.path.join(REPO, ".research-data", "momentum500")))
BUILD = os.path.join(DATA, "build")  # raw inputs, only for rebuilding the member list and the panel
SAVED = os.path.join(DATA, "saved")  # the study's own result files
OUT = os.path.join(DATA, "out")

def nse_build():
    """The repository's NSE reader, pointed at the build folder. It resolves its overrides from the repository root."""
    os.environ.setdefault("NSE_OUT", os.path.join(BUILD, "nse"))
    sys.path.insert(0, os.path.join(REPO, "research", "py"))
    import nse_build as nb
    nb.OVERRIDES = os.path.join(REPO, nb.OVERRIDES)
    nb.CA_OVERRIDES = os.path.join(REPO, nb.CA_OVERRIDES)
    return nb
