"""Folder-based account detection and management."""

from pathlib import Path
from typing import Optional, List, Tuple
from fnmatch import fnmatch

from ..core.config import ConfigManager, GitHubAccount, FolderRule


class FolderDetector:
    """Detects and manages folder-based account switching."""
    
    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
    
    def detect_account_for_path(self, path: Path) -> Optional[GitHubAccount]:
        """Detect the appropriate GitHub account for a given path."""
        config = self.config_manager.get_config()
        
        # Check folder rules
        account = config.get_account_for_folder(path)
        if account:
            return account
        
        # Check for .ggm-config file in current or parent directories
        account = self._check_local_config(path)
        if account:
            return account
        
        # Check git remote for GitHub repository
        account = self._check_git_remote(path)
        if account:
            return account
        
        return None
    
    def _check_local_config(self, path: Path) -> Optional[GitHubAccount]:
        """Check for local .ggm-config file."""
        current = path
        
        while current != current.parent:  # Stop at root
            config_file = current / ".ggm-config"
            if config_file.exists():
                try:
                    with open(config_file, 'r') as f:
                        account_name = f.read().strip()
                    
                    config = self.config_manager.get_config()
                    return config.accounts.get(account_name)
                except Exception:
                    pass
            
            current = current.parent
        
        return None
    
    def _check_git_remote(self, path: Path) -> Optional[GitHubAccount]:
        """Check git remote to determine GitHub account."""
        git_dir = self._find_git_dir(path)
        if not git_dir:
            return None
        
        try:
            # Read git config to get remote URL
            git_config = git_dir / "config"
            if not git_config.exists():
                return None
            
            with open(git_config, 'r') as f:
                content = f.read()
            
            # Extract remote URL
            for line in content.split('\n'):
                if line.strip().startswith('url = '):
                    url = line.split('=', 1)[1].strip()
                    return self._extract_account_from_github_url(url)
        
        except Exception:
            pass
        
        return None
    
    def _find_git_dir(self, path: Path) -> Optional[Path]:
        """Find .git directory for the given path."""
        current = path
        
        while current != current.parent:
            git_dir = current / ".git"
            if git_dir.exists():
                if git_dir.is_file():  # Git worktree
                    with open(git_dir, 'r') as f:
                        gitdir_line = f.read().strip()
                        if gitdir_line.startswith('gitdir: '):
                            git_path = gitdir_line[8:]
                            return Path(git_path) if Path(git_path).exists() else None
                return git_dir
            
            current = current.parent
        
        return None
    
    def _extract_account_from_github_url(self, url: str) -> Optional[GitHubAccount]:
        """Extract GitHub account from remote URL."""
        config = self.config_manager.get_config()
        
        # Convert SSH URL to HTTPS format for parsing
        if url.startswith('git@'):
            url = url.replace('git@github.com:', 'https://github.com/')
        
        # Extract username from URL
        if 'github.com' in url:
            parts = url.split('/')
            if len(parts) >= 2:
                username = parts[-2].replace('.git', '')
                
                # Find account with matching username
                for account in config.accounts.values():
                    if account.username == username:
                        return account
        
        return None
    
    def get_matching_rules(self, path: Path) -> List[Tuple[FolderRule, bool]]:
        """Get all folder rules that match the given path."""
        config = self.config_manager.get_config()
        matching_rules = []
        
        for rule in config.folder_rules:
            matches = self._rule_matches_path(rule, path)
            matching_rules.append((rule, matches))
        
        return matching_rules
    
    def _rule_matches_path(self, rule: FolderRule, path: Path) -> bool:
        """Check if a folder rule matches the given path."""
        path_str = str(path.absolute())
        
        # Try glob matching
        try:
            if path.match(rule.pattern):
                return True
        except Exception:
            pass
        
        # Try fnmatch for more flexible patterns
        if fnmatch(path_str, rule.pattern) or fnmatch(path_str + '/', rule.pattern):
            return True
        
        # Check if pattern is contained in path
        if rule.pattern in path_str:
            return True
        
        return False
    
    def create_local_config(self, path: Path, account_name: str) -> None:
        """Create a local .ggm-config file."""
        config_file = path / ".ggm-config"
        
        config = self.config_manager.get_config()
        if account_name not in config.accounts:
            raise ValueError(f"Account '{account_name}' not found in configuration")
        
        with open(config_file, 'w') as f:
            f.write(account_name)
    
    def remove_local_config(self, path: Path) -> bool:
        """Remove local .ggm-config file."""
        config_file = path / ".ggm-config"
        
        if config_file.exists():
            config_file.unlink()
            return True
        
        return False


class AccountSwitcher:
    """Handles switching between GitHub accounts."""
    
    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
        self.folder_detector = FolderDetector(config_manager)
    
    def switch_to_account(self, account_name: str, path: Optional[Path] = None) -> bool:
        """Switch to a specific account for the given path."""
        if path is None:
            path = Path.cwd()
        
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)
        
        if not account:
            raise ValueError(f"Account '{account_name}' not found")
        
        # Update git configuration
        success = self._update_git_config(path, account)
        
        if success:
            # Create local config file
            self.folder_detector.create_local_config(path, account_name)
        
        return success
    
    def _update_git_config(self, path: Path, account: GitHubAccount) -> bool:
        """Update git configuration for the account."""
        try:
            import subprocess
            
            # Set user name and email
            subprocess.run(['git', 'config', 'user.name', account.username], 
                         cwd=path, check=True, capture_output=True)
            subprocess.run(['git', 'config', 'user.email', account.email], 
                         cwd=path, check=True, capture_output=True)
            
            # Set signing key if configured
            if account.gpg_key_id:
                subprocess.run(['git', 'config', 'user.signingkey', account.gpg_key_id],
                             cwd=path, check=True, capture_output=True)
                subprocess.run(['git', 'config', 'commit.gpgsign', 'true'],
                             cwd=path, check=True, capture_output=True)
            
            return True
        except Exception:
            return False
    
    def get_current_account(self, path: Optional[Path] = None) -> Optional[GitHubAccount]:
        """Get the currently active account for the given path."""
        if path is None:
            path = Path.cwd()
        
        return self.folder_detector.detect_account_for_path(path)