"""Shared setup for workflows tests.

The extension ``src/`` root is added to ``sys.path`` so tests import the
package the same way the runtime loader does. The fakes directory is added
so tests can import shared doubles.
"""

import sys
from pathlib import Path

import pytest

_EXTENSION_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = _EXTENSION_ROOT.parents[1]

for _entry in (_EXTENSION_ROOT / "src", _REPO_ROOT / "src", _EXTENSION_ROOT / "tests"):
    if str(_entry) not in sys.path:
        sys.path.insert(0, str(_entry))


@pytest.fixture()
def extension_root() -> Path:
    return _EXTENSION_ROOT
