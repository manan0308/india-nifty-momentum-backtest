"""Find the data repository by its checked-in release metadata.

The standalone data repository has no strategy-specific run_tests.py.
The release record exists on a clean checkout, before any data installation.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

#: The one file that exists at the repository root and nowhere else.
REPO_MARKER: Final[str] = "dataset/RELEASE.json"


def find_repo_root(start: Path | str | None = None) -> Path:
    """The nearest ancestor directory containing :data:`REPO_MARKER`.

    ``start`` defaults to this module, which is always inside the repo. Pass a
    caller's ``__file__`` only when it may live outside this tree.

    Raises:
        RuntimeError: if the filesystem root is reached without finding the
            marker. Failing loudly here is the entire point.
    """
    origin = Path(start if start is not None else __file__).resolve()
    for candidate in (origin, *origin.parents):
        if (candidate / REPO_MARKER).is_file():
            return candidate
    raise RuntimeError(
        f"repository root not found: no {REPO_MARKER!r} in {origin} "
        f"or any of its parent directories"
    )
