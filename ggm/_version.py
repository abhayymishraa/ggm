"""Version information for GGM."""

__version__ = "0.1.0"

# For development, you can override this with:
# export GGM_VERSION="0.2.0-dev"
import os
if os.getenv("GGM_VERSION"):
    __version__ = os.getenv("GGM_VERSION")