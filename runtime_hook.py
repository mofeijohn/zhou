"""PyInstaller runtime hook: set up sys.path for local modules."""
import sys
import os

_appdir = os.path.dirname(os.path.abspath(__file__))
if _appdir not in sys.path:
    sys.path.insert(0, _appdir)
