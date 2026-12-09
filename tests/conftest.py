import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ["JARVIS_DATA_DIR"] = tempfile.mkdtemp(prefix="jarvis-tests-")
