"""TUI interface for GitHub account management."""

from pathlib import Path

from rich.console import Console
from rich.prompt import Prompt, Confirm
from textual.app import App, ComposeResult
from textual.widgets import (
    Header, Footer, Static, DataTable, Button, 
    Tabs, TabPane
)
from textual.containers import Container, Horizontal
from textual.binding import Binding

from ..core.config import ConfigManager, GitHubAccount, FolderRule
from ..core.detector import FolderDetector, AccountSwitcher


class AccountManagerApp(App):
    """Main TUI application for account management."""
    
    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("c", "clear", "Clear"),
        Binding("r", "refresh", "Refresh"),
    ]
    
    def __init__(self, config_manager: ConfigManager):
        super().__init__()
        self.config_manager = config_manager
        self.detector = FolderDetector(config_manager)
        self.switcher = AccountSwitcher(config_manager)
        self.console = Console()
    
    def compose(self) -> ComposeResult:
        """Compose the TUI layout."""
        yield Header()
        
        with Container(id="main-container"):
            yield Static("GitHub Account Manager", id="title")
            
            with Tabs(id="main-tabs"):
                with TabPane("Accounts", id="accounts-tab"):
                    yield self._create_accounts_view()
                
                with TabPane("Folder Rules", id="rules-tab"):
                    yield self._create_rules_view()
                
                with TabPane("Current Status", id="status-tab"):
                    yield self._create_status_view()
                
                with TabPane("Quick Actions", id="actions-tab"):
                    yield self._create_actions_view()
        
        yield Footer()
    
    def _create_accounts_view(self) -> Container:
        """Create the accounts management view."""
        container = Container(id="accounts-container")
        
        # Accounts table
        accounts_table = DataTable(id="accounts-table")
        accounts_table.add_columns("Name", "Username", "Email", "Default", "SSH", "GPG")
        
        # Add current accounts
        config = self.config_manager.get_config()
        for name, account in config.accounts.items():
            accounts_table.add_row(
                name,
                account.username,
                account.email,
                "✓" if account.is_default else "",
                "✓" if account.ssh_key_path else "",
                "✓" if account.gpg_key_id else ""
            )
        
        # Action buttons
        button_container = Horizontal(id="account-buttons")
        button_container.mount(
            Button("Add Account", id="add-account-btn"),
            Button("Edit Account", id="edit-account-btn"),
            Button("Remove Account", id="remove-account-btn"),
            Button("Set Default", id="set-default-btn")
        )
        
        container.mount(accounts_table, button_container)
        return container
    
    def _create_rules_view(self) -> Container:
        """Create the folder rules view."""
        container = Container(id="rules-container")
        
        # Rules table
        rules_table = DataTable(id="rules-table")
        rules_table.add_columns("Pattern", "Account", "Priority")
        
        # Add current rules
        config = self.config_manager.get_config()
        for rule in config.folder_rules:
            rules_table.add_row(rule.pattern, rule.account_name, str(rule.priority))
        
        # Action buttons
        button_container = Horizontal(id="rule-buttons")
        button_container.mount(
            Button("Add Rule", id="add-rule-btn"),
            Button("Edit Rule", id="edit-rule-btn"),
            Button("Remove Rule", id="remove-rule-btn")
        )
        
        container.mount(rules_table, button_container)
        return container
    
    def _create_status_view(self) -> Container:
        """Create the current status view."""
        container = Container(id="status-container")
        
        # Current folder info
        current_path = Path.cwd()
        current_account = self.detector.detect_account_for_path(current_path)
        
        status_text = Static(id="status-text")
        status_content = []
        
        status_content.append(f"Current Directory: {current_path}")
        status_content.append("")
        
        if current_account:
            status_content.append(f"Active Account: {current_account.name}")
            status_content.append(f"Username: {current_account.username}")
            status_content.append(f"Email: {current_account.email}")
            status_content.append("")
            status_content.append("SSH Key: " + ("✓ Configured" if current_account.ssh_key_path else "MISSING Not configured"))
            status_content.append("GPG Key: " + ("✓ Configured" if current_account.gpg_key_id else "MISSING Not configured"))
        else:
            status_content.append("Active Account: None detected")
            status_content.append("No matching rules or configuration found.")
        
        status_text.update("\n".join(status_content))
        
        # Matching rules
        matching_rules = self.detector.get_matching_rules(current_path)
        if matching_rules:
            rules_text = Static(id="matching-rules-text")
            rules_content = ["\nMatching Rules:"]
            
            for rule, matches in matching_rules:
                status = "✓" if matches else "MISSING"
                rules_content.append(f"{status} {rule.pattern} -> {rule.account_name}")
            
            rules_text.update("\n".join(rules_content))
            container.mount(status_text, rules_text)
        else:
            container.mount(status_text)
        
        return container
    
    def _create_actions_view(self) -> Container:
        """Create the quick actions view."""
        container = Container(id="actions-container")
        
        # Quick action buttons
        actions = [
            ("Switch Account", "switch-account"),
            ("Create Local Config", "create-local"),
            ("Remove Local Config", "remove-local"),
            ("Test GitHub Auth", "test-auth"),
            ("Generate SSH Key", "generate-ssh"),
            ("Setup GPG Key", "setup-gpg")
        ]
        
        for label, action_id in actions:
            container.mount(Button(label, id=action_id))
        
        return container
    
    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press events."""
        button_id = event.button.id
        
        if button_id == "add-account-btn":
            self._add_account()
        elif button_id == "edit-account-btn":
            self._edit_account()
        elif button_id == "remove-account-btn":
            self._remove_account()
        elif button_id == "set-default-btn":
            self._set_default_account()
        elif button_id == "add-rule-btn":
            self._add_folder_rule()
        elif button_id == "edit-rule-btn":
            self._edit_folder_rule()
        elif button_id == "remove-rule-btn":
            self._remove_folder_rule()
        elif button_id == "switch-account":
            self._switch_account()
        elif button_id == "create-local":
            self._create_local_config()
        elif button_id == "remove-local":
            self._remove_local_config()
        elif button_id == "test-auth":
            self._test_github_auth()
        elif button_id == "generate-ssh":
            self._generate_ssh_key()
        elif button_id == "setup-gpg":
            self._setup_gpg_key()
    
    def _add_account(self) -> None:
        """Add a new GitHub account."""
        name = Prompt.ask("Account name")
        username = Prompt.ask("GitHub username")
        email = Prompt.ask("Email for commits")
        
        # Check for existing account
        config = self.config_manager.get_config()
        if name in config.accounts:
            self.console.print(f"Account '{name}' already exists!", style="red")
            return
        
        # Create new account
        account = GitHubAccount(
            name=name,
            username=username,
            email=email,
            token=None,
            ssh_key_path=None,
            gpg_key_id=None,
            gpg_passphrase=None,
            is_default=len(config.accounts) == 0  # First account is default
        )
        
        # Ask for optional configurations
        if Confirm.ask("Configure SSH key?"):
            ssh_path = Prompt.ask("SSH key path", default=f"~/.ssh/id_{name}")
            account.ssh_key_path = ssh_path.replace("~", str(Path.home()))
        
        if Confirm.ask("Configure GPG signing?"):
            gpg_key_id = Prompt.ask("GPG key ID")
            account.gpg_key_id = gpg_key_id
            
            if Confirm.ask("Set GPG passphrase?"):
                account.gpg_passphrase = Prompt.ask("GPG passphrase", password=True)
        
        # Save account
        self.config_manager.add_account(account)
        self.console.print(f"Account '{name}' added successfully!", style="green")
        self._refresh_accounts_table()
    
    def _edit_account(self) -> None:
        """Edit an existing account."""
        config = self.config_manager.get_config()
        if not config.accounts:
            self.console.print("No accounts to edit!", style="yellow")
            return
        
        account_names = list(config.accounts.keys())
        selected = Prompt.ask("Select account to edit", choices=account_names)
        
        account = config.accounts[selected]
        
        # Edit fields
        account.username = Prompt.ask("Username", default=account.username)
        account.email = Prompt.ask("Email", default=account.email)
        
        if Confirm.ask("Configure SSH key?"):
            ssh_path = Prompt.ask("SSH key path", default=account.ssh_key_path or "")
            account.ssh_key_path = ssh_path if ssh_path else None
        
        if Confirm.ask("Configure GPG signing?"):
            gpg_key_id = Prompt.ask("GPG key ID", default=account.gpg_key_id or "")
            account.gpg_key_id = gpg_key_id if gpg_key_id else None
        
        # Save changes
        self.config_manager.save_config(config)
        self.console.print(f"Account '{selected}' updated!", style="green")
        self._refresh_accounts_table()
    
    def _remove_account(self) -> None:
        """Remove an account."""
        config = self.config_manager.get_config()
        if not config.accounts:
            self.console.print("No accounts to remove!", style="yellow")
            return
        
        account_names = list(config.accounts.keys())
        selected = Prompt.ask("Select account to remove", choices=account_names)
        
        if Confirm.ask(f"Remove account '{selected}'?"):
            self.config_manager.remove_account(selected)
            self.console.print(f"Account '{selected}' removed!", style="green")
            self._refresh_accounts_table()
    
    def _set_default_account(self) -> None:
        """Set the default account."""
        config = self.config_manager.get_config()
        if not config.accounts:
            self.console.print("No accounts available!", style="yellow")
            return
        
        account_names = list(config.accounts.keys())
        selected = Prompt.ask("Select default account", choices=account_names)
        
        # Update default status
        for name, account in config.accounts.items():
            account.is_default = (name == selected)
        
        self.config_manager.save_config(config)
        self.console.print(f"Account '{selected}' set as default!", style="green")
        self._refresh_accounts_table()
    
    def _add_folder_rule(self) -> None:
        """Add a new folder rule."""
        config = self.config_manager.get_config()
        if not config.accounts:
            self.console.print("Add accounts first!", style="yellow")
            return
        
        pattern = Prompt.ask("Folder pattern (e.g., */work/*, ~/personal/*)")
        account_names = list(config.accounts.keys())
        account_name = Prompt.ask("Account", choices=account_names)
        priority = int(Prompt.ask("Priority", default="0"))
        
        rule = FolderRule(
            pattern=pattern,
            account_name=account_name,
            priority=priority
        )
        
        config.folder_rules.append(rule)
        self.config_manager.save_config(config)
        self.console.print("Folder rule added!", style="green")
        self._refresh_rules_table()
    
    def _edit_folder_rule(self) -> None:
        """Edit a folder rule."""
        config = self.config_manager.get_config()
        if not config.folder_rules:
            self.console.print("No rules to edit!", style="yellow")
            return
        
        # Select rule to edit
        rule_descriptions = [f"{rule.pattern} -> {rule.account_name}" for rule in config.folder_rules]
        selected_idx = int(Prompt.ask("Select rule to edit", choices=[str(i) for i in range(len(rule_descriptions))]))
        
        rule = config.folder_rules[selected_idx]
        
        # Edit fields
        rule.pattern = Prompt.ask("Pattern", default=rule.pattern)
        rule.priority = int(Prompt.ask("Priority", default=str(rule.priority)))
        
        self.config_manager.save_config(config)
        self.console.print("Folder rule updated!", style="green")
        self._refresh_rules_table()
    
    def _remove_folder_rule(self) -> None:
        """Remove a folder rule."""
        config = self.config_manager.get_config()
        if not config.folder_rules:
            self.console.print("No rules to remove!", style="yellow")
            return
        
        # Select rule to remove
        rule_descriptions = [f"{rule.pattern} -> {rule.account_name}" for rule in config.folder_rules]
        selected_idx = int(Prompt.ask("Select rule to remove", choices=[str(i) for i in range(len(rule_descriptions))]))
        
        if Confirm.ask("Remove this rule?"):
            del config.folder_rules[selected_idx]
            self.config_manager.save_config(config)
            self.console.print("Folder rule removed!", style="green")
            self._refresh_rules_table()
    
    def _switch_account(self) -> None:
        """Switch to a different account."""
        config = self.config_manager.get_config()
        if not config.accounts:
            self.console.print("No accounts available!", style="yellow")
            return
        
        account_names = list(config.accounts.keys())
        selected = Prompt.ask("Select account", choices=account_names)
        
        try:
            success = self.switcher.switch_to_account(selected)
            if success:
                self.console.print(f"Switched to account '{selected}'!", style="green")
            else:
                self.console.print("Failed to switch account!", style="red")
        except Exception as e:
            self.console.print(f"Error: {e}", style="red")
    
    def _create_local_config(self) -> None:
        """Create a local .ggm-config file."""
        config = self.config_manager.get_config()
        if not config.accounts:
            self.console.print("Add accounts first!", style="yellow")
            return
        
        account_names = list(config.accounts.keys())
        selected = Prompt.ask("Select account", choices=account_names)
        
        try:
            self.detector.create_local_config(Path.cwd(), selected)
            self.console.print("Local config created!", style="green")
        except Exception as e:
            self.console.print(f"Error: {e}", style="red")
    
    def _remove_local_config(self) -> None:
        """Remove local .ggm-config file."""
        if self.detector.remove_local_config(Path.cwd()):
            self.console.print("Local config removed!", style="green")
        else:
            self.console.print("No local config found!", style="yellow")
    
    def _test_github_auth(self) -> None:
        """Test GitHub authentication."""
        # This will be implemented when we add GitHub auth
        self.console.print("GitHub authentication test coming soon!", style="yellow")
    
    def _generate_ssh_key(self) -> None:
        """Generate SSH key."""
        # This will be implemented when we add SSH management
        self.console.print("SSH key generation coming soon!", style="yellow")
    
    def _setup_gpg_key(self) -> None:
        """Setup GPG key."""
        # This will be implemented when we add GPG management
        self.console.print("GPG key setup coming soon!", style="yellow")
    
    def _refresh_accounts_table(self) -> None:
        """Refresh the accounts table."""
        table = self.query_one("#accounts-table", DataTable)
        table.clear()
        
        config = self.config_manager.get_config()
        for name, account in config.accounts.items():
            table.add_row(
                name,
                account.username,
                account.email,
                "✓" if account.is_default else "",
                "✓" if account.ssh_key_path else "",
                "✓" if account.gpg_key_id else ""
            )
    
    def _refresh_rules_table(self) -> None:
        """Refresh the folder rules table."""
        table = self.query_one("#rules-table", DataTable)
        table.clear()
        
        config = self.config_manager.get_config()
        for rule in config.folder_rules:
            table.add_row(rule.pattern, rule.account_name, str(rule.priority))
    
    def action_refresh(self) -> None:
        """Refresh all views."""
        self._refresh_accounts_table()
        self._refresh_rules_table()
        
        # Refresh status view
        status_container = self.query_one("#status-container", Container)
        status_container.remove()
        status_container.mount(self._create_status_view())


def run_tui(config_manager: ConfigManager) -> None:
    """Run the TUI application."""
    app = AccountManagerApp(config_manager)
    app.run()