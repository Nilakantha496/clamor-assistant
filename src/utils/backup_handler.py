import zipfile
import tarfile
import json
import os
import shutil
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Callable
import threading
import schedule
import time

class BackupHandler:
    def __init__(self, backup_dir: str = "data/backups", 
                 retention_days: int = 30, max_backups: int = 50):
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        self.retention_days = retention_days
        self.max_backups = max_backups
        
        self.backup_schedule = {
            "daily": "02:00",  # 2 AM daily
            "weekly": "sunday@02:00",
            "monthly": "1@02:00"
        }
        
        self.running = False
        self.scheduler_thread = None
        
    def create_backup(self, backup_type: str = "manual", 
                     include_files: List[str] = None,
                     exclude_patterns: List[str] = None) -> Dict:
        """Create a backup"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"clamor_backup_{backup_type}_{timestamp}"
        backup_path = self.backup_dir / f"{backup_name}.zip"
        
        # Default files to include
        if include_files is None:
            include_files = [
                "config/",
                "data/user_profiles/",
                "data/command_history/",
                "data/voice_samples/",
                "models/"
            ]
        
        # Default patterns to exclude
        if exclude_patterns is None:
            exclude_patterns = [
                "*.tmp",
                "*.log",
                "*.cache",
                "__pycache__",
                ".git"
            ]
        
        try:
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                backup_info = {
                    "backup_name": backup_name,
                    "type": backup_type,
                    "created_at": datetime.now().isoformat(),
                    "files": [],
                    "total_size": 0,
                    "checksums": {}
                }
                
                # Add files to backup
                for include_pattern in include_files:
                    for file_path in self._expand_pattern(include_pattern, exclude_patterns):
                        if file_path.exists():
                            arcname = file_path.relative_to(Path.cwd())
                            zipf.write(file_path, arcname)
                            
                            # Calculate file info
                            file_stat = file_path.stat()
                            file_info = {
                                "path": str(arcname),
                                "size": file_stat.st_size,
                                "modified": datetime.fromtimestamp(file_stat.st_mtime).isoformat()
                            }
                            
                            # Calculate checksum
                            file_info["checksum"] = self._calculate_checksum(file_path)
                            backup_info["files"].append(file_info)
                            backup_info["total_size"] += file_stat.st_size
                            
                            backup_info["checksums"][str(arcname)] = file_info["checksum"]
                
                # Add backup metadata
                metadata_str = json.dumps(backup_info, indent=2)
                zipf.writestr("backup_metadata.json", metadata_str)
            
            # Calculate backup checksum
            backup_info["backup_checksum"] = self._calculate_checksum(backup_path)
            backup_info["backup_size"] = backup_path.stat().st_size
            
            # Save backup info separately
            info_file = self.backup_dir / f"{backup_name}.json"
            with open(info_file, 'w') as f:
                json.dump(backup_info, f, indent=2)
            
            # Clean up old backups
            self._cleanup_old_backups()
            
            return {
                "success": True,
                "backup_path": str(backup_path),
                "backup_info": backup_info,
                "message": f"Backup created: {backup_name}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _expand_pattern(self, pattern: str, exclude_patterns: List[str]) -> List[Path]:
        """Expand file pattern with exclusions"""
        base_path = Path.cwd()
        pattern_path = base_path / pattern
        
        files = []
        
        if pattern.endswith('/'):
            # Directory pattern
            if pattern_path.exists() and pattern_path.is_dir():
                for root, dirs, filenames in os.walk(pattern_path):
                    # Apply exclusions to directories
                    dirs[:] = [d for d in dirs if not self._matches_patterns(Path(root) / d, exclude_patterns)]
                    
                    for filename in filenames:
                        file_path = Path(root) / filename
                        if not self._matches_patterns(file_path, exclude_patterns):
                            files.append(file_path)
        else:
            # File pattern
            for file_path in base_path.glob(pattern):
                if file_path.exists() and not self._matches_patterns(file_path, exclude_patterns):
                    files.append(file_path)
        
        return files
    
    def _matches_patterns(self, file_path: Path, patterns: List[str]) -> bool:
        """Check if file matches any exclusion pattern"""
        for pattern in patterns:
            if file_path.match(pattern):
                return True
            if pattern in str(file_path):
                return True
        return False
    
    def _calculate_checksum(self, file_path: Path, algorithm: str = "md5") -> str:
        """Calculate file checksum"""
        hash_func = hashlib.new(algorithm)
        
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b''):
                    hash_func.update(chunk)
            return hash_func.hexdigest()
        except:
            return ""
    
    def restore_backup(self, backup_path: str, 
                      restore_location: str = None,
                      verify: bool = True) -> Dict:
        """Restore from backup"""
        backup_path_obj = Path(backup_path)
        
        if not backup_path_obj.exists():
            return {"error": f"Backup file not found: {backup_path}"}
        
        if restore_location is None:
            restore_location = Path.cwd()
        else:
            restore_location = Path(restore_location)
        
        try:
            # Extract backup
            with zipfile.ZipFile(backup_path_obj, 'r') as zipf:
                # Read backup metadata
                if "backup_metadata.json" in zipf.namelist():
                    metadata = json.loads(zipf.read("backup_metadata.json").decode())
                    
                    if verify:
                        # Verify backup integrity
                        verification = self._verify_backup(zipf, metadata)
                        if not verification.get("success", False):
                            return verification
                
                # Extract files
                zipf.extractall(restore_location)
                
                # Restore metadata
                backup_name = backup_path_obj.stem
                info_source = self.backup_dir / f"{backup_name}.json"
                if info_source.exists():
                    shutil.copy2(info_source, restore_location / "restore_info.json")
            
            return {
                "success": True,
                "restored_to": str(restore_location),
                "backup_file": backup_path,
                "message": "Backup restored successfully"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _verify_backup(self, zipf: zipfile.ZipFile, metadata: Dict) -> Dict:
        """Verify backup integrity"""
        verification_results = {
            "success": True,
            "verified_files": 0,
            "failed_files": [],
            "errors": []
        }
        
        try:
            for file_info in metadata.get("files", []):
                file_path = file_info["path"]
                expected_checksum = file_info.get("checksum")
                
                if file_path in zipf.namelist() and expected_checksum:
                    # Extract to temporary location and verify
                    with zipf.open(file_path) as f:
                        file_data = f.read()
                        actual_checksum = hashlib.md5(file_data).hexdigest()
                        
                        if actual_checksum == expected_checksum:
                            verification_results["verified_files"] += 1
                        else:
                            verification_results["failed_files"].append(file_path)
                            verification_results["errors"].append(
                                f"Checksum mismatch for {file_path}"
                            )
                            verification_results["success"] = False
            
            return verification_results
            
        except Exception as e:
            return {
                "success": False,
                "error": f"Verification failed: {str(e)}"
            }
    
    def list_backups(self) -> List[Dict]:
        """List all available backups"""
        backups = []
        
        for backup_file in self.backup_dir.glob("*.zip"):
            info_file = backup_file.with_suffix(".json")
            
            backup_info = {
                "name": backup_file.name,
                "path": str(backup_file),
                "size": backup_file.stat().st_size,
                "created": datetime.fromtimestamp(backup_file.stat().st_mtime).isoformat()
            }
            
            if info_file.exists():
                try:
                    with open(info_file, 'r') as f:
                        info_data = json.load(f)
                    backup_info.update(info_data)
                except:
                    pass
            
            backups.append(backup_info)
        
        # Sort by creation date (newest first)
        backups.sort(key=lambda x: x.get("created", ""), reverse=True)
        
        return backups
    
    def get_backup_info(self, backup_name: str) -> Dict:
        """Get detailed information about a backup"""
        backup_path = self.backup_dir / f"{backup_name}.zip"
        info_path = self.backup_dir / f"{backup_name}.json"
        
        if not backup_path.exists():
            return {"error": f"Backup not found: {backup_name}"}
        
        try:
            info = {
                "name": backup_name,
                "path": str(backup_path),
                "size": backup_path.stat().st_size,
                "created": datetime.fromtimestamp(backup_path.stat().st_mtime).isoformat()
            }
            
            if info_path.exists():
                with open(info_path, 'r') as f:
                    info_data = json.load(f)
                info.update(info_data)
            
            return info
            
        except Exception as e:
            return {
                "error": f"Error reading backup info: {str(e)}"
            }
    
    def delete_backup(self, backup_name: str) -> Dict:
        """Delete a backup"""
        backup_path = self.backup_dir / f"{backup_name}.zip"
        info_path = self.backup_dir / f"{backup_name}.json"
        
        try:
            if backup_path.exists():
                backup_path.unlink()
            
            if info_path.exists():
                info_path.unlink()
            
            return {
                "success": True,
                "message": f"Backup deleted: {backup_name}"
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def _cleanup_old_backups(self):
        """Clean up old backups based on retention policy"""
        backups = self.list_backups()
        
        if len(backups) <= self.max_backups:
            return
        
        # Sort by age (oldest first)
        backups.sort(key=lambda x: x.get("created", ""))
        
        # Keep most recent max_backups
        backups_to_delete = backups[:-self.max_backups]
        
        for backup in backups_to_delete:
            # Also delete backups older than retention_days
            backup_date = datetime.fromisoformat(backup["created"])
            age_days = (datetime.now() - backup_date).days
            
            if age_days > self.retention_days:
                self.delete_backup(Path(backup["path"]).stem)
    
    def start_scheduled_backups(self):
        """Start automatic backup scheduler"""
        if self.running:
            return
        
        self.running = True
        
        # Schedule backups
        schedule.every().day.at(self.backup_schedule["daily"]).do(
            lambda: self.create_backup("daily")
        )
        
        schedule.every().week.do(
            lambda: self.create_backup("weekly")
        )
        
        schedule.every().month.do(
            lambda: self.create_backup("monthly")
        )
        
        # Start scheduler in background thread
        def scheduler_loop():
            while self.running:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        
        self.scheduler_thread = threading.Thread(target=scheduler_loop, daemon=True)
        self.scheduler_thread.start()
        
        return {
            "success": True,
            "message": "Scheduled backups started",
            "schedule": self.backup_schedule
        }
    
    def stop_scheduled_backups(self):
        """Stop automatic backup scheduler"""
        self.running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)
        
        return {
            "success": True,
            "message": "Scheduled backups stopped"
        }
    
    def verify_all_backups(self) -> Dict:
        """Verify integrity of all backups"""
        backups = self.list_backups()
        verification_results = {
            "total_backups": len(backups),
            "verified": 0,
            "failed": 0,
            "results": []
        }
        
        for backup in backups:
            backup_path = backup["path"]
            
            try:
                with zipfile.ZipFile(backup_path, 'r') as zipf:
                    if "backup_metadata.json" in zipf.namelist():
                        metadata = json.loads(zipf.read("backup_metadata.json").decode())
                        verification = self._verify_backup(zipf, metadata)
                        
                        result = {
                            "backup": backup["name"],
                            "success": verification["success"],
                            "verified_files": verification.get("verified_files", 0),
                            "failed_files": verification.get("failed_files", [])
                        }
                        
                        if verification["success"]:
                            verification_results["verified"] += 1
                        else:
                            verification_results["failed"] += 1
                        
                        verification_results["results"].append(result)
            except Exception as e:
                verification_results["failed"] += 1
                verification_results["results"].append({
                    "backup": backup["name"],
                    "success": False,
                    "error": str(e)
                })
        
        return verification_results
    
    def get_backup_stats(self) -> Dict:
        """Get backup statistics"""
        backups = self.list_backups()
        
        if not backups:
            return {"message": "No backups found"}
        
        total_size = sum(b.get("size", 0) for b in backups)
        oldest = min(backups, key=lambda x: x.get("created", ""))
        newest = max(backups, key=lambda x: x.get("created", ""))
        
        # Group by type
        types = {}
        for backup in backups:
            backup_type = backup.get("type", "unknown")
            types[backup_type] = types.get(backup_type, 0) + 1
        
        return {
            "total_backups": len(backups),
            "total_size_bytes": total_size,
            "total_size_human": self._format_size(total_size),
            "oldest_backup": oldest.get("created"),
            "newest_backup": newest.get("created"),
            "backups_by_type": types,
            "retention_days": self.retention_days,
            "max_backups": self.max_backups,
            "scheduled_backups_active": self.running
        }
    
    def _format_size(self, size_bytes: int) -> str:
        """Format size in human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"
    
    def export_backup_catalog(self) -> str:
        """Export backup catalog as JSON"""
        backups = self.list_backups()
        catalog = {
            "exported_at": datetime.now().isoformat(),
            "backup_count": len(backups),
            "backups": backups
        }
        
        return json.dumps(catalog, indent=2)