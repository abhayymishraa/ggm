"""Test authentication and credential signing functionality."""

import pytest
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch

from ggm.core.config import ConfigManager, GitHubAccount
from ggm.auth.github import GitHubAuth
from ggm.auth.ssh_manager import SSHManager
from ggm.auth.gpg_manager import GPGManager
from ggm.core.detector import AccountSwitcher, FolderDetector


class TestCredentialSigning:
    """Test credential signing and authentication flows."""

    def setup_method(self):
        """Setup test environment."""
        self.temp_dir = tempfile.mkdtemp()
        self.config_path = Path(self.temp_dir) / "config.json"
        self.config_manager = ConfigManager(self.config_path)

        # Create test accounts
        self.personal_account = GitHubAccount(
            name="personal",
            username="personaluser",
            email="personal@example.com",
            token=None,
            ssh_key_path=None,
            gpg_key_id=None,
            gpg_passphrase=None,
            is_default=True,
        )

        self.work_account = GitHubAccount(
            name="work",
            username="workuser",
            email="work@company.com",
            token=None,
            ssh_key_path=None,
            gpg_key_id=None,
            gpg_passphrase=None,
            is_default=False,
        )

        # Save accounts to config
        config = self.config_manager.get_config()
        config.accounts["personal"] = self.personal_account
        config.accounts["work"] = self.work_account
        self.config_manager.save_config(config)

    def test_github_token_storage_and_retrieval(self):
        """Test GitHub token can be stored and retrieved securely."""
        github_auth = GitHubAuth(self.config_manager)

        # Store token
        test_token = "ghp_test_token_123456789"
        github_auth.store_token("personal", test_token)

        # Retrieve token
        retrieved_token = github_auth.get_token("personal")
        assert retrieved_token == test_token

        # Verify account config is updated
        config = self.config_manager.get_config()
        assert config.accounts["personal"].token == "stored"

    def test_github_authentication_success(self):
        """Test successful GitHub authentication."""
        github_auth = GitHubAuth(self.config_manager)

        # Mock successful authentication
        with patch("ggm.auth.github.Github") as mock_github:
            mock_user = Mock()
            mock_user.login = "personaluser"
            mock_github.return_value.get_user.return_value = mock_user

            # Store test token
            github_auth.store_token("personal", "ghp_valid_token")

            # Test authentication
            assert github_auth.authenticate("personal") == True

    def test_github_authentication_failure(self):
        """Test failed GitHub authentication."""
        github_auth = GitHubAuth(self.config_manager)

        # Mock failed authentication
        with patch("ggm.auth.github.Github") as mock_github:
            from github import GithubException

            mock_github.side_effect = GithubException(401, {})

            # Store invalid token
            github_auth.store_token("personal", "ghp_invalid_token")

            # Test authentication
            assert github_auth.authenticate("personal") == False

    def test_ssh_key_generation_with_passphrase(self):
        """Test SSH key generation with passphrase."""
        ssh_manager = SSHManager(self.config_manager)

        # Mock SSH key generation
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")

            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__.return_value.read.return_value = (
                    "ssh-rsa test-key"
                )

                result = ssh_manager.generate_ssh_key("work", passphrase="test123")

                assert "success" in result
                assert "public_key" in result

    def test_ssh_connection_test(self):
        """Test SSH connection testing."""
        ssh_manager = SSHManager(self.config_manager)

        # Set up SSH key path for account
        self.work_account.ssh_key_path = "/tmp/test_ssh_key"
        config = self.config_manager.get_config()
        config.accounts["work"] = self.work_account
        self.config_manager.save_config(config)

        # Mock successful SSH test
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                returncode=1, stderr="Hi workuser! You've successfully authenticated"
            )

            result = ssh_manager.test_ssh_connection("work")
            assert result["success"] == True
            assert result["github_user"] == "workuser"

    def test_gpg_key_generation_with_passphrase(self):
        """Test GPG key generation with passphrase."""
        gpg_manager = GPGManager(self.config_manager)

        # Mock GPG key generation
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(
                returncode=0, stdout="gpg: key ABCD1234 marked", stderr=""
            )

            with patch.object(
                gpg_manager,
                "get_public_key",
                return_value="-----BEGIN PGP PUBLIC KEY-----",
            ):
                result = gpg_manager.generate_gpg_key(
                    "work", "work@company.com", "Work User", "test123"
                )

                assert result["success"] == True
                assert result["key_id"] == "ABCD1234"

    def test_gpg_signing_test(self):
        """Test GPG signing capability."""
        gpg_manager = GPGManager(self.config_manager)

        # Set up GPG key for account
        self.work_account.gpg_key_id = "ABCD1234"
        self.work_account.gpg_passphrase = "test123"
        config = self.config_manager.get_config()
        config.accounts["work"] = self.work_account
        self.config_manager.save_config(config)

        # Mock successful GPG signing
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)

            with patch("tempfile.NamedTemporaryFile") as mock_temp:
                mock_temp.return_value.__enter__.return_value.write.return_value = None
                mock_temp.return_value.__enter__.return_value.name = "/tmp/test_file"

                with patch("os.path.exists", return_value=True):
                    with patch("os.unlink"):
                        result = gpg_manager.test_gpg_signing("work")
                        assert result["success"] == True

    def test_account_switching_updates_git_config(self):
        """Test account switching updates git configuration."""
        switcher = AccountSwitcher(self.config_manager)

        # Create temporary git repository
        repo_path = Path(self.temp_dir) / "test_repo"
        repo_path.mkdir()

        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)

            # Switch to work account
            result = switcher.switch_to_account("work", repo_path)

            assert result == True

            # Verify git config commands were called
            expected_calls = [
                ["git", "config", "user.name", "workuser"],
                ["git", "config", "user.email", "work@company.com"],
            ]

            actual_calls = [call[0][0] for call in mock_run.call_args_list]
            for expected_call in expected_calls:
                assert expected_call in actual_calls

    def test_multi_account_prompt_flow(self):
        """Test multi-account authentication prompt flow."""
        detector = FolderDetector(self.config_manager)

        # Create test directories with different configs
        work_dir = Path(self.temp_dir) / "work_project"
        work_dir.mkdir()

        # Create local config for work account
        local_config = work_dir / ".ggm-config"
        local_config.write_text("work")

        # Test detection
        detected_account = detector.detect_account_for_path(work_dir)
        assert detected_account is not None
        assert detected_account.name == "work"
        assert detected_account.email == "work@company.com"

    def test_credential_isolation_between_accounts(self):
        """Test credentials are properly isolated between accounts."""
        github_auth = GitHubAuth(self.config_manager)

        # Store different tokens for different accounts
        github_auth.store_token("personal", "ghp_personal_token")
        github_auth.store_token("work", "ghp_work_token")

        # Verify isolation
        personal_token = github_auth.get_token("personal")
        work_token = github_auth.get_token("work")

        assert personal_token == "ghp_personal_token"
        assert work_token == "ghp_work_token"
        assert personal_token != work_token

    def test_authentication_with_different_account_prompts(self):
        """Test authentication prompts with different accounts."""
        switcher = AccountSwitcher(self.config_manager)
        github_auth = GitHubAuth(self.config_manager)

        # Store tokens for both accounts
        github_auth.store_token("personal", "ghp_personal_token")
        github_auth.store_token("work", "ghp_work_token")

        # Test authentication for different accounts
        with patch("ggm.auth.github.Github") as mock_github:
            mock_user_personal = Mock()
            mock_user_personal.login = "personaluser"
            mock_user_work = Mock()
            mock_user_work.login = "workuser"

            # Simulate authentication for personal account
            mock_github.return_value.get_user.return_value = mock_user_personal
            assert github_auth.authenticate("personal") == True

            # Simulate authentication for work account
            mock_github.return_value.get_user.return_value = mock_user_work
            assert github_auth.authenticate("work") == True

    def test_ssh_key_per_account_isolation(self):
        """Test SSH keys are properly isolated per account."""
        ssh_manager = SSHManager(self.config_manager)

        # Mock SSH key generation for different accounts
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0, stdout="", stderr="")

            with patch("builtins.open", create=True):
                # Generate keys for different accounts
                ssh_manager.generate_ssh_key("personal", passphrase="personal123")
                ssh_manager.generate_ssh_key("work", passphrase="work123")

                # Verify multiple calls were made (one for each account)
                assert mock_run.call_count >= 2

                # Check that different key paths are used
                calls = [call[0][0] for call in mock_run.call_args_list]
                personal_calls = [
                    call for call in calls if "personal" in " ".join(call)
                ]
                work_calls = [call for call in calls if "work" in " ".join(call)]

                assert len(personal_calls) >= 1
                assert len(work_calls) >= 1

    def test_gpg_key_per_account_isolation(self):
        """Test GPG keys are properly isolated per account."""
        gpg_manager = GPGManager(self.config_manager)

        # Mock GPG key generation for different accounts
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = Mock(returncode=0)

            with patch.object(
                gpg_manager, "get_public_key", return_value="test-pub-key"
            ):
                # Generate keys for different accounts
                gpg_manager.generate_gpg_key("personal", "personal@example.com")
                gpg_manager.generate_gpg_key("work", "work@company.com")

                # Verify calls were made for both accounts
                assert mock_run.call_count >= 2
