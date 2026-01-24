"""Interactive authentication prompts for multi-account scenarios."""

import click
from pathlib import Path
from typing import List, Optional, Dict, Any

from ..core.config import ConfigManager
from ..core.detector import FolderDetector, AccountSwitcher
from ..auth.github import GitHubAuth
from ..auth.ssh_manager import SSHManager
from ..auth.gpg_manager import GPGManager


class AuthenticationPrompter:
    """Handles interactive authentication prompts for multi-account scenarios."""

    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
        self.detector = FolderDetector(config_manager)
        self.switcher = AccountSwitcher(config_manager)
        self.github_auth = GitHubAuth(config_manager)
        self.ssh_manager = SSHManager(config_manager)
        self.gpg_manager = GPGManager(config_manager)

    def prompt_account_selection(self, message: str = "Select account:") -> str:
        """Prompt user to select an account."""
        config = self.config_manager.get_config()
        accounts = list(config.accounts.keys())

        if not accounts:
            click.echo("No accounts configured. Please add an account first.")
            click.echo(
                "Use: ggm add-account --name <name> --username <username> --email <email>"
            )
            return None

        if len(accounts) == 1:
            click.echo(f"Only one account found: {accounts[0]}")
            return accounts[0]

        # Display numbered list
        click.echo(message)
        for i, account_name in enumerate(accounts, 1):
            account = config.accounts[account_name]
            marker = " (default)" if account.is_default else ""
            click.echo(f"{i}. {account_name} ({account.email}){marker}")

        # Get user selection
        while True:
            try:
                choice = click.prompt(f"Enter choice (1-{len(accounts)})")
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(accounts):
                    return accounts[choice_idx]
                else:
                    click.echo("Invalid choice. Please try again.", err=True)
            except ValueError:
                click.echo("Please enter a valid number.", err=True)

    def prompt_authentication_setup(self, account_name: str) -> bool:
        """Prompt to set up authentication for an account."""
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)

        if not account:
            click.echo(f"Account '{account_name}' not found!", err=True)
            return False

        click.echo(f"\nGithubAuth Setting up authentication for: {account_name}")
        click.echo(f"   Username: {account.username}")
        click.echo(f"   Email: {account.email}")
        click.echo()

        # Check existing setup
        token = self.github_auth.get_token(account_name)
        if token:
            if not click.confirm(
                "GitHub token already exists. Do you want to update it?"
            ):
                return self._review_existing_setup(account_name)
        else:
            if not click.confirm("No GitHub token found. Do you want to set it up?"):
                return False

        # Setup GitHub token
        token = click.prompt("Enter your GitHub personal access token", hide_input=True)

        click.echo("Validating token...")
        if self.github_auth.setup_token(account_name, token):
            click.echo("SUCCESS GitHub token saved successfully!")
        else:
            click.echo("ERROR Invalid GitHub token!", err=True)
            return False

        # Setup SSH key
        if not account.ssh_key_path:
            if click.confirm("No SSH key found. Do you want to generate one?"):
                self._generate_ssh_key_interactive(account_name)
        else:
            click.echo(f"SUCCESS SSH key configured: {account.ssh_key_path}")
            if click.confirm("Do you want to test SSH connection?"):
                self._test_ssh_connection(account_name)

        # Setup GPG key
        if not account.gpg_key_id:
            if click.confirm("No GPG key found. Do you want to generate one?"):
                self._generate_gpg_key_interactive(account_name)
        else:
            click.echo(f"SUCCESS GPG key configured: {account.gpg_key_id}")
            if click.confirm("Do you want to test GPG signing?"):
                self._test_gpg_signing(account_name)

        return True

    def _review_existing_setup(self, account_name: str) -> bool:
        """Review existing authentication setup."""
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)

        click.echo(f"\nList: Current setup for {account_name}:")

        # Check GitHub token
        token = self.github_auth.get_token(account_name)
        if token:
            click.echo("SUCCESS GitHub Token: Configured")
            if click.confirm("Test GitHub authentication?"):
                self._test_github_auth(account_name)
        else:
            click.echo("ERROR GitHub Token: Not configured")

        # Check SSH key
        if account.ssh_key_path:
            click.echo(f"SUCCESS SSH Key: {account.ssh_key_path}")
            if click.confirm("Test SSH connection?"):
                self._test_ssh_connection(account_name)
        else:
            click.echo("ERROR SSH Key: Not configured")

        # Check GPG key
        if account.gpg_key_id:
            click.echo(f"SUCCESS GPG Key: {account.gpg_key_id}")
            if click.confirm("Test GPG signing?"):
                self._test_gpg_signing(account_name)
        else:
            click.echo("ERROR GPG Key: Not configured")

        return click.confirm("Continue with current setup?")

    def _test_github_auth(self, account_name: str):
        """Test GitHub authentication."""
        click.echo("Testing Testing GitHub authentication...")
        result = self.github_auth.test_connection(account_name)

        if result["status"] == "success":
            click.echo("SUCCESS GitHub authentication successful!")
            if "user" in result:
                user = result["user"]
                click.echo(f"   User: {user['login']}")
                click.echo(f"   Name: {user['name']}")
                click.echo(f"   Email: {user['email']}")
        else:
            click.echo(
                f"ERROR GitHub authentication failed: {result['message']}", err=True
            )

    def _test_ssh_connection(self, account_name: str):
        """Test SSH connection."""
        click.echo("Testing Testing SSH connection...")
        result = self.ssh_manager.test_ssh_connection(account_name)

        if "error" not in result:
            click.echo("SUCCESS SSH connection successful!")
            if "github_user" in result:
                click.echo(f"   Connected as: {result['github_user']}")
        else:
            click.echo(f"ERROR SSH connection failed: {result['error']}", err=True)

    def _test_gpg_signing(self, account_name: str):
        """Test GPG signing."""
        click.echo("Testing Testing GPG signing...")
        result = self.gpg_manager.test_gpg_signing(account_name)

        if result["success"]:
            click.echo("SUCCESS GPG signing test successful!")
        else:
            click.echo(
                f"ERROR GPG signing failed: {result.get('error', 'Unknown error')}",
                err=True,
            )

    def _generate_ssh_key_interactive(self, account_name: str):
        """Interactive SSH key generation."""
        key_type = click.prompt(
            "SSH key type", default="ed25519", type=click.Choice(["ed25519", "rsa"])
        )

        use_passphrase = click.confirm("Add passphrase to SSH key?")
        passphrase = None
        if use_passphrase:
            passphrase = click.prompt(
                "SSH key passphrase", hide_input=True, confirmation_prompt=True
            )

        click.echo("SSHKey Generating SSH key...")
        result = self.ssh_manager.generate_ssh_key(account_name, key_type, passphrase)

        if "error" not in result:
            click.echo("SUCCESS SSH key generated successfully!")
            click.echo(f"   Private key: {result['private_key_path']}")
            click.echo(f"   Public key: {result['public_key_path']}")
            click.echo("\nToken Public key content (add to GitHub):")
            click.echo(result["public_key"])
        else:
            click.echo(f"ERROR SSH key generation failed: {result['error']}", err=True)

    def _generate_gpg_key_interactive(self, account_name: str):
        """Interactive GPG key generation."""
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)

        email = click.prompt("GPG key email", default=account.email)
        name = click.prompt("GPG key name", default=account.username)

        use_passphrase = click.confirm("Add passphrase to GPG key?")
        passphrase = None
        if use_passphrase:
            passphrase = click.prompt(
                "GPG key passphrase", hide_input=True, confirmation_prompt=True
            )

        click.echo("SSHKey Generating GPG key...")
        result = self.gpg_manager.generate_gpg_key(
            account_name, email, name, passphrase
        )

        if result["success"]:
            click.echo("SUCCESS GPG key generated successfully!")
            click.echo(f"   Key ID: {result['key_id']}")

            if click.confirm("Add GPG key to GitHub?"):
                self._add_gpg_to_github(account_name, result["public_key"])
        else:
            click.echo(f"ERROR GPG key generation failed: {result['error']}", err=True)

    def _add_gpg_to_github(self, account_name: str, public_key: str):
        """Add GPG key to GitHub."""
        click.echo("📤 Adding GPG key to GitHub...")
        result = self.gpg_manager.add_gpg_key_to_github(
            account_name, public_key=public_key
        )

        if result.get("success", False):
            click.echo("SUCCESS GPG key added to GitHub successfully!")
        else:
            click.echo(f"ERROR Failed to add GPG key to GitHub")
            if "instructions" in result:
                for instruction in result["instructions"]:
                    click.echo(f"   {instruction}")

    def prompt_account_switch_with_auth(
        self, target_path: Optional[Path] = None
    ) -> bool:
        """Interactive account switching with authentication verification."""
        if target_path is None:
            target_path = Path.cwd()

        # Check current account
        current_account = self.detector.detect_account_for_path(target_path)

        if current_account:
            click.echo(f"📍 Current directory: {target_path}")
            click.echo(
                f"Username Current account: {current_account.name} ({current_account.email})"
            )

            # Test authentication for current account
            click.echo("\nTesting Checking authentication status...")
            self._review_existing_setup(current_account.name)

            # Ask if user wants to switch
            if not click.confirm("Do you want to switch to a different account?"):
                return True

            # Select new account
            new_account = self.prompt_account_selection("Select account to switch to:")
            if not new_account:
                return False

            if new_account == current_account.name:
                click.echo("Already using this account.")
                return True
        else:
            click.echo(f"📍 Current directory: {target_path}")
            click.echo("Username No account detected for this directory")

            new_account = self.prompt_account_selection("Select account to use:")
            if not new_account:
                return False

        # Switch to selected account
        click.echo(f"\nSwitching Switching to account: {new_account}")

        # Verify authentication before switching
        token = self.github_auth.get_token(new_account)
        if token:
            click.echo("SUCCESS GitHub token found")
            if click.confirm("Test GitHub authentication?"):
                self._test_github_auth(new_account)
        else:
            click.echo("Alert:  No GitHub token found")
            if click.confirm("Set up GitHub authentication now?"):
                if not self.prompt_authentication_setup(new_account):
                    return False

        # Perform the switch
        success = self.switcher.switch_to_account(new_account, target_path)

        if success:
            click.echo(f"SUCCESS Successfully switched to account: {new_account}")

            # Update git configuration
            config = self.config_manager.get_config()
            account = config.accounts.get(new_account)

            click.echo("GitConfig Git configuration updated:")
            click.echo(f"   user.name: {account.username}")
            click.echo(f"   user.email: {account.email}")

            if account.gpg_key_id:
                click.echo(f"   user.signingkey: {account.gpg_key_id}")
                click.echo("   commit.gpgsign: true")

            return True
        else:
            click.echo(f"ERROR Failed to switch to account: {new_account}", err=True)
            return False
