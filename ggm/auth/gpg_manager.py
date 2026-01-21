"""GPG key management and signing."""

import os
import subprocess
import tempfile
from pathlib import Path
from typing import Optional, Dict, Any, List
import re

from ..core.config import ConfigManager


class GPGManager:
    """Manages GPG keys for GitHub commit signing."""
    
    def __init__(self, config_manager: ConfigManager):
        self.config_manager = config_manager
    
    def generate_gpg_key(self, account_name: str, email: str, name: Optional[str] = None,
                         passphrase: Optional[str] = None, key_type: str = "rsa",
                         key_length: int = 4096) -> Dict[str, Any]:
        """Generate GPG key for GitHub account."""
        
        if not name:
            config = self.config_manager.get_config()
            account = config.accounts.get(account_name)
            if not account:
                return {"error": f"Account '{account_name}' not found"}
            name = account.username
        
        # Create GPG batch file
        batch_content = f"""%echo Generating GPG key for {name} <{email}>
Key-Type: {key_type}
Key-Length: {key_length}
Subkey-Type: {key_type}
Subkey-Length: {key_length}
Name-Real: {name}
Name-Email: {email}
Expire-Date: 2y
%commit
%echo done
"""
        
        batch_file = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
                f.write(batch_content)
                batch_file = f.name
            
            # Set environment variables for non-interactive generation
            env = os.environ.copy()
            if passphrase:
                env['GPG_TTY'] = '/dev/tty'
            
            # Generate key
            cmd = ['gpg', '--batch', '--generate-key', batch_file]
            result = subprocess.run(cmd, capture_output=True, text=True, env=env, check=True)
            
            # Extract key ID from output
            key_id = self._extract_key_id(result.stdout)
            if not key_id:
                return {"error": "Failed to extract GPG key ID"}
            
            # Update account configuration
            config = self.config_manager.get_config()
            if account_name in config.accounts:
                config.accounts[account_name].gpg_key_id = key_id
                config.accounts[account_name].gpg_passphrase = passphrase
                self.config_manager.save_config(config)
            
            # Get public key for GitHub
            public_key = self.get_public_key(key_id)
            
            return {
                "success": True,
                "key_id": key_id,
                "public_key": public_key,
                "message": f"GPG key generated successfully for account '{account_name}'"
            }
            
        except subprocess.CalledProcessError as e:
            return {"error": f"Failed to generate GPG key: {e.stderr}"}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}
        finally:
            if batch_file and os.path.exists(batch_file):
                os.unlink(batch_file)
    
    def _extract_key_id(self, gpg_output: str) -> Optional[str]:
        """Extract GPG key ID from gpg output."""
        # Look for key ID patterns in output
        patterns = [
            r'key ([A-F0-9]+) marked',
            r'([A-F0-9]{16})',
            r'([A-F0-9]{40})'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, gpg_output, re.IGNORECASE)
            if matches:
                return matches[0].upper()
        
        return None
    
    def list_gpg_keys(self) -> Dict[str, Any]:
        """List all GPG keys."""
        try:
            cmd = ['gpg', '--list-secret-keys', '--keyid-format', 'long']
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            keys = self._parse_gpg_list_output(result.stdout)
            
            return {"keys": keys}
            
        except subprocess.CalledProcessError:
            return {"keys": []}
        except Exception as e:
            return {"error": f"Failed to list GPG keys: {str(e)}"}
    
    def _parse_gpg_list_output(self, output: str) -> List[Dict[str, Any]]:
        """Parse gpg --list-secret-keys output."""
        keys = []
        current_key = {}
        
        for line in output.split('\n'):
            line = line.strip()
            
            if line.startswith('sec'):
                # Secret key line
                if current_key:
                    keys.append(current_key)
                
                # Parse key info
                parts = line.split()
                if len(parts) >= 4:
                    key_type = parts[1].split('/')[0]
                    key_id = parts[1].split('/')[1]
                    date = parts[2]
                    
                    current_key = {
                        "key_id": key_id,
                        "key_type": key_type,
                        "created_date": date,
                        "identities": []
                    }
            
            elif line.startswith('uid') and current_key:
                # Identity line
                uid_part = line[4:].strip()
                # Remove surrounding brackets if present
                uid_part = uid_part.strip('[]')
                current_key["identities"].append(uid_part)
        
        if current_key:
            keys.append(current_key)
        
        return keys
    
    def get_public_key(self, key_id: str) -> Optional[str]:
        """Get public key in armored format."""
        try:
            cmd = ['gpg', '--armor', '--export', key_id]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            return result.stdout.strip()
        except subprocess.CalledProcessError:
            return None
        except Exception:
            return None
    
    def add_gpg_key_to_github(self, account_name: str, key_title: Optional[str] = None) -> Dict[str, Any]:
        """Add GPG key to GitHub account."""
        from ..auth.github import GitHubAuth
        
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)
        
        if not account or not account.gpg_key_id:
            return {"error": "No GPG key configured for this account"}
        
        # Get public key
        public_key = self.get_public_key(account.gpg_key_id)
        if not public_key:
            return {"error": "Failed to get public key"}
        
        # Set default title if not provided
        if not key_title:
            key_title = f"ggm-{account_name}-{account.gpg_key_id[:8]}"
        
        auth = GitHubAuth(self.config_manager)
        token = auth.get_token(account_name)
        
        if not token:
            return {"error": "No GitHub token available for this account"}
        
        try:
            # For now, return instructions for manual adding
            return {
                "success": False,
                "message": "Please add GPG key to GitHub manually:",
                "public_key": public_key,
                "instructions": [
                    "1. Go to GitHub Settings > SSH and GPG keys",
                    "2. Click 'New GPG key'",
                    "3. Paste the public key above",
                    "4. Save the key"
                ]
            }
            
        except Exception as e:
            return {"error": f"Failed to add GPG key to GitHub: {str(e)}"}
    
    def test_gpg_signing(self, account_name: str) -> Dict[str, Any]:
        """Test GPG signing capability."""
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)
        
        if not account or not account.gpg_key_id:
            return {"error": "No GPG key configured for this account"}
        
        try:
            # Create test file
            with tempfile.NamedTemporaryFile(mode='w', delete=False) as f:
                f.write("Test message for GPG signing")
                test_file = f.name
            
            # Set up environment for signing
            env = os.environ.copy()
            if account.gpg_passphrase:
                # For testing, we'll use a different approach
                # In production, you might want to use gpg-agent
                pass
            
            # Sign the file
            cmd = ['gpg', '--detach-sign', '--armor', '--default-key', account.gpg_key_id]
            
            if account.gpg_passphrase:
                # This would need more sophisticated passphrase handling
                # For now, we'll test without passphrase
                cmd.append('--batch')
                cmd.append('--passphrase')
                cmd.append(account.gpg_passphrase)
            
            cmd.append(test_file)
            
            result = subprocess.run(cmd, capture_output=True, text=True, env=env)
            
            # Clean up
            os.unlink(test_file)
            signature_file = test_file + '.asc'
            if os.path.exists(signature_file):
                os.unlink(signature_file)
            
            if result.returncode == 0:
                return {
                    "success": True,
                    "message": "GPG signing test successful"
                }
            else:
                return {
                    "success": False,
                    "error": f"GPG signing failed: {result.stderr}"
                }
                
        except Exception as e:
            return {"error": f"GPG test error: {str(e)}"}
    
    def setup_git_gpg_config(self, account_name: str, repo_path: Optional[Path] = None) -> Dict[str, Any]:
        """Setup git GPG configuration for an account."""
        config = self.config_manager.get_config()
        account = config.accounts.get(account_name)
        
        if not account or not account.gpg_key_id:
            return {"error": "No GPG key configured for this account"}
        
        if repo_path is None:
            repo_path = Path.cwd()
        
        try:
            # Set git GPG configuration
            cmds = [
                ['git', 'config', 'user.signingkey', account.gpg_key_id],
                ['git', 'config', 'commit.gpgsign', 'true'],
                ['git', 'config', 'tag.gpgsign', 'true']
            ]
            
            for cmd in cmds:
                subprocess.run(cmd, cwd=repo_path, check=True, capture_output=True)
            
            return {
                "success": True,
                "message": f"Git GPG configuration set for account '{account_name}'"
            }
            
        except subprocess.CalledProcessError as e:
            return {"error": f"Failed to setup git GPG config: {e.stderr}"}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}
    
    def import_gpg_key(self, key_file: Path, passphrase: Optional[str] = None) -> Dict[str, Any]:
        """Import GPG key from file."""
        if not key_file.exists():
            return {"error": f"Key file not found: {key_file}"}
        
        try:
            # Import the key
            cmd = ['gpg', '--import', str(key_file)]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            # Extract imported key ID
            key_id = self._extract_key_id(result.stdout + result.stderr)
            
            if key_id:
                return {
                    "success": True,
                    "key_id": key_id,
                    "message": "GPG key imported successfully"
                }
            else:
                return {
                    "success": True,
                    "message": "GPG key imported (could not extract key ID)"
                }
                
        except subprocess.CalledProcessError as e:
            return {"error": f"Failed to import GPG key: {e.stderr}"}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}
    
    def export_gpg_key(self, key_id: str, include_private: bool = False,
                       output_file: Optional[Path] = None) -> Dict[str, Any]:
        """Export GPG key to file."""
        try:
            if include_private:
                cmd = ['gpg', '--armor', '--export-secret-keys', key_id]
                suffix = '_private.asc'
            else:
                cmd = ['gpg', '--armor', '--export', key_id]
                suffix = '.asc'
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            
            if output_file is None:
                output_file = Path(f"{key_id}{suffix}")
            
            with open(output_file, 'w') as f:
                f.write(result.stdout)
            
            return {
                "success": True,
                "output_file": str(output_file),
                "message": f"GPG key exported to {output_file}"
            }
            
        except subprocess.CalledProcessError as e:
            return {"error": f"Failed to export GPG key: {e.stderr}"}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}
    
    def delete_gpg_key(self, key_id: str) -> Dict[str, Any]:
        """Delete GPG key from keyring."""
        try:
            # Delete secret key first
            cmd_secret = ['gpg', '--delete-secret-key', '--batch', '--yes', key_id]
            subprocess.run(cmd_secret, capture_output=True, text=True)
            
            # Then delete public key
            cmd_public = ['gpg', '--delete-key', '--batch', '--yes', key_id]
            subprocess.run(cmd_public, capture_output=True, text=True)
            
            return {
                "success": True,
                "message": f"GPG key {key_id} deleted successfully"
            }
            
        except subprocess.CalledProcessError as e:
            return {"error": f"Failed to delete GPG key: {e.stderr}"}
        except Exception as e:
            return {"error": f"Unexpected error: {str(e)}"}
    
    def get_github_gpg_keys(self, account_name: str) -> Dict[str, Any]:
        """Get GPG keys from GitHub API for an account."""
        from ..auth.github import GitHubAuth
        
        auth = GitHubAuth(self.config_manager)
        token = auth.get_token(account_name)
        
        if not token:
            return {"error": "No GitHub token available for this account"}
        
        try:
            # For now, return placeholder
            return {
                "keys": [],
                "message": "GitHub GPG key listing not yet implemented"
            }
            
        except Exception as e:
            return {"error": f"Failed to fetch GitHub GPG keys: {str(e)}"}
    
    def remove_gpg_key_from_github(self, account_name: str, key_id: int) -> Dict[str, Any]:
        """Remove GPG key from GitHub account."""
        try:
            # For now, return placeholder
            return {
                "success": False,
                "message": "GitHub GPG key removal not yet implemented"
            }
            
        except Exception as e:
            return {"error": f"Failed to remove GPG key from GitHub: {str(e)}"}