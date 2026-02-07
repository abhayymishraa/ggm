"""Core configuration orchestrator for GitHub account management."""

import json
import secrets
from pathlib import Path
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, validator, ValidationError

try:
    import keyring

    KEYRING_AVAILABLE = True
except ImportError:
    KEYRING_AVAILABLE = False


class GitHubAccount(BaseModel):
    """Configuration for a GitHub account."""

    name: str = Field(..., description="Account name/identifier")
    username: str = Field(..., description="GitHub username")
    email: str = Field(..., description="Email for commits")
    token: Optional[str] = Field(None, description="Personal access token")
    ssh_key_path: Optional[str] = Field(None, description="Path to SSH private key")
    gpg_key_id: Optional[str] = Field(None, description="GPG key ID for signing")
    gpg_passphrase: Optional[str] = Field(None, description="GPG key passphrase")
    is_default: bool = Field(False, description="Whether this is the default account")

    @validator("email")
    def validate_email(cls, v):
        if "@" not in v:
            raise ValueError("Invalid email format")
        return v


class FolderRule(BaseModel):
    """Rule for mapping folders to GitHub accounts."""

    pattern: str = Field(..., description="Glob pattern for folder matching")
    account_name: str = Field(..., description="Name of the account to use")
    priority: int = Field(0, description="Priority for rule matching (higher wins)")


class Config(BaseModel):
    """Main configuration model."""

    accounts: Dict[str, GitHubAccount] = Field(default_factory=dict)
    folder_rules: List[FolderRule] = Field(default_factory=list)
    global_settings: Dict[str, Any] = Field(default_factory=dict)

    def get_account_for_folder(self, folder_path: Path) -> Optional[GitHubAccount]:
        """Get appropriate GitHub account for a given folder."""
        folder_str = str(folder_path.absolute())

        # Sort rules by priority (descending)
        sorted_rules = sorted(self.folder_rules, key=lambda r: r.priority, reverse=True)

        for rule in sorted_rules:
            # Try glob matching first
            try:
                if folder_path.match(rule.pattern):
                    account = self.accounts.get(rule.account_name)
                    if account:
                        return account
            except Exception:
                pass

            # Try substring matching
            if rule.pattern.replace("*", "") in folder_str:
                account = self.accounts.get(rule.account_name)
                if account:
                    return account

            # Try fnmatch for more flexible patterns
            import fnmatch

            if fnmatch.fnmatch(folder_str, rule.pattern) or fnmatch.fnmatch(
                folder_str + "/", rule.pattern
            ):
                account = self.accounts.get(rule.account_name)
                if account:
                    return account

        # Return default account if no rule matches
        for account in self.accounts.values():
            if account.is_default:
                return account

        return None


class ConfigManager:
    """Manages configuration loading, saving, and validation."""

    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or self._get_default_config_path()
        self._config: Optional[Config] = None

    def _get_default_config_path(self) -> Path:
        """Get default configuration file path."""
        home = Path.home()
        return home / ".config" / "ggm" / "config.json"

    def load_config(self) -> Config:
        """Load configuration from file."""
        if not self.config_path.exists():
            self._config = Config()
            return self._config

        try:
            with open(self.config_path, "r") as f:
                data = json.load(f)

            self._config = Config(**data)
            return self._config
        except (json.JSONDecodeError, ValidationError) as e:
            raise ConfigError(f"Invalid configuration: {e}")

    def save_config(self, config: Config) -> None:
        """Save configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(self.config_path, "w") as f:
                json.dump(config.model_dump(), f, indent=2)
            self._config = config
        except Exception as e:
            raise ConfigError(f"Failed to save configuration: {e}")

    def get_config(self) -> Config:
        """Get current configuration, loading if necessary."""
        if self._config is None:
            self._config = self.load_config()
        return self._config

    def add_account(self, account: GitHubAccount) -> None:
        """Add a new GitHub account."""
        config = self.get_config()
        config.accounts[account.name] = account
        self.save_config(config)

    def remove_account(self, account_name: str) -> None:
        """Remove a GitHub account."""
        config = self.get_config()
        if account_name in config.accounts:
            del config.accounts[account_name]
            # Remove any folder rules referencing this account
            config.folder_rules = [
                rule
                for rule in config.folder_rules
                if rule.account_name != account_name
            ]
            self.save_config(config)

    def add_folder_rule(self, rule: FolderRule) -> None:
        """Add a new folder rule."""
        config = self.get_config()
        config.folder_rules.append(rule)
        self.save_config(config)

    def get_account_for_current_folder(self) -> Optional[GitHubAccount]:
        """Get GitHub account for current working directory."""
        current_folder = Path.cwd()
        config = self.get_config()
        return config.get_account_for_folder(current_folder)

    def list_accounts(self) -> List[GitHubAccount]:
        """List all configured GitHub accounts."""
        config = self.get_config()
        return list(config.accounts.values())

    def get_account(self, account_name: str) -> Optional[GitHubAccount]:
        """Get a specific GitHub account by name."""
        config = self.get_config()
        return config.accounts.get(account_name)

    def update_account(self, account: GitHubAccount) -> None:
        """Update an existing GitHub account."""
        config = self.get_config()
        if account.name in config.accounts:
            config.accounts[account.name] = account
            self.save_config(config)

    def get_github_token(self, account_name: str) -> Optional[str]:
        """Get GitHub token for an account."""
        if KEYRING_AVAILABLE:
            try:
                service_name = f"ggm-github-{account_name}"
                return keyring.get_password(service_name, "token")
            except Exception:
                pass

        # Fallback to config
        account = self.get_account(account_name)
        return account.token if account else None

    def set_github_token(self, account_name: str, token: str) -> None:
        """Set GitHub token for an account."""
        if KEYRING_AVAILABLE:
            try:
                service_name = f"ggm-github-{account_name}"
                keyring.set_password(service_name, "token", token)
                return
            except Exception:
                pass

        # Fallback to config
        account = self.get_account(account_name)
        if account:
            account.token = token
            self.update_account(account)

    def list_folder_rules(self) -> List[FolderRule]:
        """List all folder rules."""
        config = self.get_config()
        return config.folder_rules

    def remove_folder_rule(self, rule_id: str) -> None:
        """Remove a folder rule by ID."""
        config = self.get_config()
        # For simplicity, remove by pattern matching (in real implementation, would use proper IDs)
        config.folder_rules = [
            rule
            for rule in config.folder_rules
            if f"{rule.pattern}_{rule.account_name}" != rule_id
        ]
        self.save_config(config)


class ConfigError(Exception):
    """Configuration-related errors."""

    pass


# Global instance for easy access
config_manager = ConfigManager()
