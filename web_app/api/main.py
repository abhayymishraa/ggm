"""
FastAPI backend for GGM Web App
Provides REST API endpoints for all GGM operations
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import asyncio
import json
from pathlib import Path

# Import GGM core modules
from ggm.core.config import config_manager, GitHubAccount, FolderRule
from ggm.core.detector import FolderDetector, AccountSwitcher
from ggm.auth.github import GitHubAuth
from ggm.auth.ssh_manager import SSHManager
from ggm.auth.gpg_manager import GPGManager
# Interactive prompts not needed for web API

app = FastAPI(
    title="GGM Web API", description="GitHub Account Manager - Web API", version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for frontend (optional - create 'static' directory if needed)
# app.mount("/static", StaticFiles(directory="static"), name="static")


# Pydantic models for API
class AccountCreate(BaseModel):
    name: str
    username: str
    email: str
    is_default: bool = False
    ssh_key_path: Optional[str] = None
    gpg_key_id: Optional[str] = None


class AccountUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[str] = None
    is_default: Optional[bool] = None
    ssh_key_path: Optional[str] = None
    gpg_key_id: Optional[str] = None


class GPGKeyConfig(BaseModel):
    account_name: str
    key_type: str = "rsa"
    key_length: int = 4096
    name: str
    email: str
    comment: Optional[str] = None
    passphrase: Optional[str] = None
    expire_date: Optional[str] = None


class SSHKeyConfig(BaseModel):
    account_name: str
    key_type: str = "ed25519"
    key_length: Optional[int] = None
    passphrase: Optional[str] = None
    comment: Optional[str] = None


class FolderRuleCreate(BaseModel):
    pattern: str
    account_name: str
    priority: int = 10


class GitHubTokenRequest(BaseModel):
    account_name: str
    token: str


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)


manager = ConnectionManager()

# API Endpoints


@app.get("/")
async def root():
    return {"message": "GGM Web API", "version": "1.0.0"}


# Account Management
@app.get("/api/accounts", response_model=List[Dict[str, Any]])
async def list_accounts():
    """List all GitHub accounts"""
    try:
        accounts = config_manager.list_accounts()
        return [
            {
                "name": acc.name,
                "username": acc.username,
                "email": acc.email,
                "is_default": acc.is_default,
                "ssh_key_path": acc.ssh_key_path,
                "gpg_key_id": acc.gpg_key_id,
                "has_token": config_manager.get_github_token(acc.name) is not None,
            }
            for acc in accounts
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/accounts")
async def create_account(account: AccountCreate):
    """Create a new GitHub account"""
    try:
        # Check if account already exists
        existing_accounts = config_manager.list_accounts()
        if any(acc.name == account.name for acc in existing_accounts):
            raise HTTPException(status_code=400, detail="Account already exists")

        # Create account
        github_account = GitHubAccount(
            name=account.name,
            username=account.username,
            email=account.email,
            is_default=account.is_default,
            ssh_key_path=account.ssh_key_path,
            gpg_key_id=account.gpg_key_id,
        )

        config_manager.add_account(github_account)

        return {"message": "Account created successfully", "account": account.name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/accounts/{account_name}")
async def update_account(account_name: str, account: AccountUpdate):
    """Update an existing GitHub account"""
    try:
        # Get existing account
        accounts = config_manager.list_accounts()
        existing_account = None
        for acc in accounts:
            if acc.name == account_name:
                existing_account = acc
                break

        if not existing_account:
            raise HTTPException(status_code=404, detail="Account not found")

        # Update account
        updated_account = GitHubAccount(
            name=account_name,
            username=account.username or existing_account.username,
            email=account.email or existing_account.email,
            is_default=account.is_default
            if account.is_default is not None
            else existing_account.is_default,
            ssh_key_path=account.ssh_key_path or existing_account.ssh_key_path,
            gpg_key_id=account.gpg_key_id or existing_account.gpg_key_id,
        )

        config_manager.update_account(updated_account)

        return {"message": "Account updated successfully", "account": account_name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/accounts/{account_name}")
async def delete_account(account_name: str):
    """Delete a GitHub account"""
    try:
        config_manager.remove_account(account_name)
        return {"message": "Account deleted successfully", "account": account_name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# GPG Key Management
@app.get("/api/gpg/keys")
async def list_gpg_keys():
    """List all GPG keys"""
    try:
        gpg_manager = GPGManager()
        keys = gpg_manager.list_keys()
        return {"keys": keys}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/gpg/keys/generate")
async def generate_gpg_key(key_config: GPGKeyConfig):
    """Generate a new GPG key"""
    try:
        gpg_manager = GPGManager()

        # Start key generation (this would be async in real implementation)
        key_id = gpg_manager.generate_key(
            key_type=key_config.key_type,
            key_length=key_config.key_length,
            name=key_config.name,
            email=key_config.email,
            comment=key_config.comment,
            passphrase=key_config.passphrase,
            expire_date=key_config.expire_date,
        )

        # Update account with GPG key ID
        accounts = config_manager.list_accounts()
        for acc in accounts:
            if acc.name == key_config.account_name:
                acc.gpg_key_id = key_id
                config_manager.update_account(acc)
                break

        return {"message": "GPG key generated successfully", "key_id": key_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/gpg/keys/{key_id}")
async def delete_gpg_key(key_id: str):
    """Delete a GPG key"""
    try:
        gpg_manager = GPGManager()
        gpg_manager.delete_key(key_id)
        return {"message": "GPG key deleted successfully", "key_id": key_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/gpg/keys/{key_id}/test")
async def test_gpg_key(key_id: str):
    """Test a GPG key"""
    try:
        gpg_manager = GPGManager()
        test_result = gpg_manager.test_key(key_id)
        return {"key_id": key_id, "test_result": test_result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# SSH Key Management
@app.get("/api/ssh/keys")
async def list_ssh_keys():
    """List all SSH keys"""
    try:
        ssh_manager = SSHManager()
        keys = ssh_manager.list_keys()
        return {"keys": keys}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/ssh/keys/generate")
async def generate_ssh_key(key_config: SSHKeyConfig):
    """Generate a new SSH key"""
    try:
        ssh_manager = SSHManager()

        key_path = ssh_manager.generate_key(
            account_name=key_config.account_name,
            key_type=key_config.key_type,
            key_length=key_config.key_length,
            passphrase=key_config.passphrase,
            comment=key_config.comment,
        )

        # Update account with SSH key path
        accounts = config_manager.list_accounts()
        for acc in accounts:
            if acc.name == key_config.account_name:
                acc.ssh_key_path = key_path
                config_manager.update_account(acc)
                break

        return {"message": "SSH key generated successfully", "key_path": key_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/ssh/keys/test")
async def test_ssh_key(account_name: str):
    """Test SSH connection"""
    try:
        ssh_manager = SSHManager()
        test_result = ssh_manager.test_connection(account_name)
        return {"account": account_name, "test_result": test_result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# GitHub Authentication
@app.post("/api/github/token")
async def add_github_token(request: GitHubTokenRequest):
    """Add GitHub token for an account"""
    try:
        config_manager.set_github_token(request.account_name, request.token)
        return {"message": "Token added successfully", "account": request.account_name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/github/test/{account_name}")
async def test_github_auth(account_name: str):
    """Test GitHub authentication"""
    try:
        github_auth = GitHubAuth()
        test_result = github_auth.test_connection(account_name)
        return {"account": account_name, "test_result": test_result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/github/user/{account_name}")
async def get_github_user_info(account_name: str):
    """Get GitHub user information"""
    try:
        github_auth = GitHubAuth()
        user_info = github_auth.get_user_info(account_name)
        return {"account": account_name, "user_info": user_info}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Folder Rules Management
@app.get("/api/rules")
async def list_rules():
    """List all folder rules"""
    try:
        rules = config_manager.list_folder_rules()
        return [
            {
                "id": rule.id,
                "pattern": rule.pattern,
                "account_name": rule.account_name,
                "priority": rule.priority,
            }
            for rule in rules
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/rules")
async def create_rule(rule: FolderRuleCreate):
    """Create a new folder rule"""
    try:
        folder_rule = FolderRule(
            pattern=rule.pattern, account_name=rule.account_name, priority=rule.priority
        )
        config_manager.add_folder_rule(folder_rule)
        return {"message": "Rule created successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/rules/{rule_id}")
async def delete_rule(rule_id: str):
    """Delete a folder rule"""
    try:
        config_manager.remove_folder_rule(rule_id)
        return {"message": "Rule deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# System Status
@app.get("/api/status")
async def get_status():
    """Get current system status"""
    try:
        detector = FolderDetector()
        current_account = detector.detect_account(Path.cwd())

        return {
            "current_directory": str(Path.cwd()),
            "current_account": current_account.name if current_account else None,
            "total_accounts": len(config_manager.list_accounts()),
            "total_rules": len(config_manager.list_folder_rules()),
            "git_available": detector._check_git_available(),
            "gpg_available": detector._check_gpg_available(),
            "ssh_available": detector._check_ssh_available(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/switch/{account_name}")
async def switch_account(account_name: str):
    """Switch to a different account"""
    try:
        switcher = AccountSwitcher()
        success = switcher.switch_account(account_name)
        return {"account": account_name, "success": success}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# WebSocket for real-time updates
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            # Handle WebSocket messages
            await manager.send_personal_message(f"Received: {data}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# Background task for key generation progress
async def key_generation_progress_websocket(websocket: WebSocket, task_id: str):
    """Send key generation progress updates"""
    await manager.connect(websocket)
    try:
        # Simulate key generation progress
        for i in range(0, 101, 10):
            await asyncio.sleep(0.5)
            progress_data = {
                "task_id": task_id,
                "type": "key_generation",
                "progress": i,
                "status": "generating" if i < 100 else "completed",
            }
            await manager.send_personal_message(json.dumps(progress_data), websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
