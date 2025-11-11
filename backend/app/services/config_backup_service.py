"""
Configuration Backup Service
Backs up device configurations and stores them with version control
"""
import logging
import os
from typing import Dict, List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from uuid import UUID
import hashlib
import git

from app.db.models.device import Device
from app.discovery.ssh_discovery import SSHDiscovery
from app.core.security import decrypt_credential
from app.core.config import settings

logger = logging.getLogger(__name__)


class ConfigBackupService:
    """Service to backup and version device configurations"""
    
    def __init__(self, db: Session):
        self.db = db
        self.backup_path = settings.CONFIG_BACKUP_PATH
        self.repo = None
        
        # Initialize Git repository
        self._init_git_repo()
    
    def _init_git_repo(self):
        """Initialize Git repository for config versioning"""
        try:
            if not os.path.exists(self.backup_path):
                os.makedirs(self.backup_path, exist_ok=True)
            
            # Check if already a git repo
            if os.path.exists(os.path.join(self.backup_path, ".git")):
                self.repo = git.Repo(self.backup_path)
            else:
                # Initialize new repo
                self.repo = git.Repo.init(self.backup_path)
                logger.info(f"Initialized Git repository at {self.backup_path}")
        
        except Exception as e:
            logger.error(f"Error initializing Git repository: {str(e)}")
            self.repo = None
    
    def backup_device_config(
        self,
        device_id: UUID,
        username: str = None,
        password: str = None,
        enable_password: str = None
    ) -> Dict:
        """
        Backup configuration for a specific device
        """
        result = {
            "success": False,
            "device_id": str(device_id),
            "message": None,
            "config_hash": None,
            "changed": False,
            "backup_file": None
        }
        
        # Get device
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            result["message"] = "Device not found"
            return result
        
        # Get credentials if not provided
        if not username or not password:
            if device.credentials_id:
                from app.db.models.credential import Credential
                credential = self.db.query(Credential).filter(
                    Credential.id == device.credentials_id
                ).first()
                
                if credential:
                    username = credential.username
                    password = decrypt_credential(credential.password) if credential.password else None
                    enable_password = decrypt_credential(credential.enable_password) if credential.enable_password else None
        
        if not username or not password:
            result["message"] = "No credentials available"
            return result
        
        # Connect and retrieve configuration
        discovery = SSHDiscovery(device.ip_address, username, password, enable_password)
        
        try:
            if not discovery.connect():
                result["message"] = "Failed to connect to device"
                return result
            
            # Get running configuration
            config = discovery.get_config()
            
            if not config:
                result["message"] = "Failed to retrieve configuration"
                return result
            
            # Calculate hash
            config_hash = hashlib.sha256(config.encode()).hexdigest()
            
            # Create backup filename
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            safe_hostname = device.hostname.replace("/", "_").replace("\\", "_")
            filename = f"{safe_hostname}_{device.ip_address}_{timestamp}.conf"
            filepath = os.path.join(self.backup_path, safe_hostname, filename)
            
            # Create device directory
            device_dir = os.path.join(self.backup_path, safe_hostname)
            os.makedirs(device_dir, exist_ok=True)
            
            # Check if config has changed
            current_config_file = os.path.join(device_dir, "running-config.conf")
            changed = True
            
            if os.path.exists(current_config_file):
                with open(current_config_file, 'r') as f:
                    old_config = f.read()
                    old_hash = hashlib.sha256(old_config.encode()).hexdigest()
                    changed = (old_hash != config_hash)
            
            # Save configuration
            with open(filepath, 'w') as f:
                f.write(config)
            
            # Update current config
            with open(current_config_file, 'w') as f:
                f.write(config)
            
            # Git commit if repo exists and config changed
            if self.repo and changed:
                try:
                    self.repo.index.add([
                        os.path.join(safe_hostname, "running-config.conf"),
                        os.path.join(safe_hostname, filename)
                    ])
                    self.repo.index.commit(
                        f"Backup: {device.hostname} ({device.ip_address}) - {timestamp}"
                    )
                    logger.info(f"Committed config backup for {device.hostname}")
                except Exception as e:
                    logger.error(f"Error committing to Git: {str(e)}")
            
            result["success"] = True
            result["message"] = "Configuration backed up successfully"
            result["config_hash"] = config_hash
            result["changed"] = changed
            result["backup_file"] = filepath
            
        except Exception as e:
            result["message"] = f"Error: {str(e)}"
            logger.error(f"Error backing up config for {device.hostname}: {str(e)}")
        
        finally:
            discovery.disconnect()
        
        return result
    
    def backup_all_devices(self) -> Dict:
        """Backup configurations for all online devices"""
        result = {
            "total_devices": 0,
            "successful": 0,
            "failed": 0,
            "devices": []
        }
        
        # Get all online devices
        devices = self.db.query(Device).filter(
            Device.status == "online"
        ).all()
        
        result["total_devices"] = len(devices)
        
        for device in devices:
            backup_result = self.backup_device_config(device.id)
            
            if backup_result["success"]:
                result["successful"] += 1
            else:
                result["failed"] += 1
            
            result["devices"].append({
                "device_id": str(device.id),
                "hostname": device.hostname,
                "success": backup_result["success"],
                "message": backup_result["message"],
                "changed": backup_result.get("changed", False)
            })
        
        return result
    
    def get_config_history(self, device_id: UUID) -> List[Dict]:
        """Get configuration history for a device"""
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            return []
        
        safe_hostname = device.hostname.replace("/", "_").replace("\\", "_")
        device_dir = os.path.join(self.backup_path, safe_hostname)
        
        if not os.path.exists(device_dir):
            return []
        
        history = []
        
        # Get Git history if available
        if self.repo:
            try:
                commits = list(self.repo.iter_commits(
                    paths=os.path.join(safe_hostname, "running-config.conf")
                ))
                
                for commit in commits[:50]:  # Limit to 50 most recent
                    history.append({
                        "commit_hash": commit.hexsha,
                        "timestamp": datetime.fromtimestamp(commit.committed_date).isoformat(),
                        "message": commit.message,
                        "author": str(commit.author)
                    })
            except Exception as e:
                logger.error(f"Error getting Git history: {str(e)}")
        
        # Fallback: list backup files
        if not history:
            try:
                files = os.listdir(device_dir)
                conf_files = [f for f in files if f.endswith('.conf') and f != 'running-config.conf']
                conf_files.sort(reverse=True)
                
                for filename in conf_files[:50]:
                    filepath = os.path.join(device_dir, filename)
                    stat = os.stat(filepath)
                    
                    history.append({
                        "filename": filename,
                        "timestamp": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        "size": stat.st_size
                    })
            except Exception as e:
                logger.error(f"Error listing backup files: {str(e)}")
        
        return history
    
    def get_config_content(
        self,
        device_id: UUID,
        commit_hash: Optional[str] = None
    ) -> Optional[str]:
        """Get configuration content (current or specific version)"""
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            return None
        
        safe_hostname = device.hostname.replace("/", "_").replace("\\", "_")
        
        if commit_hash and self.repo:
            # Get specific version from Git
            try:
                commit = self.repo.commit(commit_hash)
                blob = commit.tree / safe_hostname / "running-config.conf"
                return blob.data_stream.read().decode('utf-8')
            except Exception as e:
                logger.error(f"Error getting config from Git: {str(e)}")
                return None
        else:
            # Get current version
            current_config_file = os.path.join(
                self.backup_path,
                safe_hostname,
                "running-config.conf"
            )
            
            if os.path.exists(current_config_file):
                with open(current_config_file, 'r') as f:
                    return f.read()
            
            return None
    
    def get_config_diff(
        self,
        device_id: UUID,
        old_commit: str,
        new_commit: str = "HEAD"
    ) -> Optional[str]:
        """Get diff between two configuration versions"""
        if not self.repo:
            return None
        
        device = self.db.query(Device).filter(Device.id == device_id).first()
        if not device:
            return None
        
        safe_hostname = device.hostname.replace("/", "_").replace("\\", "_")
        config_path = os.path.join(safe_hostname, "running-config.conf")
        
        try:
            diff = self.repo.git.diff(old_commit, new_commit, config_path)
            return diff
        except Exception as e:
            logger.error(f"Error getting config diff: {str(e)}")
            return None
    
    def restore_config(
        self,
        device_id: UUID,
        commit_hash: str,
        apply: bool = False
    ) -> Dict:
        """
        Restore configuration from backup
        If apply=True, push config to device (dangerous!)
        """
        result = {
            "success": False,
            "message": None,
            "config": None
        }
        
        # Get config content
        config = self.get_config_content(device_id, commit_hash)
        
        if not config:
            result["message"] = "Configuration not found"
            return result
        
        result["config"] = config
        
        if apply:
            # TODO: Implement config push to device
            # This is dangerous and should be carefully controlled
            result["message"] = "Config restore (apply mode) not yet implemented"
        else:
            result["success"] = True
            result["message"] = "Configuration retrieved successfully"
        
        return result
