import os
from pathlib import Path


def data_dir() -> Path:
    """Kept outside any project folder an agent works in."""
    return (
        Path(os.environ.get("AXIOM_DATA_DIR") or Path.home() / ".axiom-agents")
        .expanduser()
        .resolve()
    )
