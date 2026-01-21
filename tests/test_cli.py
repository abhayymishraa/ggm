"""Test CLI commands."""

import tempfile
from pathlib import Path
from click.testing import CliRunner

from ggm.cli.main import main


class TestCLI:
    """Test CLI commands."""
    
    def setup_method(self):
        """Setup test environment."""
        self.runner = CliRunner()
        self.temp_dir = tempfile.mkdtemp()
        self.config_path = Path(self.temp_dir) / "config.json"
    
    def test_init_command(self):
        """Test init command."""
        with self.runner.isolated_filesystem():
            result = self.runner.invoke(main, ['init'])
            
            assert result.exit_code == 0
            assert ("Configuration initialized" in result.output or 
                   "Configuration already exists" in result.output)
    
    def test_add_account_command(self):
        """Test add-account command."""
        with self.runner.isolated_filesystem():
            # Initialize config first
            self.runner.invoke(main, ['init'])
            
            # Add account with unique name
            result = self.runner.invoke(main, [
                'add-account',
                '--name', 'testuser123',
                '--username', 'testuser123',
                '--email', 'test123@example.com'
            ])
            
            assert result.exit_code == 0
            assert ("added successfully" in result.output or 
                   "Account 'testuser123' already exists" in result.output)
    
    def test_list_accounts_command(self):
        """Test list-accounts command."""
        with self.runner.isolated_filesystem():
            # Initialize and add account
            self.runner.invoke(main, ['init'])
            self.runner.invoke(main, [
                'add-account',
                '--name', 'test',
                '--username', 'testuser',
                '--email', 'test@example.com'
            ])
            
            # List accounts
            result = self.runner.invoke(main, ['list-accounts'])
            
            assert result.exit_code == 0
            assert "test:" in result.output
            assert "testuser" in result.output
            assert "test@example.com" in result.output
    
    def test_add_rule_command(self):
        """Test add-rule command."""
        with self.runner.isolated_filesystem():
            # Initialize and add account
            self.runner.invoke(main, ['init'])
            self.runner.invoke(main, [
                'add-account',
                '--name', 'work',
                '--username', 'workuser',
                '--email', 'work@example.com'
            ])
            
            # Add rule
            result = self.runner.invoke(main, [
                'add-rule',
                '--pattern', '*/work/*',
                '--account', 'work',
                '--priority', '10'
            ])
            
            assert result.exit_code == 0
            assert "Folder rule added" in result.output
    
    def test_status_command(self):
        """Test status command."""
        with self.runner.isolated_filesystem():
            # Initialize and add account
            self.runner.invoke(main, ['init'])
            self.runner.invoke(main, [
                'add-account',
                '--name', 'test',
                '--username', 'testuser',
                '--email', 'test@example.com',
                '--default'
            ])
            
            # Check status
            result = self.runner.invoke(main, ['status'])
            
            assert result.exit_code == 0
            assert "Current Directory:" in result.output
            assert "Active Account:" in result.output
    
    def test_switch_command(self):
        """Test switch command."""
        with self.runner.isolated_filesystem():
            # Initialize and add account
            self.runner.invoke(main, ['init'])
            self.runner.invoke(main, [
                'add-account',
                '--name', 'test',
                '--username', 'testuser',
                '--email', 'test@example.com'
            ])
            
            # Initialize git repo
            import subprocess
            subprocess.run(['git', 'init'], capture_output=True)
            
            # Switch account
            result = self.runner.invoke(main, ['switch', 'test'])
            
            assert result.exit_code == 0
            assert "Switched to account" in result.output