import subprocess
import os
import sys
import platform
import json
from pathlib import Path
from typing import Dict, List, Optional, Any
import psutil
import winreg  # Windows only
import plistlib  # macOS only

class ApplicationLauncher:
    def __init__(self):
        self.os_type = platform.system()
        self.applications = {}
        self.running_apps = {}
        self.config_file = "data/applications.json"
        
        self._load_applications()
        self._scan_installed_apps()
    
    def _load_applications(self):
        """Load application configurations"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    self.applications = json.load(f)
        except Exception as e:
            print(f"Error loading applications: {e}")
            self.applications = {}
    
    def _save_applications(self):
        """Save application configurations"""
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            with open(self.config_file, 'w') as f:
                json.dump(self.applications, f, indent=2)
        except Exception as e:
            print(f"Error saving applications: {e}")
    
    def _scan_installed_apps(self):
        """Scan for installed applications based on OS"""
        if self.os_type == 'Windows':
            self._scan_windows_apps()
        elif self.os_type == 'Darwin':
            self._scan_mac_apps()
        elif self.os_type == 'Linux':
            self._scan_linux_apps()
    
    def _scan_windows_apps(self):
        """Scan Windows installed applications from registry"""
        try:
            # Common registry paths for installed apps
            registry_paths = [
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
                (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
                (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall")
            ]
            
            for hive, path in registry_paths:
                try:
                    key = winreg.OpenKey(hive, path)
                    i = 0
                    while True:
                        try:
                            subkey_name = winreg.EnumKey(key, i)
                            subkey = winreg.OpenKey(key, subkey_name)
                            
                            try:
                                app_name = winreg.QueryValueEx(subkey, "DisplayName")[0]
                                app_exe = None
                                
                                # Try to get executable path
                                try:
                                    app_exe = winreg.QueryValueEx(subkey, "DisplayIcon")[0]
                                    if app_exe and ',' in app_exe:
                                        app_exe = app_exe.split(',')[0]
                                except:
                                    pass
                                
                                if app_name and app_exe and os.path.exists(app_exe):
                                    self.applications[app_name.lower()] = {
                                        'name': app_name,
                                        'path': app_exe,
                                        'type': 'windows_app',
                                        'category': 'application'
                                    }
                            except:
                                pass
                            
                            winreg.CloseKey(subkey)
                            i += 1
                        except OSError:
                            break
                    winreg.CloseKey(key)
                except:
                    pass
        
        except Exception as e:
            print(f"Error scanning Windows apps: {e}")
    
    def _scan_mac_apps(self):
        """Scan macOS applications"""
        try:
            # Common macOS application directories
            app_dirs = [
                '/Applications',
                os.path.expanduser('~/Applications'),
                '/System/Applications'
            ]
            
            for app_dir in app_dirs:
                if os.path.exists(app_dir):
                    for item in os.listdir(app_dir):
                        if item.endswith('.app'):
                            app_path = os.path.join(app_dir, item)
                            app_name = item[:-4]  # Remove .app extension
                            
                            self.applications[app_name.lower()] = {
                                'name': app_name,
                                'path': app_path,
                                'type': 'mac_app',
                                'category': 'application'
                            }
        except Exception as e:
            print(f"Error scanning macOS apps: {e}")
    
    def _scan_linux_apps(self):
        """Scan Linux applications from .desktop files"""
        try:
            # Common .desktop file locations
            desktop_dirs = [
                '/usr/share/applications',
                os.path.expanduser('~/.local/share/applications'),
                '/usr/local/share/applications'
            ]
            
            for desktop_dir in desktop_dirs:
                if os.path.exists(desktop_dir):
                    for file in os.listdir(desktop_dir):
                        if file.endswith('.desktop'):
                            file_path = os.path.join(desktop_dir, file)
                            
                            try:
                                with open(file_path, 'r', encoding='utf-8') as f:
                                    content = f.read()
                                
                                # Parse .desktop file
                                name = None
                                exec_cmd = None
                                
                                for line in content.split('\n'):
                                    line = line.strip()
                                    if line.startswith('Name='):
                                        name = line.split('=', 1)[1]
                                    elif line.startswith('Exec='):
                                        exec_cmd = line.split('=', 1)[1]
                                        # Remove % parameters
                                        exec_cmd = exec_cmd.split('%')[0].strip()
                                
                                if name and exec_cmd:
                                    self.applications[name.lower()] = {
                                        'name': name,
                                        'command': exec_cmd,
                                        'type': 'linux_app',
                                        'category': 'application',
                                        'desktop_file': file_path
                                    }
                            except:
                                pass
        except Exception as e:
            print(f"Error scanning Linux apps: {e}")
    
    def launch_application(self, app_name: str, args: List[str] = None) -> Dict:
        """Launch an application"""
        app_key = app_name.lower()
        
        # First check custom applications
        if app_key in self.applications:
            app_info = self.applications[app_key]
            
            try:
                if self.os_type == 'Windows':
                    # Windows
                    cmd = [app_info.get('path', app_name)]
                    if args:
                        cmd.extend(args)
                    
                    # Use shell to handle .exe files
                    process = subprocess.Popen(
                        cmd,
                        shell=True,
                        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP
                    )
                    
                elif self.os_type == 'Darwin':
                    # macOS
                    if app_info.get('type') == 'mac_app':
                        # Open .app bundle
                        cmd = ['open', '-a', app_info['path']]
                        if args:
                            cmd.append('--args')
                            cmd.extend(args)
                    else:
                        cmd = [app_info.get('command', app_name)]
                        if args:
                            cmd.extend(args)
                    
                    process = subprocess.Popen(cmd)
                    
                else:
                    # Linux
                    cmd = app_info.get('command', app_name).split()
                    if args:
                        cmd.extend(args)
                    
                    process = subprocess.Popen(cmd)
                
                # Store process info
                self.running_apps[process.pid] = {
                    'name': app_info['name'],
                    'process': process,
                    'started': self._get_current_time(),
                    'pid': process.pid
                }
                
                return {
                    'success': True,
                    'application': app_info['name'],
                    'pid': process.pid,
                    'message': f"Launched {app_info['name']}"
                }
                
            except Exception as e:
                return {
                    'success': False,
                    'error': str(e),
                    'application': app_name
                }
        
        # If not found in config, try to launch directly
        try:
            cmd = [app_name]
            if args:
                cmd.extend(args)
            
            process = subprocess.Popen(cmd, shell=True)
            
            self.running_apps[process.pid] = {
                'name': app_name,
                'process': process,
                'started': self._get_current_time(),
                'pid': process.pid
            }
            
            return {
                'success': True,
                'application': app_name,
                'pid': process.pid,
                'message': f"Launched {app_name}"
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'application': app_name
            }
    
    def close_application(self, app_name: str = None, pid: int = None) -> Dict:
        """Close an application by name or PID"""
        try:
            if pid:
                # Close by PID
                if pid in self.running_apps:
                    process = self.running_apps[pid]['process']
                    process.terminate()
                    process.wait(timeout=5)
                    
                    del self.running_apps[pid]
                    
                    return {
                        'success': True,
                        'pid': pid,
                        'message': f"Closed application with PID {pid}"
                    }
            elif app_name:
                # Close by name
                app_key = app_name.lower()
                pids_to_close = []
                
                # Find processes by name
                for proc in psutil.process_iter(['pid', 'name']):
                    try:
                        if app_key in proc.info['name'].lower():
                            pids_to_close.append(proc.info['pid'])
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                
                # Also check our running apps
                for pid, info in list(self.running_apps.items()):
                    if app_key in info['name'].lower():
                        if pid not in pids_to_close:
                            pids_to_close.append(pid)
                
                # Close all found processes
                closed_pids = []
                for pid in pids_to_close:
                    try:
                        if pid in self.running_apps:
                            self.running_apps[pid]['process'].terminate()
                            del self.running_apps[pid]
                        else:
                            process = psutil.Process(pid)
                            process.terminate()
                        
                        closed_pids.append(pid)
                    except:
                        pass
                
                return {
                    'success': True,
                    'application': app_name,
                    'closed_pids': closed_pids,
                    'message': f"Closed {len(closed_pids)} instances of {app_name}"
                }
            
            return {
                'success': False,
                'error': 'No application name or PID provided'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def get_running_applications(self) -> List[Dict]:
        """Get list of running applications"""
        running = []
        
        # Get from our tracking
        for pid, info in self.running_apps.items():
            running.append({
                'name': info['name'],
                'pid': pid,
                'started': info['started'],
                'status': 'tracked'
            })
        
        # Also get from system
        try:
            for proc in psutil.process_iter(['pid', 'name', 'create_time']):
                try:
                    # Skip system processes
                    if proc.info['name'] and proc.info['name'].endswith(('.exe', '.app', '')):
                        # Check if already in list
                        if not any(r['pid'] == proc.info['pid'] for r in running):
                            running.append({
                                'name': proc.info['name'],
                                'pid': proc.info['pid'],
                                'started': proc.info['create_time'],
                                'status': 'system'
                            })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
        except Exception as e:
            print(f"Error getting running processes: {e}")
        
        return sorted(running, key=lambda x: x.get('started', 0), reverse=True)
    
    def add_application(self, name: str, path: str, category: str = None) -> Dict:
        """Add a custom application to the launcher"""
        app_key = name.lower()
        
        self.applications[app_key] = {
            'name': name,
            'path': path,
            'type': 'custom',
            'category': category or 'application',
            'added': self._get_current_time()
        }
        
        self._save_applications()
        
        return {
            'success': True,
            'application': name,
            'message': f"Added {name} to application launcher"
        }
    
    def remove_application(self, name: str) -> Dict:
        """Remove an application from the launcher"""
        app_key = name.lower()
        
        if app_key in self.applications:
            del self.applications[app_key]
            self._save_applications()
            
            return {
                'success': True,
                'application': name,
                'message': f"Removed {name} from application launcher"
            }
        
        return {
            'success': False,
            'error': f"Application {name} not found"
        }
    
    def search_applications(self, query: str) -> List[Dict]:
        """Search for applications by name"""
        query_lower = query.lower()
        results = []
        
        for app_key, app_info in self.applications.items():
            if query_lower in app_key or query_lower in app_info.get('name', '').lower():
                results.append(app_info)
        
        # Also search system processes
        try:
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    if query_lower in proc.info['name'].lower():
                        results.append({
                            'name': proc.info['name'],
                            'pid': proc.info['pid'],
                            'type': 'running_process',
                            'category': 'system'
                        })
                except:
                    pass
        except:
            pass
        
        return results[:20]  # Limit results
    
    def get_application_info(self, name: str) -> Dict:
        """Get detailed information about an application"""
        app_key = name.lower()
        
        if app_key in self.applications:
            app_info = self.applications[app_key].copy()
            
            # Check if application is running
            is_running = False
            for pid, info in self.running_apps.items():
                if info['name'].lower() == app_key:
                    is_running = True
                    app_info['running'] = {
                        'pid': pid,
                        'started': info['started']
                    }
                    break
            
            app_info['is_running'] = is_running
            
            # Check if path exists
            if 'path' in app_info:
                app_info['path_exists'] = os.path.exists(app_info['path'])
            
            return app_info
        
        # Try to find in running processes
        running_info = None
        for proc in psutil.process_iter(['pid', 'name', 'memory_info', 'cpu_percent']):
            try:
                if name.lower() in proc.info['name'].lower():
                    running_info = {
                        'name': proc.info['name'],
                        'pid': proc.info['pid'],
                        'memory_mb': proc.info['memory_info'].rss / (1024 * 1024) if proc.info.get('memory_info') else None,
                        'cpu_percent': proc.info.get('cpu_percent'),
                        'status': 'running'
                    }
                    break
            except:
                pass
        
        if running_info:
            return running_info
        
        return {
            'success': False,
            'error': f"Application {name} not found"
        }
    
    def create_shortcut(self, app_name: str, shortcut_path: str) -> Dict:
        """Create a shortcut to an application"""
        app_key = app_name.lower()
        
        if app_key not in self.applications:
            return {
                'success': False,
                'error': f"Application {app_name} not found"
            }
        
        app_info = self.applications[app_key]
        
        try:
            shortcut_path_obj = Path(shortcut_path)
            
            if self.os_type == 'Windows':
                # Create Windows shortcut (.lnk)
                import pythoncom
                from win32com.client import Dispatch
                
                shell = Dispatch('WScript.Shell')
                shortcut = shell.CreateShortCut(str(shortcut_path_obj.with_suffix('.lnk')))
                shortcut.TargetPath = app_info['path']
                shortcut.save()
                
            elif self.os_type == 'Darwin':
                # Create macOS alias (symbolic link)
                os.symlink(app_info['path'], shortcut_path)
                
            else:
                # Create Linux desktop entry
                desktop_entry = f"""[Desktop Entry]
Name={app_info['name']}
Exec={app_info.get('path', app_info.get('command', ''))}
Type=Application
"""
                with open(shortcut_path, 'w') as f:
                    f.write(desktop_entry)
                os.chmod(shortcut_path, 0o755)
            
            return {
                'success': True,
                'application': app_name,
                'shortcut_path': str(shortcut_path_obj),
                'message': f"Created shortcut for {app_name}"
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def _get_current_time(self):
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def list_applications_by_category(self, category: str = None) -> Dict:
        """List applications grouped by category"""
        categories = {}
        
        for app_info in self.applications.values():
            app_category = app_info.get('category', 'uncategorized')
            
            if category and app_category != category:
                continue
            
            if app_category not in categories:
                categories[app_category] = []
            
            categories[app_category].append({
                'name': app_info['name'],
                'type': app_info.get('type', 'unknown'),
                'path': app_info.get('path', app_info.get('command', ''))
            })
        
        return categories
    
    def get_system_applications(self) -> List[Dict]:
        """Get system applications (not user-added)"""
        system_apps = []
        
        for app_info in self.applications.values():
            if app_info.get('type') in ['windows_app', 'mac_app', 'linux_app']:
                system_apps.append(app_info)
        
        return system_apps