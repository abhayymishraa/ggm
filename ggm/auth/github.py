"""GitHub authentication management."""

import keyring
from typing import Optional
from github import Github, GithubException

from ..core.config import ConfigManager


class GitHubAuth:
    """Manages GitHub authentication for accounts."""

    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
        self.service_name = "ggm"

    def store_token(self, account_name: str, token: str) -> None:
        """Store GitHub token securely."""
        keyring.set_password(self.service_name, account_name, token)

        # Update account config
        config = self.config_manager.get_config()
        if account_name in config.accounts:
            config.accounts[account_name].token = "stored"
            self.config_manager.save_config(config)

    def get_token(self, account_name: str) -> Optional[str]:
        """Retrieve GitHub token from secure storage."""
        try:
            return keyring.get_password(self.service_name, account_name)
        except Exception:
            return None

    def remove_token(self, account_name: str) -> None:
        """Remove stored GitHub token."""
        try:
            keyring.delete_password(self.service_name, account_name)
        except Exception:
            pass

        # Update account config
        config = self.config_manager.get_config()
        if account_name in config.accounts:
            config.accounts[account_name].token = None
            self.config_manager.save_config(config)

    def authenticate(self, account_name: str, token: Optional[str] = None) -> bool:
        """Authenticate with GitHub using token."""
        if token is None:
            token = self.get_token(account_name)

        if not token:
            return False

        try:
            g = Github(token)
            # Test authentication by getting user info
            user = g.get_user()
            user.login  # This will raise an exception if token is invalid
            return True
        except GithubException:
            return False
        except Exception:
            return False

    def get_user_info(self, account_name: str) -> Optional[dict]:
        """Get user information from GitHub."""
        token = self.get_token(account_name)
        if not token:
            return None

        try:
            g = Github(token)
            user = g.get_user()

            return {
                "login": user.login,
                "name": user.name,
                "email": user.email,
                "bio": user.bio,
                "location": user.location,
                "company": user.company,
                "public_repos": user.public_repos,
                "private_repos": user.get_repo_count()
                if hasattr(user, "get_repo_count")
                else None,
            }
        except Exception:
            return None

    def test_connection(self, account_name: str) -> dict:
        """Test GitHub connection and return status."""
        token = self.get_token(account_name)
        if not token:
            return {"status": "no_token", "message": "No token stored for this account"}

        try:
            g = Github(token)
            user = g.get_user()

            return {
                "status": "success",
                "message": f"Connected as {user.login}",
                "user": {"login": user.login, "name": user.name, "email": user.email},
            }
        except GithubException as e:
            return {"status": "auth_failed", "message": f"Authentication failed: {e}"}
        except Exception as e:
            return {"status": "error", "message": f"Connection error: {e}"}

    def setup_token(self, account_name: str, token: str) -> bool:
        """Setup and validate GitHub token."""
        # Test token first
        try:
            g = Github(token)
            user = g.get_user()
            user.login  # Validate token

            # Store token if valid
            self.store_token(account_name, token)
            return True
        except GithubException:
            return False
        except Exception:
            return False

    def list_repos(self, account_name: str, limit: int = 10) -> list:
        """List repositories for the account."""
        token = self.get_token(account_name)
        if not token:
            return []

        try:
            g = Github(token)
            user = g.get_user()
            repos = []

            for repo in user.get_repos()[:limit]:
                repos.append(
                    {
                        "name": repo.name,
                        "full_name": repo.full_name,
                        "description": repo.description,
                        "private": repo.private,
                        "url": repo.html_url,
                        "language": repo.language,
                    }
                )

            return repos
        except Exception:
            return []

    def create_repo(
        self, account_name: str, name: str, description: str = "", private: bool = False
    ) -> Optional[dict]:
        """Create a new repository."""
        token = self.get_token(account_name)
        if not token:
            return None

        try:
            g = Github(token)
            user = g.get_user()
            repo = user.create_repo(name=name, description=description, private=private)

            return {
                "name": repo.name,
                "full_name": repo.full_name,
                "url": repo.html_url,
                "private": repo.private,
            }
        except Exception as e:
            return {"error": str(e)}
