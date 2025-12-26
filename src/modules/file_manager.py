import os
import shutil
import json
import hashlib
import mimetypes
from pathlib import Path, PurePath
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
import zipfile
import tarfile
import stat
import fnmatch

class AdvancedFileManager:
    def __init__(self, base_path: str = None):
        self.base_path = Path(base_path or Path.home())
        self.file_index = {}
        self.index_file = "data/file_index.json"
        self.trash_dir = self.base_path / ".clamor_trash"
        
        # Create trash directory
        self.trash_dir.mkdir(exist_ok=True)
        
        # Load file index
        self._load_index()
    
    def _load_index(self):
        """Load file index from disk"""
        try:
            if os.path.exists(self.index_file):
                with open(self.index_file, 'r') as f:
                    self.file_index = json.load(f)
        except Exception as e:
            print(f"Error loading file index: {e}")
            self.file_index = {}
    
    def _save_index(self):
        """Save file index to disk"""
        try:
            with open(self.index_file, 'w') as f:
                json.dump(self.file_index, f, indent=2)
        except Exception as e:
            print(f"Error saving file index: {e}")
    
    def normalize_path(self, path: str) -> Path:
        """Normalize path relative to base directory"""
        # Expand user directory and environment variables
        expanded = os.path.expanduser(os.path.expandvars(path))
        
        # Convert to Path object
        path_obj = Path(expanded)
        
        # If relative path, make it relative to base_path
        if not path_obj.is_absolute():
            path_obj = self.base_path / path_obj
        
        return path_obj.resolve()
    
    def list_directory(self, path: str = ".", recursive: bool = False, 
                      pattern: str = None) -> Dict[str, List[Dict]]:
        """List directory contents with detailed information"""
        dir_path = self.normalize_path(path)
        
        if not dir_path.exists():
            return {"error": f"Directory does not exist: {dir_path}"}
        
        if not dir_path.is_dir():
            return {"error": f"Path is not a directory: {dir_path}"}
        
        items = []
        
        try:
            for item in dir_path.iterdir():
                # Apply pattern filter if provided
                if pattern and not fnmatch.fnmatch(item.name, pattern):
                    continue
                
                try:
                    stat_info = item.stat()
                    
                    item_info = {
                        'name': item.name,
                        'path': str(item),
                        'is_dir': item.is_dir(),
                        'is_file': item.is_file(),
                        'is_symlink': item.is_symlink(),
                        'size': stat_info.st_size if item.is_file() else None,
                        'created': datetime.fromtimestamp(stat_info.st_ctime).isoformat(),
                        'modified': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                        'accessed': datetime.fromtimestamp(stat_info.st_atime).isoformat(),
                        'permissions': oct(stat_info.st_mode)[-3:],
                        'owner': stat_info.st_uid,
                        'group': stat_info.st_gid
                    }
                    
                    # Add file type
                    if item.is_file():
                        item_info['type'] = self._get_file_type(item)
                        item_info['mime_type'] = mimetypes.guess_type(str(item))[0]
                    
                    items.append(item_info)
                    
                    # Recursive listing
                    if recursive and item.is_dir():
                        sub_items = self.list_directory(str(item), recursive=True, pattern=pattern)
                        if 'items' in sub_items:
                            items.extend(sub_items['items'])
                            
                except (PermissionError, OSError) as e:
                    items.append({
                        'name': item.name,
                        'path': str(item),
                        'error': str(e),
                        'permission_denied': True
                    })
        
        except Exception as e:
            return {"error": str(e)}
        
        # Sort: directories first, then by name
        items.sort(key=lambda x: (not x.get('is_dir', False), x['name'].lower()))
        
        return {
            'path': str(dir_path),
            'parent': str(dir_path.parent),
            'total_items': len(items),
            'total_size': sum(item.get('size', 0) for item in items if item.get('size')),
            'items': items
        }
    
    def _get_file_type(self, file_path: Path) -> str:
        """Determine file type based on extension and content"""
        # Common file categories
        extensions = {
            'image': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'],
            'video': ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv', '.webm'],
            'audio': ['.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a'],
            'document': ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt'],
            'spreadsheet': ['.xls', '.xlsx', '.csv', '.ods'],
            'presentation': ['.ppt', '.pptx', '.odp'],
            'archive': ['.zip', '.tar', '.gz', '.rar', '.7z'],
            'code': ['.py', '.js', '.java', '.cpp', '.html', '.css', '.json', '.xml']
        }
        
        suffix = file_path.suffix.lower()
        
        for category, exts in extensions.items():
            if suffix in exts:
                return category
        
        return 'unknown'
    
    def create_file(self, path: str, content: str = "", overwrite: bool = False) -> Dict:
        """Create a new file"""
        file_path = self.normalize_path(path)
        
        try:
            # Check if file exists
            if file_path.exists() and not overwrite:
                return {"error": f"File already exists: {file_path}"}
            
            # Create parent directories if needed
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write content
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # Update index
            self._update_file_index(file_path)
            
            return {
                "success": True,
                "path": str(file_path),
                "size": len(content),
                "created": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def create_directory(self, path: str, parents: bool = True) -> Dict:
        """Create a new directory"""
        dir_path = self.normalize_path(path)
        
        try:
            if dir_path.exists():
                return {"error": f"Directory already exists: {dir_path}"}
            
            dir_path.mkdir(parents=parents, exist_ok=True)
            
            return {
                "success": True,
                "path": str(dir_path),
                "created": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def read_file(self, path: str, encoding: str = "utf-8", 
                  limit_bytes: int = None) -> Dict:
        """Read file contents"""
        file_path = self.normalize_path(path)
        
        try:
            if not file_path.exists():
                return {"error": f"File does not exist: {file_path}"}
            
            if not file_path.is_file():
                return {"error": f"Path is not a file: {file_path}"}
            
            # Check file size
            file_size = file_path.stat().st_size
            
            if limit_bytes and file_size > limit_bytes:
                return {
                    "error": f"File too large ({file_size} bytes). Limit is {limit_bytes} bytes.",
                    "size": file_size,
                    "truncated": True
                }
            
            # Read file
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    content = f.read()
            except UnicodeDecodeError:
                # Try binary read
                with open(file_path, 'rb') as f:
                    content = f.read()
                    return {
                        "success": True,
                        "path": str(file_path),
                        "size": len(content),
                        "binary": True,
                        "content_preview": f"[Binary data - {len(content)} bytes]"
                    }
            
            # Update index
            self._update_file_index(file_path)
            
            return {
                "success": True,
                "path": str(file_path),
                "size": len(content),
                "content": content,
                "encoding": encoding,
                "modified": datetime.fromtimestamp(file_path.stat().st_mtime).isoformat()
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def move_file(self, source: str, destination: str, overwrite: bool = False) -> Dict:
        """Move file or directory"""
        source_path = self.normalize_path(source)
        dest_path = self.normalize_path(destination)
        
        try:
            if not source_path.exists():
                return {"error": f"Source does not exist: {source_path}"}
            
            # If destination exists and is a directory, move into it
            if dest_path.exists() and dest_path.is_dir():
                dest_path = dest_path / source_path.name
            
            # Check if destination exists
            if dest_path.exists() and not overwrite:
                return {"error": f"Destination already exists: {dest_path}"}
            
            # Move the file/directory
            shutil.move(str(source_path), str(dest_path))
            
            # Update index
            self._remove_from_index(source_path)
            self._update_file_index(dest_path)
            
            return {
                "success": True,
                "source": str(source_path),
                "destination": str(dest_path),
                "operation": "moved",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def copy_file(self, source: str, destination: str, overwrite: bool = False) -> Dict:
        """Copy file or directory"""
        source_path = self.normalize_path(source)
        dest_path = self.normalize_path(destination)
        
        try:
            if not source_path.exists():
                return {"error": f"Source does not exist: {source_path}"}
            
            # If destination exists and is a directory, copy into it
            if dest_path.exists() and dest_path.is_dir():
                dest_path = dest_path / source_path.name
            
            # Check if destination exists
            if dest_path.exists() and not overwrite:
                return {"error": f"Destination already exists: {dest_path}"}
            
            # Copy file or directory
            if source_path.is_file():
                shutil.copy2(str(source_path), str(dest_path))
            else:
                shutil.copytree(str(source_path), str(dest_path), 
                              dirs_exist_ok=overwrite)
            
            # Update index
            self._update_file_index(dest_path)
            
            return {
                "success": True,
                "source": str(source_path),
                "destination": str(dest_path),
                "operation": "copied",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def delete_file(self, path: str, permanent: bool = False) -> Dict:
        """Delete file or directory (move to trash by default)"""
        target_path = self.normalize_path(path)
        
        try:
            if not target_path.exists():
                return {"error": f"Path does not exist: {target_path}"}
            
            if permanent:
                # Permanent deletion
                if target_path.is_file():
                    target_path.unlink()
                else:
                    shutil.rmtree(target_path)
                
                operation = "permanently deleted"
            else:
                # Move to trash
                trash_path = self.trash_dir / target_path.relative_to(self.base_path)
                trash_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Add timestamp to avoid name conflicts
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                trash_path = trash_path.with_name(f"{trash_path.name}_{timestamp}")
                
                shutil.move(str(target_path), str(trash_path))
                operation = "moved to trash"
            
            # Update index
            self._remove_from_index(target_path)
            
            return {
                "success": True,
                "path": str(target_path),
                "operation": operation,
                "timestamp": datetime.now().isoformat(),
                "permanent": permanent
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def rename_file(self, path: str, new_name: str) -> Dict:
        """Rename file or directory"""
        target_path = self.normalize_path(path)
        new_path = target_path.parent / new_name
        
        try:
            if not target_path.exists():
                return {"error": f"Path does not exist: {target_path}"}
            
            if new_path.exists():
                return {"error": f"New name already exists: {new_path}"}
            
            target_path.rename(new_path)
            
            # Update index
            self._remove_from_index(target_path)
            self._update_file_index(new_path)
            
            return {
                "success": True,
                "old_path": str(target_path),
                "new_path": str(new_path),
                "operation": "renamed",
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def search_files(self, query: str, search_path: str = ".", 
                    recursive: bool = True, case_sensitive: bool = False) -> List[Dict]:
        """Search for files by name or content"""
        start_path = self.normalize_path(search_path)
        results = []
        
        if not start_path.exists():
            return [{"error": f"Search path does not exist: {start_path}"}]
        
        query_lower = query if case_sensitive else query.lower()
        
        try:
            for root, dirs, files in os.walk(start_path):
                # Check directory names
                for dir_name in dirs:
                    if not case_sensitive:
                        dir_name_lower = dir_name.lower()
                        if query_lower in dir_name_lower:
                            dir_path = Path(root) / dir_name
                            results.append({
                                'type': 'directory',
                                'path': str(dir_path),
                                'name': dir_name,
                                'match_type': 'name'
                            })
                
                # Check file names and contents
                for file_name in files:
                    file_path = Path(root) / file_name
                    
                    # Check file name
                    file_name_check = file_name if case_sensitive else file_name.lower()
                    name_match = query_lower in file_name_check
                    
                    # Check file content (for text files)
                    content_match = False
                    if not name_match and file_path.is_file():
                        try:
                            # Try to read as text
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                content = f.read(100000)  # Read first 100KB
                                if not case_sensitive:
                                    content = content.lower()
                                if query_lower in content:
                                    content_match = True
                        except:
                            pass
                    
                    if name_match or content_match:
                        results.append({
                            'type': 'file',
                            'path': str(file_path),
                            'name': file_name,
                            'match_type': 'name' if name_match else 'content',
                            'size': file_path.stat().st_size if file_path.exists() else None
                        })
                
                # If not recursive, break after first level
                if not recursive:
                    break
        
        except Exception as e:
            results.append({"error": str(e)})
        
        return results
    
    def get_file_info(self, path: str) -> Dict:
        """Get detailed information about a file"""
        file_path = self.normalize_path(path)
        
        try:
            if not file_path.exists():
                return {"error": f"File does not exist: {file_path}"}
            
            stat_info = file_path.stat()
            
            info = {
                'path': str(file_path),
                'name': file_path.name,
                'parent': str(file_path.parent),
                'exists': True,
                'is_file': file_path.is_file(),
                'is_dir': file_path.is_dir(),
                'is_symlink': file_path.is_symlink(),
                'size': stat_info.st_size,
                'size_human': self._format_size(stat_info.st_size),
                'created': datetime.fromtimestamp(stat_info.st_ctime).isoformat(),
                'modified': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                'accessed': datetime.fromtimestamp(stat_info.st_atime).isoformat(),
                'permissions': oct(stat_info.st_mode)[-3:],
                'owner': stat_info.st_uid,
                'group': stat_info.st_gid
            }
            
            # Add file-specific info
            if file_path.is_file():
                info.update({
                    'extension': file_path.suffix,
                    'mime_type': mimetypes.guess_type(str(file_path))[0],
                    'md5_hash': self._calculate_hash(file_path, 'md5'),
                    'sha256_hash': self._calculate_hash(file_path, 'sha256')
                })
            
            # Update index
            self._update_file_index(file_path)
            
            return info
            
        except Exception as e:
            return {"error": str(e)}
    
    def _calculate_hash(self, file_path: Path, algorithm: str = 'md5') -> str:
        """Calculate file hash"""
        hash_func = getattr(hashlib, algorithm)()
        
        try:
            with open(file_path, 'rb') as f:
                # Read in chunks for large files
                for chunk in iter(lambda: f.read(4096), b''):
                    hash_func.update(chunk)
            return hash_func.hexdigest()
        except:
            return ""
    
    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"
    
    def _update_file_index(self, file_path: Path):
        """Update file index with file information"""
        try:
            if file_path.exists():
                stat_info = file_path.stat()
                
                self.file_index[str(file_path)] = {
                    'path': str(file_path),
                    'name': file_path.name,
                    'size': stat_info.st_size,
                    'modified': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                    'accessed': datetime.fromtimestamp(stat_info.st_atime).isoformat(),
                    'indexed_at': datetime.now().isoformat()
                }
                
                self._save_index()
        except:
            pass
    
    def _remove_from_index(self, file_path: Path):
        """Remove file from index"""
        file_path_str = str(file_path)
        if file_path_str in self.file_index:
            del self.file_index[file_path_str]
            self._save_index()
    
    def create_archive(self, paths: List[str], archive_path: str, 
                      format: str = 'zip') -> Dict:
        """Create archive from files/directories"""
        archive_path_obj = self.normalize_path(archive_path)
        
        try:
            # Ensure archive has correct extension
            if format == 'zip' and not archive_path_obj.suffix == '.zip':
                archive_path_obj = archive_path_obj.with_suffix('.zip')
            elif format == 'tar' and not archive_path_obj.suffix in ['.tar', '.gz']:
                archive_path_obj = archive_path_obj.with_suffix('.tar.gz')
            
            # Normalize source paths
            source_paths = [self.normalize_path(p) for p in paths]
            
            # Create archive
            if format == 'zip':
                with zipfile.ZipFile(archive_path_obj, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for source_path in source_paths:
                        if source_path.is_file():
                            zipf.write(source_path, source_path.name)
                        elif source_path.is_dir():
                            for root, dirs, files in os.walk(source_path):
                                for file in files:
                                    file_path = Path(root) / file
                                    arcname = file_path.relative_to(source_path.parent)
                                    zipf.write(file_path, arcname)
            elif format == 'tar':
                with tarfile.open(archive_path_obj, 'w:gz') as tar:
                    for source_path in source_paths:
                        tar.add(source_path, arcname=source_path.name)
            
            return {
                "success": True,
                "archive_path": str(archive_path_obj),
                "format": format,
                "source_files": [str(p) for p in source_paths],
                "size": archive_path_obj.stat().st_size,
                "created": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def extract_archive(self, archive_path: str, extract_to: str = None) -> Dict:
        """Extract archive file"""
        archive_path_obj = self.normalize_path(archive_path)
        
        try:
            if not archive_path_obj.exists():
                return {"error": f"Archive does not exist: {archive_path_obj}"}
            
            # Determine extraction directory
            if extract_to:
                extract_dir = self.normalize_path(extract_to)
            else:
                extract_dir = archive_path_obj.parent / archive_path_obj.stem
            
            extract_dir.mkdir(parents=True, exist_ok=True)
            
            # Extract based on archive type
            if zipfile.is_zipfile(archive_path_obj):
                with zipfile.ZipFile(archive_path_obj, 'r') as zipf:
                    zipf.extractall(extract_dir)
            elif tarfile.is_tarfile(archive_path_obj):
                with tarfile.open(archive_path_obj, 'r:*') as tar:
                    tar.extractall(extract_dir)
            else:
                return {"error": "Unsupported archive format"}
            
            return {
                "success": True,
                "archive_path": str(archive_path_obj),
                "extracted_to": str(extract_dir),
                "extracted_files": len(list(extract_dir.rglob('*'))),
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def get_disk_usage(self, path: str = ".") -> Dict:
        """Get disk usage information"""
        target_path = self.normalize_path(path)
        
        try:
            if not target_path.exists():
                return {"error": f"Path does not exist: {target_path}"}
            
            # Get disk usage
            usage = shutil.disk_usage(target_path)
            
            return {
                "path": str(target_path),
                "total_gb": usage.total / (1024**3),
                "used_gb": usage.used / (1024**3),
                "free_gb": usage.free / (1024**3),
                "percent_used": (usage.used / usage.total) * 100,
                "percent_free": (usage.free / usage.total) * 100,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {"error": str(e)}