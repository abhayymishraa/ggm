"""Validation and error handling utilities."""

from pathlib import Path
from typing import Dict, List, Any
import re
import subprocess

from ..core.config import GitHubAccount, FolderRule, Config


class ValidationError(Exception):
    """Custom validation error."""
    pass


class ConfigValidator:
    """Validates configuration data."""
    
    @staticmethod
    def validate_account(account: GitHubAccount) -> List[str]:
        """Validate a GitHub account configuration."""
        errors = []
        
        # Name validation
        if not account.name or not account.name.strip():
            errors.append("Account name is required")
        elif not re.match(r'^[a-zA-Z0-9_-]+$', account.name):
            errors.append("Account name can only contain letters, numbers, underscores, and hyphens")
        
        # Username validation
        if not account.username or not account.username.strip():
            errors.append("GitHub username is required")
        elif not re.match(r'^[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,38})$', account.username):
            errors.append("Invalid GitHub username format")
        
        # Email validation
        if not account.email or not account.email.strip():
            errors.append("Email is required")
        elif not re.match(r'^[^@]+@[^@]+\.[^@]+$', account.email):
            errors.append("Invalid email format")
        
        # SSH key validation
        if account.ssh_key_path:
            ssh_path = Path(account.ssh_key_path.replace('~', str(Path.home())))
            if not ssh_path.exists():
                errors.append(f"SSH key file not found: {ssh_path}")
            elif not ssh_path.is_file():
                errors.append(f"SSH key path is not a file: {ssh_path}")
        
        # GPG key validation
        if account.gpg_key_id:
            if not re.match(r'^[A-F0-9]{8,40}$', account.gpg_key_id, re.IGNORECASE):
                errors.append("Invalid GPG key ID format")
        
        return errors
    
    @staticmethod
    def validate_folder_rule(rule: FolderRule, available_accounts: List[str]) -> List[str]:
        """Validate a folder rule."""
        errors = []
        
        # Pattern validation
        if not rule.pattern or not rule.pattern.strip():
            errors.append("Folder pattern is required")
        
        # Account validation
        if not rule.account_name or not rule.account_name.strip():
            errors.append("Account name is required")
        elif rule.account_name not in available_accounts:
            errors.append(f"Account '{rule.account_name}' does not exist")
        
        # Priority validation
        if not isinstance(rule.priority, int) or rule.priority < 0:
            errors.append("Priority must be a non-negative integer")
        
        return errors
    
    @staticmethod
    def validate_config(config: Config) -> Dict[str, List[str]]:
        """Validate entire configuration."""
        all_errors = {}
        
        # Validate accounts
        account_errors = {}
        for name, account in config.accounts.items():
            errors = ConfigValidator.validate_account(account)
            if errors:
                account_errors[name] = errors
        
        if account_errors:
            all_errors["accounts"] = account_errors
        
        # Validate folder rules
        available_accounts = list(config.accounts.keys())
        rule_errors = {}
        for i, rule in enumerate(config.folder_rules):
            errors = ConfigValidator.validate_folder_rule(rule, available_accounts)
            if errors:
                rule_errors[f"rule_{i}"] = errors
        
        if rule_errors:
            all_errors["folder_rules"] = rule_errors
        
        # Validate default accounts
        default_accounts = [name for name, account in config.accounts.items() if account.is_default]
        if len(default_accounts) > 1:
            all_errors["default_accounts"] = f"Multiple default accounts found: {', '.join(default_accounts)}"
        
        return all_errors


class SystemValidator:
    """Validates system requirements and dependencies."""
    
    @staticmethod
    def check_dependencies() -> Dict[str, Any]:
        """Check if required system tools are available."""
        required_tools = ['git', 'ssh', 'gpg']
        optional_tools = ['ssh-agent']
        
        results = {}
        
        for tool in required_tools:
            try:
                result = subprocess.run(['which', tool], capture_output=True, text=True, check=True)
                results[tool] = {
                    "available": True,
                    "path": result.stdout.strip()
                }
            except subprocess.CalledProcessError:
                results[tool] = {
                    "available": False,
                    "error": f"{tool} not found in PATH"
                }
        
        for tool in optional_tools:
            try:
                result = subprocess.run(['which', tool], capture_output=True, text=True, check=True)
                results[tool] = {
                    "available": True,
                    "path": result.stdout.strip()
                }
            except subprocess.CalledProcessError:
                results[tool] = {
                    "available": False,
                    "warning": f"{tool} not found (optional)"
                }
        
        return results
    
    @staticmethod
    def check_permissions() -> Dict[str, Any]:
        """Check file permissions for configuration and SSH."""
        home = Path.home()
        results = {}
        
        # Check .ssh directory
        ssh_dir = home / ".ssh"
        if ssh_dir.exists():
            ssh_stat = ssh_dir.stat()
            results[".ssh"] = {
                "exists": True,
                "permissions": oct(ssh_stat.st_mode)[-3:],
                "secure": ssh_stat.st_mode == 0o700
            }
        else:
            results[".ssh"] = {
                "exists": False,
                "message": ".ssh directory does not exist"
            }
        
        # Check config directory
        config_dir = home / ".config" / "ggm"
        if config_dir.exists():
            config_stat = config_dir.stat()
            results["config"] = {
                "exists": True,
                "permissions": oct(config_stat.st_mode)[-3:],
                "secure": config_stat.st_mode <= 0o750
            }
        else:
            results["config"] = {
                "exists": False,
                "message": "config directory does not exist"
            }
        
        return results
    
    @staticmethod
    def validate_ssh_key(key_path: Path) -> Dict[str, Any]:
        """Validate SSH key file."""
        result = {
            "valid": False,
            "errors": []
        }
        
        if not key_path.exists():
            result["errors"].append("SSH key file does not exist")
            return result
        
        if not key_path.is_file():
            result["errors"].append("SSH key path is not a file")
            return result
        
        # Check permissions
        stat = key_path.stat()
        if stat.st_mode & 0o077:  # Check if group/others can read
            result["errors"].append("SSH key has insecure permissions (should be 600)")
        
        # Try to validate key format
        try:
            result_check = subprocess.run(
                ['ssh-keygen', '-l', '-f', str(key_path)],
                capture_output=True, text=True
            )
            if result_check.returncode == 0:
                result["valid"] = True
                result["fingerprint"] = result_check.stdout.strip()
            else:
                result["errors"].append("Invalid SSH key format")
        except subprocess.CalledProcessError:
            result["errors"].append("Failed to validate SSH key")
        
        return result
    
    @staticmethod
    def validate_gpg_key(key_id: str) -> Dict[str, Any]:
        """Validate GPG key."""
        result = {
            "valid": False,
            "errors": []
        }
        
        try:
            # Check if key exists
            list_cmd = ['gpg', '--list-secret-keys', '--keyid-format', 'long', key_id]
            list_result = subprocess.run(list_cmd, capture_output=True, text=True)
            
            if list_result.returncode != 0:
                result["errors"].append("GPG key not found")
                return result
            
            # Get key info
            result["valid"] = True
            result["info"] = list_result.stdout.strip()
            
        except subprocess.CalledProcessError:
            result["errors"].append("Failed to validate GPG key")
        except FileNotFoundError:
            result["errors"].append("GPG is not installed")
        
        return result


class ErrorHandler:
    """Centralized error handling for the application."""
    
    @staticmethod
    def format_validation_errors(errors: Dict[str, Any]) -> str:
        """Format validation errors for display."""
        messages = []
        
        if "accounts" in errors:
            messages.append("Account Errors:")
            for account_name, account_errors in errors["accounts"].items():
                for error in account_errors:
                    messages.append(f"  - {account_name}: {error}")
        
        if "folder_rules" in errors:
            messages.append("Folder Rule Errors:")
            for rule_name, rule_errors in errors["folder_rules"].items():
                for error in rule_errors:
                    messages.append(f"  - {rule_name}: {error}")
        
        if "default_accounts" in errors:
            messages.append(f"Default Account Error: {errors['default_accounts']}")
        
        return "\n".join(messages)
    
    @staticmethod
    def handle_config_error(error: Exception) -> str:
        """Handle configuration-related errors."""
        if isinstance(error, ValidationError):
            return f"Configuration validation error: {error}"
        elif isinstance(error, FileNotFoundError):
            return f"Configuration file not found: {error}"
        elif isinstance(error, PermissionError):
            return f"Permission denied accessing configuration: {error}"
        elif isinstance(error, ValueError):
            return f"Invalid configuration value: {error}"
        else:
            return f"Configuration error: {error}"
    
    @staticmethod
    def handle_auth_error(error: Exception) -> str:
        """Handle authentication-related errors."""
        error_str = str(error).lower()
        
        if "unauthorized" in error_str or "401" in error_str:
            return "Authentication failed: Invalid token or credentials"
        elif "forbidden" in error_str or "403" in error_str:
            return "Access denied: Insufficient permissions"
        elif "network" in error_str or "connection" in error_str:
            return "Network error: Unable to connect to GitHub"
        elif "timeout" in error_str:
            return "Timeout: Request took too long"
        else:
            return f"Authentication error: {error}"
    
    @staticmethod
    def handle_ssh_error(error: Exception) -> str:
        """Handle SSH-related errors."""
        error_str = str(error).lower()
        
        if "permission denied" in error_str:
            return "SSH permission denied: Check key permissions and GitHub SSH settings"
        elif "authentication failed" in error_str:
            return "SSH authentication failed: Key not recognized by GitHub"
        elif "could not resolve" in error_str:
            return "Network error: Unable to resolve GitHub hostname"
        elif "timeout" in error_str:
            return "SSH connection timeout"
        else:
            return f"SSH error: {error}"
    
    @staticmethod
    def handle_gpg_error(error: Exception) -> str:
        """Handle GPG-related errors."""
        error_str = str(error).lower()
        
        if "no such key" in error_str:
            return "GPG key not found: Check key ID"
        elif "bad passphrase" in error_str:
            return "Invalid GPG passphrase"
        elif "gpg command not found" in error_str:
            return "GPG is not installed or not in PATH"
        elif "permission denied" in error_str:
            return "GPG permission denied: Check keyring permissions"
        else:
            return f"GPG error: {error}"


class Logger:
    """Simple logging utility."""
    
    @staticmethod
    def log(message: str, level: str = "INFO") -> None:
        """Log a message."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {level}: {message}")
    
    @staticmethod
    def error(message: str) -> None:
        """Log an error."""
        Logger.log(message, "ERROR")
    
    @staticmethod
    def warning(message: str) -> None:
        """Log a warning."""
        Logger.log(message, "WARNING")
    
    @staticmethod
    def info(message: str) -> None:
        """Log an info message."""
        Logger.log(message, "INFO")