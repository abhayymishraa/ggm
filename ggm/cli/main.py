"""CLI interface for GitHub account management."""

import click
from pathlib import Path

from ..core.config import config_manager, GitHubAccount, FolderRule
from ..core.detector import FolderDetector, AccountSwitcher
from ..auth.github import GitHubAuth
from ..auth.ssh_manager import SSHManager
from ..auth.gpg_manager import GPGManager
from ..ui.tui import run_tui
from ..utils.interactive import AuthenticationPrompter


@click.group()
@click.version_option()
def cli():
    """GitHub Account Manager - Manage multiple GitHub accounts with ease."""
    pass


# Alias for backward compatibility
main = cli


@main.command()
def init():
    """Initialize configuration."""
    config_path = config_manager.config_path

    if config_path.exists():
        click.echo("Configuration already exists!")
        return

    # Create initial config
    config = config_manager.load_config()
    config_manager.save_config(config)

    click.echo(f"Configuration initialized at: {config_path}")


@main.command()
def config():
    """Open TUI configuration interface."""
    run_tui(config_manager)


@main.command()
@click.option("--name", help="Account name (reference name, not GitHub username)")
@click.option("--username", help="GitHub username")
@click.option("--email", help="Email for commits")
@click.option("--ssh-key", help="Path to SSH key")
@click.option("--gpg-key", help="GPG key ID")
@click.option("--default", is_flag=True, help="Set as default account")
def add_account(name, username, email, ssh_key, gpg_key, default):
    """Add a new GitHub account."""

    config = config_manager.get_config()

    # Interactive prompts for missing information
    if not name:
        # Suggest default names based on existing accounts
        existing_names = list(config.accounts.keys())
        suggestions = ["personal", "work", "company", "freelance", "side-project"]
        default_name = next(
            (s for s in suggestions if s not in existing_names), "my-account"
        )

        name = click.prompt(
            "Token Account name (this is how you'll reference this account)",
            default=default_name,
        )

    # Check if account already exists
    if name in config.accounts:
        click.echo(f"ERROR Account '{name}' already exists!", err=True)
        return

    if not username:
        # Try to guess username from account name
        suggested_username = name.replace("-", "").replace("_", "")
        username = click.prompt("Username GitHub username", default=suggested_username)

    if not email:
        # Suggest email based on username
        suggested_email = f"{username}@example.com"
        email = click.prompt("Email Email for commits", default=suggested_email)

    # Validate email format
    if "@" not in email:
        click.echo("ERROR Invalid email format!", err=True)
        return

    # Ask about SSH key (only in interactive mode)
    interactive_mode = not (username and email and name)
    if not ssh_key and interactive_mode:
        ssh_default = f"~/.ssh/id_{name}"
        if click.confirm(
            f"🔑 Configure SSH key? (default: {ssh_default})", default=True
        ):
            ssh_key = click.prompt("SSH key path", default=ssh_default)

    # Ask about GPG key (only in interactive mode)
    if not gpg_key and interactive_mode:
        if click.confirm("🔒 Configure GPG signing key?"):
            gpg_key = click.prompt(
                "GPG key ID (leave empty to generate later)",
                default="",
                show_default=False,
            )
            if not gpg_key:
                gpg_key = None

    # Ask about default account (only in interactive mode)
    if not default and len(config.accounts) > 0 and interactive_mode:
        if click.confirm("⭐ Set this as the default account?"):
            default = True

    # Create account
    account = GitHubAccount(
        name=name,
        username=username,
        email=email,
        token=None,
        ssh_key_path=ssh_key,
        gpg_key_id=gpg_key,
        gpg_passphrase=None,
        is_default=default or len(config.accounts) == 0,
    )

    # Save account
    config_manager.add_account(account)

    # Show success message
    click.echo(f"\nSUCCESS Account '{name}' added successfully!")
    click.echo(f"   Token Name: {name}")
    click.echo(f"   Username Username: {username}")
    click.echo(f"   Email Email: {email}")
    if ssh_key:
        click.echo(f"   SSHKey SSH Key: {ssh_key}")
    if gpg_key:
        click.echo(f"   GPGKey GPG Key: {gpg_key}")
    if account.is_default:
        click.echo(f"   Default Default: Yes")

    # Suggest next steps
    click.echo(f"\nStatus Next steps for '{name}':")
    click.echo(f"   1. Setup GitHub token: ggm auth auth-setup {name}")
    if ssh_key:
        click.echo(f"   2. Generate SSH key: ggm ssh ssh-generate {name}")
    if gpg_key:
        click.echo(f"   3. Test GPG signing: ggm gpg gpg-test {name}")
    click.echo(f"   4. Switch to this account: ggm switch {name}")


@main.command()
@click.argument("name")
def remove_account(name):
    """Remove a GitHub account."""
    config = config_manager.get_config()

    if name not in config.accounts:
        click.echo(f"Account '{name}' not found!", err=True)
        return

    if click.confirm(f"Remove account '{name}'?"):
        config_manager.remove_account(name)
        click.echo(f"Account '{name}' removed!")


@main.command()
def list_accounts():
    """List all configured accounts."""
    config = config_manager.get_config()

    if not config.accounts:
        click.echo("No accounts configured.")
        return

    for name, account in config.accounts.items():
        default_str = " (default)" if account.is_default else ""
        click.echo(f"{name}{default_str}:")
        click.echo(f"  Username: {account.username}")
        click.echo(f"  Email: {account.email}")
        if account.ssh_key_path:
            click.echo(f"  SSH Key: {account.ssh_key_path}")
        if account.gpg_key_id:
            click.echo(f"  GPG Key: {account.gpg_key_id}")
        click.echo()


@main.command()
@click.option("--pattern", help="Folder pattern")
@click.option("--account", help="Account name")
@click.option("--priority", help="Rule priority")
def add_rule(pattern, account, priority):
    """Add a folder rule."""
    config = config_manager.get_config()

    if not config.accounts:
        click.echo("ERROR No accounts configured yet! Add an account first.", err=True)
        return

    # Interactive prompts for missing information
    if not pattern:
        # Suggest common patterns
        suggestions = ["*/work/*", "*/personal/*", "*/company/*", "*/client/*"]
        default_pattern = suggestions[0] if len(config.accounts) == 1 else "*/work/*"

        pattern = click.prompt(
            "FolderPattern Folder pattern (e.g., */work/*, ~/personal/*)",
            default=default_pattern,
        )

    if not account:
        # List available accounts
        click.echo("List: Available accounts:")
        account_list = list(config.accounts.keys())
        for i, acc_name in enumerate(account_list, 1):
            acc = config.accounts[acc_name]
            marker = " (default)" if acc.is_default else ""
            click.echo(f"   {i}. {acc_name} ({acc.email}){marker}")

        # Get user selection
        while True:
            try:
                choice = click.prompt(f"Select account (1-{len(account_list)})")
                choice_idx = int(choice) - 1
                if 0 <= choice_idx < len(account_list):
                    account = account_list[choice_idx]
                    break
                else:
                    click.echo("ERROR Invalid choice. Please try again.", err=True)
            except ValueError:
                click.echo("ERROR Please enter a valid number.", err=True)

    if not priority:
        # Suggest priority based on pattern
        if "work" in pattern.lower() or "company" in pattern.lower():
            default_priority = 10
        elif "personal" in pattern.lower():
            default_priority = 5
        else:
            default_priority = 0

        priority = click.prompt(
            "Priority Priority (higher wins, 0-100)", default=default_priority, type=int
        )

    # Validate account exists
    if account not in config.accounts:
        click.echo(f"ERROR Account '{account}' not found!", err=True)
        return

    # Create and save rule
    rule = FolderRule(pattern=pattern, account_name=account, priority=priority)
    config_manager.add_folder_rule(rule)

    # Show success message
    click.echo(f"\nSUCCESS Folder rule added successfully!")
    click.echo(f"   FolderPattern Pattern: {pattern}")
    click.echo(f"   Username Account: {account}")
    click.echo(f"   Priority Priority: {priority}")

    # Show how it works
    click.echo(f"\nStatus This rule will:")
    click.echo(f"   • Match folders like: {pattern}")
    click.echo(f"   • Auto-switch to: {account}")
    click.echo(f"   • Override other rules with lower priority")

    # Test the rule
    click.echo(f"\nMagic: To test this rule:")
    click.echo(f"   1. Create a directory matching: {pattern}")
    click.echo(f"   2. cd into that directory")
    click.echo(f"   3. Run: ggm status")
    click.echo(f"   4. Should show: Active Account: {account}")


@main.command()
def list_rules():
    """List all folder rules."""
    config = config_manager.get_config()

    if not config.folder_rules:
        click.echo("No folder rules configured.")
        return

    # Sort by priority
    sorted_rules = sorted(config.folder_rules, key=lambda r: r.priority, reverse=True)

    for rule in sorted_rules:
        click.echo(f"{rule.pattern} -> {rule.account_name} (priority: {rule.priority})")


@main.command()
@click.argument("account_name")
def switch(account_name):
    """Switch to a different account."""
    switcher = AccountSwitcher(config_manager)

    try:
        success = switcher.switch_to_account(account_name)
        if success:
            click.echo(f"Switched to account '{account_name}'!")
        else:
            click.echo("Failed to switch account!", err=True)
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


@main.command()
def status():
    """Show current status."""
    detector = FolderDetector(config_manager)
    current_path = Path.cwd()
    current_account = detector.detect_account_for_path(current_path)

    click.echo(f"Current Directory: {current_path}")
    click.echo()

    if current_account:
        click.echo(f"Active Account: {current_account.name}")
        click.echo(f"Username: {current_account.username}")
        click.echo(f"Email: {current_account.email}")
        click.echo(f"SSH Key: {'✓' if current_account.ssh_key_path else 'MISSING'}")
        click.echo(f"GPG Key: {'✓' if current_account.gpg_key_id else 'MISSING'}")
    else:
        click.echo("Active Account: None detected")

    # Show matching rules
    matching_rules = detector.get_matching_rules(current_path)
    if matching_rules:
        click.echo("\nMatching Rules:")
        for rule, matches in matching_rules:
            status = "✓" if matches else "MISSING"
            click.echo(f"  {status} {rule.pattern} -> {rule.account_name}")


@main.command()
@click.argument("account_name")
def set_local(account_name):
    """Create local .ggm-config file."""
    config = config_manager.get_config()

    if account_name not in config.accounts:
        click.echo(f"Account '{account_name}' not found!", err=True)
        return

    detector = FolderDetector(config_manager)

    try:
        detector.create_local_config(Path.cwd(), account_name)
        click.echo("Local config created!")
    except Exception as e:
        click.echo(f"Error: {e}", err=True)


@main.group()
def ssh():
    """SSH key management commands."""
    pass


@ssh.command()
@click.argument("account_name")
@click.option("--key-type", default="ed25519", help="SSH key type")
@click.option("--passphrase", help="SSH key passphrase")
def ssh_generate(account_name, key_type, passphrase):
    """Generate SSH key for account."""
    ssh_manager = SSHManager(config_manager)

    result = ssh_manager.generate_ssh_key(account_name, key_type, passphrase)

    if "error" in result:
        click.echo(f"Error: {result['error']}", err=True)
    else:
        click.echo("✓ SSH key generated successfully!")
        click.echo(f"Private key: {result['private_key_path']}")
        click.echo(f"Public key: {result['public_key_path']}")
        click.echo("\nPublic key content:")
        click.echo(result["public_key"])


@ssh.command()
@click.argument("account_name")
def ssh_test(account_name):
    """Test SSH connection to GitHub."""
    ssh_manager = SSHManager(config_manager)

    result = ssh_manager.test_ssh_connection(account_name)

    if "error" in result:
        click.echo(f"Error: {result['error']}", err=True)
    else:
        click.echo("✓ SSH authentication successful!")
        if "github_user" in result:
            click.echo(f"Connected as: {result['github_user']}")


@ssh.command()
def ssh_list():
    """List all SSH keys."""
    ssh_manager = SSHManager(config_manager)

    result = ssh_manager.list_ssh_keys()

    if "error" in result:
        click.echo(f"Error: {result['error']}", err=True)
        return

    if not result["keys"]:
        click.echo("No SSH keys found.")
        return

    for key in result["keys"]:
        account = f" (account: {key['account']})" if "account" in key else ""
        click.echo(f"{key['name']}: {key['private_key']}{account}")


@main.group()
def gpg():
    """GPG key management commands."""
    pass


@gpg.command()
@click.argument("account_name")
@click.option("--email", required=True, help="Email for GPG key")
@click.option("--name", help="Name for GPG key")
@click.option("--passphrase", help="GPG key passphrase")
def gpg_generate(account_name, email, name, passphrase):
    """Generate GPG key for account."""
    gpg_manager = GPGManager(config_manager)

    result = gpg_manager.generate_gpg_key(account_name, email, name, passphrase)

    if "error" in result:
        click.echo(f"Error: {result['error']}", err=True)
    else:
        click.echo("✓ GPG key generated successfully!")
        click.echo(f"Key ID: {result['key_id']}")
        click.echo(f"Public key: {result['public_key'][:100]}...")


@gpg.command()
@click.argument("account_name")
def gpg_test(account_name):
    """Test GPG signing."""
    gpg_manager = GPGManager(config_manager)

    result = gpg_manager.test_gpg_signing(account_name)

    if "error" in result:
        click.echo(f"Error: {result['error']}", err=True)
    else:
        click.echo("✓ GPG signing test successful!")


@gpg.command()
def gpg_list():
    """List all GPG keys."""
    gpg_manager = GPGManager(config_manager)

    result = gpg_manager.list_gpg_keys()

    if "error" in result:
        click.echo(f"Error: {result['error']}", err=True)
        return

    if not result["keys"]:
        click.echo("No GPG keys found.")
        return

    for key in result["keys"]:
        click.echo(f"{key['key_id']}: {', '.join(key['identities'])}")


@main.group()
def auth():
    """GitHub authentication commands."""
    pass


@auth.command()
@click.argument("account_name")
@click.argument("token")
def auth_setup(account_name, token):
    """Setup GitHub authentication token."""
    github_auth = GitHubAuth(config_manager)

    if github_auth.setup_token(account_name, token):
        click.echo("✓ GitHub token saved successfully!")
    else:
        click.echo("MISSING Invalid GitHub token!", err=True)


@auth.command()
@click.argument("account_name")
def auth_test(account_name):
    """Test GitHub authentication."""
    github_auth = GitHubAuth(config_manager)

    result = github_auth.test_connection(account_name)

    click.echo(f"Status: {result['status']}")
    click.echo(f"Message: {result['message']}")

    if result["status"] == "success" and "user" in result:
        user = result["user"]
        click.echo(f"User: {user['login']}")
        click.echo(f"Name: {user['name']}")
        click.echo(f"Email: {user['email']}")


@main.command()
@click.option("--path", type=click.Path(exists=True), help="Target directory path")
def interactive(path):
    """Interactive account switching with authentication prompts."""
    prompter = AuthenticationPrompter(config_manager)

    target_path = Path(path) if path else Path.cwd()
    success = prompter.prompt_account_switch_with_auth(target_path)

    if not success:
        click.echo("Operation cancelled or failed.", err=True)
        raise click.Abort()


if __name__ == "__main__":
    main()
