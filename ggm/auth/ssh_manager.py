"""SSH key management and signing."""

import subprocess
from pathlib import Path
from typing import Optional, Dict, Any

from ..core.config import ConfigManager


class SSHManager:
    """Manages SSH keys for GitHub accounts."""

    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager

    def generate_ssh_key(
        self,
        account_name: str,
        key_type: str = "ed25519",
        passphrase: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate SSH key for a GitHub account."""
        home = Path.home()
        ssh_dir = home / ".ssh"
        ssh_dir.mkdir(exist_ok=True, mode=0o700)

        key_filename = f"id_{account_name}_{key_type}"
        private_key_path = ssh_dir / key_filename
        public_key_path = ssh_dir / f"{key_filename}.pub"

        if private_key_path.exists():
            return {"error": f"SSH key already exists at {private_key_path}"}

        try:
            # Generate SSH key using ssh-keygen
            cmd = [
                "ssh-keygen",
                "-t",
                key_type,
                "-f",
                str(private_key_path),
                "-N",
                passphrase or "",
            ]

            if key_type == "ed25519":
                cmd.extend(["-C", f"{account_name}@github.com"])
            else:
                cmd.extend(["-b", "4096", "-C", f"{account_name}@github.com"])

            subprocess.run(cmd, capture_output=True, text=True, check=True)

            # Read public key content
            with open(public_key_path, "r") as f:
                public_key = f.read().strip()

            # Update account configuration
            config = self.config_manager.get_config()
            if account_name in config.accounts:
                config.accounts[account_name].ssh_key_path = str(private_key_path)
                self.config_manager.save_config(config)

            return {
                "success": True,
                "private_key_path": str(private_key_path),
                "public_key_path": str(public_key_path),
                "public_key": public_key,
                "message": f"SSH key generated successfully for account '{account_name}'",
            }

        except subprocess.CalledProcessError as e:
            return {"error": f"Failed to generate SSH key: {e.stderr}"}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}

    def get_ssh_public_key(self, account_name: str) -> Optional[str]:
        """Get the SSH public key for an account."""
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)

        if not account or not account.ssh_key_path:
            return None

        private_key_path = Path(account.ssh_key_path)
        public_key_path = private_key_path.with_suffix(".pub")

        if not public_key_path.exists():
            return None

        try:
            with open(public_key_path, "r") as f:
                return f.read().strip()
        except Exception:
            return None

    def test_ssh_connection(self, account_name: str) -> Dict[str, Any]:
        """Test SSH connection to GitHub."""
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)

        if not account or not account.ssh_key_path:
            return {"error": "No SSH key configured for this account"}

        try:
            # Test SSH connection
            cmd = ["ssh", "-T", "-i", account.ssh_key_path, "git@github.com"]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)

            if result.returncode == 1 and "successfully authenticated" in result.stderr:
                # SSH returns 1 for successful auth test
                return {
                    "success": True,
                    "message": "SSH authentication successful",
                    "github_user": self._extract_github_user(result.stderr),
                }
            else:
                return {
                    "success": False,
                    "error": f"SSH authentication failed: {result.stderr}",
                }

        except subprocess.TimeoutExpired:
            return {"error": "SSH connection timeout"}
        except Exception as e:
            return {"error": f"SSH test error: {str(e)}"}

    def _extract_github_user(self, ssh_output: str) -> Optional[str]:
        """Extract GitHub username from SSH output."""
        import re

        match = re.search(r"Hi ([^!]+)!", ssh_output)
        return match.group(1) if match else None

    def add_ssh_to_agent(
        self, account_name: str, passphrase: Optional[str] = None
    ) -> Dict[str, Any]:
        """Add SSH key to ssh-agent."""
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)

        if not account or not account.ssh_key_path:
            return {"error": "No SSH key configured for this account"}

        try:
            # Add key to ssh-agent
            cmd = ["ssh-add", account.ssh_key_path]

            if passphrase:
                # Use expect or similar to provide passphrase
                # For now, we'll just return instructions
                return {
                    "success": False,
                    "message": f"Please manually add the key to ssh-agent:\nssh-add {account.ssh_key_path}",
                    "passphrase_required": True,
                }

            subprocess.run(cmd, capture_output=True, text=True, check=True)

            return {"success": True, "message": "SSH key added to agent successfully"}

        except subprocess.CalledProcessError as e:
            return {
                "success": False,
                "error": f"Failed to add key to agent: {e.stderr}",
            }
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}

    def list_ssh_keys(self) -> Dict[str, Any]:
        """List all SSH keys in .ssh directory."""
        ssh_dir = Path.home() / ".ssh"

        if not ssh_dir.exists():
            return {"keys": []}

        keys = []

        for key_file in ssh_dir.glob("id_*"):
            if not key_file.name.endswith(".pub"):
                public_key_path = key_file.with_suffix(".pub")

                key_info = {
                    "private_key": str(key_file),
                    "public_key": str(public_key_path)
                    if public_key_path.exists()
                    else None,
                    "name": key_file.name,
                }

                # Check if this key is associated with any account
                config = self.config_manager.get_config()
                for account_name, account in config.accounts.items():
                    if account.ssh_key_path == str(key_file):
                        key_info["account"] = account_name
                        break

                keys.append(key_info)

        return {"keys": keys}

    def get_github_ssh_keys(self, account_name: str) -> Dict[str, Any]:
        """Get SSH keys from GitHub API for an account."""
        from ..auth.github import GitHubAuth

        auth = GitHubAuth(self.config_manager)
        token = auth.get_token(account_name)

        if not token:
            return {"error": "No GitHub token available for this account"}

        try:
            from github import Github

            g = Github(token)
            user = g.get_user()

            keys = []
            for key in user.get_keys():
                keys.append(
                    {
                        "id": key.id,
                        "title": key.title,
                        "key": key.key[:50] + "...",  # Truncate for display
                        "created_at": key.created_at,
                        "verified": key.verified,
                    }
                )

            return {"keys": keys, "count": len(keys)}

        except Exception as e:
            return {"error": f"Failed to fetch GitHub keys: {str(e)}"}

    def add_ssh_key_to_github(
        self, account_name: str, key_title: str, public_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """Add SSH key to GitHub account."""
        from ..auth.github import GitHubAuth

        if not public_key:
            public_key = self.get_ssh_public_key(account_name)

        if not public_key:
            return {"error": "No public key available"}

        auth = GitHubAuth(self.config_manager)
        token = auth.get_token(account_name)

        if not token:
            return {"error": "No GitHub token available for this account"}

        try:
            from github import Github

            g = Github(token)
            user = g.get_user()

            key = user.create_key(key_title, public_key)

            return {
                "success": True,
                "message": "SSH key added to GitHub successfully",
                "key_id": key.id,
                "key_title": key.title,
            }

        except Exception as e:
            return {"error": f"Failed to add key to GitHub: {str(e)}"}

    def remove_ssh_key_from_github(
        self, account_name: str, key_id: int
    ) -> Dict[str, Any]:
        """Remove SSH key from GitHub account."""
        from ..auth.github import GitHubAuth

        auth = GitHubAuth(self.config_manager)
        token = auth.get_token(account_name)

        if not token:
            return {"error": "No GitHub token available for this account"}

        try:
            from github import Github

            g = Github(token)
            user = g.get_user()

            user.delete_key(key_id)

            return {
                "success": True,
                "message": "SSH key removed from GitHub successfully",
            }

        except Exception as e:
            return {"error": f"Failed to remove key from GitHub: {str(e)}"}

    def setup_ssh_config(self, account_name: str) -> Dict[str, Any]:
        """Setup SSH config for GitHub account."""
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)

        if not account or not account.ssh_key_path:
            return {"error": "No SSH key configured for this account"}

        ssh_config_path = Path.home() / ".ssh" / "config"
        ssh_config_path.touch(exist_ok=True)

        try:
            # Read existing config
            with open(ssh_config_path, "r") as f:
                existing_config = f.read()

            # Check if entry already exists
            host_entry = f"Host github-{account_name}"
            if host_entry in existing_config:
                return {"message": "SSH config entry already exists"}

            # Add new config entry
            new_config = f"""

# GitHub account: {account_name}
Host github-{account_name}
    HostName github.com
    User git
    IdentityFile {account.ssh_key_path}
    IdentitiesOnly yes
"""

            with open(ssh_config_path, "a") as f:
                f.write(new_config)

            # Set proper permissions
            ssh_config_path.chmod(0o600)

            return {
                "success": True,
                "message": f"SSH config entry added for account '{account_name}'",
                "host": f"github-{account_name}",
            }

        except Exception as e:
            return {"error": f"Failed to setup SSH config: {str(e)}"}
