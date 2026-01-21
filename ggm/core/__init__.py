"""Core module initialization."""

from .config import ConfigManager, GitHubAccount, FolderRule, Config, config_manager
from .detector import FolderDetector, AccountSwitcher

__all__ = [
    "ConfigManager",
    "GitHubAccount", 
    "FolderRule",
    "Config",
    "config_manager",
    "FolderDetector",
    "AccountSwitcher"
]