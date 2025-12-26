import os
import subprocess
import platform
import pyautogui
import keyboard
import psutil
import pygetwindow as gw
from pathlib import Path
import shutil
from datetime import datetime

class SystemController:
    def __init__(self):
        self.os_type = platform.system()
        self.screen_width, self.screen_height = pyautogui.size()
        
        # Disable pyautogui failsafe for voice control
        pyautogui.FAILSAFE = False
        
    # File Operations
    def list_files(self, directory="."):
        """List files in directory"""
        try:
            path = Path(directory).expanduser()
            files = []
            
            for item in path.iterdir():
                files.append({
                    'name': item.name,
                    'type': 'folder' if item.is_dir() else 'file',
                    'size': item.stat().st_size if item.is_file() else None,
                    'modified': item.stat().st_mtime
                })
            
            return sorted(files, key=lambda x: x['type'])
        except Exception as e:
            return f"Error: {str(e)}"
    
    def open_file(self, filepath):
        """Open file with default application"""
        try:
            if self.os_type == 'Darwin':  # macOS
                subprocess.call(['open', filepath])
            elif self.os_type == 'Windows':
                os.startfile(filepath)
            else:  # Linux
                subprocess.call(['xdg-open', filepath])
            return f"Opened {filepath}"
        except Exception as e:
            return f"Error opening file: {str(e)}"
    
    def create_file(self, filename, content=""):
        """Create new file"""
        try:
            with open(filename, 'w') as f:
                f.write(content)
            return f"Created file: {filename}"
        except Exception as e:
            return f"Error creating file: {str(e)}"
    
    def delete_file(self, filepath, confirm=True):
        """Delete file with optional confirmation"""
        try:
            if confirm:
                # In actual implementation, ask for voice confirmation
                pass
            os.remove(filepath)
            return f"Deleted: {filepath}"
        except Exception as e:
            return f"Error deleting file: {str(e)}"
    
    # Application Control
    def open_application(self, app_name):
        """Open application by name"""
        app_map = {
            'notepad': 'notepad.exe' if self.os_type == 'Windows' else 'textedit',
            'calculator': 'calc.exe' if self.os_type == 'Windows' else 'gnome-calculator',
            'browser': 'chrome.exe' if self.os_type == 'Windows' else 'google-chrome',
            'terminal': 'cmd.exe' if self.os_type == 'Windows' else 'gnome-terminal',
        }
        
        try:
            if app_name.lower() in app_map:
                subprocess.Popen(app_map[app_name.lower()])
                return f"Opening {app_name}"
            else:
                # Try to find application
                subprocess.Popen(app_name)
                return f"Opening {app_name}"
        except Exception as e:
            return f"Error opening application: {str(e)}"
    
    def close_application(self, app_name):
        """Close application by name"""
        try:
            if self.os_type == 'Windows':
                subprocess.call(['taskkill', '/F', '/IM', f'{app_name}.exe'])
            else:
                subprocess.call(['pkill', app_name])
            return f"Closed {app_name}"
        except Exception as e:
            return f"Error closing application: {str(e)}"
    
    # System Controls
    def volume_control(self, action, level=None):
        """Control system volume"""
        try:
            if action == 'mute':
                if self.os_type == 'Windows':
                    import ctypes
                    ctypes.windll.user32.keybd_event(0xAD, 0, 0, 0)  # Volume Mute
                return "Volume muted"
            
            elif action == 'set':
                if self.os_type == 'Windows':
                    from ctypes import cast, POINTER
                    from comtypes import CLSCTX_ALL
                    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
                    
                    devices = AudioUtilities.GetSpeakers()
                    interface = devices.Activate(
                        IAudioEndpointVolume._iid_, 
                        CLSCTX_ALL, 
                        None
                    )
                    volume = cast(interface, POINTER(IAudioEndpointVolume))
                    volume.SetMasterVolumeLevelScalar(level/100, None)
                
                return f"Volume set to {level}%"
            
        except Exception as e:
            return f"Error controlling volume: {str(e)}"
    
    def take_screenshot(self, save_path=None):
        """Take screenshot"""
        try:
            if not save_path:
                save_path = f"screenshot_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            
            screenshot = pyautogui.screenshot()
            screenshot.save(save_path)
            return f"Screenshot saved to {save_path}"
        except Exception as e:
            return f"Error taking screenshot: {str(e)}"
    
    # Accessibility Features
    def read_screen(self, region=None):
        """Read text from screen using OCR"""
        try:
            import pytesseract
            from PIL import Image
            
            if region:
                screenshot = pyautogui.screenshot(region=region)
            else:
                screenshot = pyautogui.screenshot()
            
            text = pytesseract.image_to_string(screenshot)
            return text[:500]  # Limit response length
        except Exception as e:
            return f"Error reading screen: {str(e)}"
    
    def scroll_direction(self, direction, amount=100):
        """Scroll in specified direction"""
        try:
            if direction == 'up':
                pyautogui.scroll(amount)
            elif direction == 'down':
                pyautogui.scroll(-amount)
            elif direction == 'left':
                pyautogui.hscroll(-amount)
            elif direction == 'right':
                pyautogui.hscroll(amount)
            
            return f"Scrolled {direction}"
        except Exception as e:
            return f"Error scrolling: {str(e)}"
    
    def type_text(self, text):
        """Type text using keyboard simulation"""
        try:
            pyautogui.write(text, interval=0.1)
            return f"Typed: {text[:50]}..."
        except Exception as e:
            return f"Error typing text: {str(e)}"