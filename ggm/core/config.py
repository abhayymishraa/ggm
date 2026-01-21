"""Core configuration orchestrator for GitHub account management."""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field, validator, ValidationError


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
    
    @validator('email')
    def validate_email(cls, v):
        if '@' not in v:
            raise ValueError('Invalid email format')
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
        """Get the appropriate GitHub account for a given folder."""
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
            if rule.pattern.replace('*', '') in folder_str:
                account = self.accounts.get(rule.account_name)
                if account:
                    return account
            
            # Try fnmatch for more flexible patterns
            import fnmatch
            if fnmatch.fnmatch(folder_str, rule.pattern) or fnmatch.fnmatch(folder_str + '/', rule.pattern):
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
        """Get the default configuration file path."""
        home = Path.home()
        return home / ".config" / "ggm" / "config.json"
    
    def load_config(self) -> Config:
        """Load configuration from file."""
        if not self.config_path.exists():
            self._config = Config()
            return self._config
        
        try:
            with open(self.config_path, 'r') as f:
                data = json.load(f)
            
            self._config = Config(**data)
            return self._config
        except (json.JSONDecodeError, ValidationError) as e:
            raise ConfigError(f"Invalid configuration: {e}")
    
    def save_config(self, config: Config) -> None:
        """Save configuration to file."""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            with open(self.config_path, 'w') as f:
                json.dump(config.dict(), f, indent=2)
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
                rule for rule in config.folder_rules 
                if rule.account_name != account_name
            ]
            self.save_config(config)
    
    def add_folder_rule(self, rule: FolderRule) -> None:
        """Add a new folder rule."""
        config = self.get_config()
        config.folder_rules.append(rule)
        self.save_config(config)
    
    def get_account_for_current_folder(self) -> Optional[GitHubAccount]:
        """Get the GitHub account for the current working directory."""
        current_folder = Path.cwd()
        config = self.get_config()
        return config.get_account_for_folder(current_folder)


class ConfigError(Exception):
    """Configuration-related errors."""
    pass


# Global instance for easy access
config_manager = ConfigManager()