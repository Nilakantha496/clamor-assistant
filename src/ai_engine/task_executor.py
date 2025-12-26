# ai_engine/task_executor.py
import sys
import os
import webbrowser
import subprocess
from datetime import datetime
import platform
import time

class SystemController:
    def __init__(self):
        self.os_type = platform.system()
    
    def open_application(self, app_name):
        """Open an application based on name - WINDOWS SPECIFIC FIX"""
        try:
            app_name_lower = app_name.lower().strip()
            
            # Windows-specific app mappings
            if self.os_type == "Windows":
                app_map = {
                    'notepad': 'notepad.exe',
                    'notepad++': 'notepad++.exe',
                    'browser': 'chrome.exe',
                    'chrome': 'chrome.exe',
                    'firefox': 'firefox.exe',
                    'edge': 'msedge.exe',
                    'calculator': 'calc.exe',
                    'word': 'winword.exe',
                    'excel': 'excel.exe',
                    'powerpoint': 'powerpnt.exe',
                    'vscode': 'code.exe',
                    'vs code': 'code.exe',
                    'visual studio code': 'code.exe',
                    'cmd': 'cmd.exe',
                    'command prompt': 'cmd.exe',
                    'paint': 'mspaint.exe',
                    'wordpad': 'wordpad.exe',
                    'media player': 'wmplayer.exe',
                    'task manager': 'taskmgr.exe',
                    'control panel': 'control.exe',
                    'explorer': 'explorer.exe',
                    'file explorer': 'explorer.exe',
                    'snipping tool': 'snippingtool.exe',
                    'camera': 'microsoft.windows.camera:',
                    'photos': 'microsoft.photos:',
                    'settings': 'ms-settings:',
                    'store': 'ms-windows-store:',
                    'calendar': 'outlookcal:',
                    'mail': 'outlookmail:',
                    'whatsapp': 'whatsapp:',
                    'discord': 'discord:',
                    'teams': 'msteams:',
                    'zoom': 'zoom.exe'
                }
                
                # Special cases
                special_cases = {
                    'youtube': 'https://www.youtube.com',
                    'google': 'https://www.google.com',
                    'gmail': 'https://mail.google.com',
                    'facebook': 'https://www.facebook.com',
                    'instagram': 'https://www.instagram.com',
                    'linkedin': 'https://www.linkedin.com',
                    'twitter': 'https://twitter.com',
                    'reddit': 'https://www.reddit.com',
                    'github': 'https://github.com',
                    'stackoverflow': 'https://stackoverflow.com'
                }
                
                # Check if it's a website/URL
                if 'http' in app_name_lower or '.com' in app_name_lower or '.org' in app_name_lower:
                    if not app_name_lower.startswith(('http://', 'https://')):
                        app_name_lower = 'https://' + app_name_lower
                    webbrowser.open(app_name_lower)
                    return f"Opening website: {app_name_lower}"
                
                # Check special cases (websites)
                for key, url in special_cases.items():
                    if key in app_name_lower:
                        webbrowser.open(url)
                        return f"Opening {key}"
                
                # Check app map
                for key, exe in app_map.items():
                    if key in app_name_lower:
                        try:
                            # Try to open using system
                            os.system(f'start {exe}')
                            return f"Opening {key}"
                        except:
                            # Try alternative method
                            subprocess.Popen(exe, shell=True)
                            return f"Opening {key}"
                
                # Try to open as generic application
                try:
                    os.system(f'start {app_name}')
                    return f"Trying to open {app_name}"
                except:
                    # Last resort: search on web
                    search_url = f"https://www.google.com/search?q={app_name.replace(' ', '+')}"
                    webbrowser.open(search_url)
                    return f"I couldn't open {app_name} directly. Searching for it online..."
            
            else:
                # For non-Windows systems
                return f"Currently only Windows is fully supported. You're using {self.os_type}"
                
        except Exception as e:
            return f"Error opening {app_name}: {str(e)}"
    
    def take_screenshot(self):
        """Take a screenshot"""
        try:
            import pyautogui
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"screenshot_{timestamp}.png"
            screenshot = pyautogui.screenshot()
            screenshot.save(filename)
            return f"Screenshot saved as {filename}"
        except ImportError:
            return "Please install pyautogui: pip install pyautogui"
        except Exception as e:
            return f"Failed to take screenshot: {str(e)}"

class WebController:
    def google_search(self, query):
        """Perform a Google search"""
        try:
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            webbrowser.open(search_url)
            return f"Searching Google for: {query}"
        except Exception as e:
            return f"Failed to search: {str(e)}"
    
    def open_website(self, url):
        """Open a website"""
        try:
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            webbrowser.open(url)
            return f"Opening {url}"
        except Exception as e:
            return f"Failed to open website: {str(e)}"

class TaskExecutor:
    def __init__(self, config):
        self.config = config
        self.system_controller = SystemController()
        self.web_controller = WebController()
    
    def execute_command(self, voice_command):
        """Execute a voice command - IMPROVED COMMAND HANDLING"""
        print(f"DEBUG: Executing command: {voice_command}")
        
        command_lower = voice_command.lower().strip()
        
        # Handle time and date commands
        if any(word in command_lower for word in ['time', 'what time', 'current time', 'time now']):
            current_time = datetime.now().strftime("%I:%M %p")
            return f"The current time is {current_time}"
        
        elif any(word in command_lower for word in ['date', 'today', 'what date', 'current date']):
            current_date = datetime.now().strftime("%A, %B %d, %Y")
            return f"Today is {current_date}"
        
        # Handle open commands
        elif 'open' in command_lower:
            # Check for specific applications
            if 'notepad' in command_lower:
                return self.system_controller.open_application('notepad')
            elif 'browser' in command_lower or 'chrome' in command_lower:
                return self.system_controller.open_application('browser')
            elif 'youtube' in command_lower:
                return self.web_controller.open_website('https://www.youtube.com')
            elif 'camera' in command_lower:
                return self.system_controller.open_application('camera')
            elif 'calculator' in command_lower:
                return self.system_controller.open_application('calculator')
            elif 'code' in command_lower or 'vscode' in command_lower:
                return self.system_controller.open_application('vscode')
            elif 'whatsapp' in command_lower:
                return self.web_controller.open_website('https://web.whatsapp.com')
            elif 'file explorer' in command_lower or 'explorer' in command_lower:
                return self.system_controller.open_application('file explorer')
            else:
                # Extract app name after "open"
                import re
                match = re.search(r'open\s+(.+)', command_lower)
                if match:
                    app_name = match.group(1).strip()
                    return self.system_controller.open_application(app_name)
                else:
                    return "What would you like me to open?"
        
        # Handle search commands
        elif 'search' in command_lower or 'google' in command_lower:
            # Extract search query
            import re
            match = re.search(r'(?:search|google)\s+(?:for\s+)?(.+)', command_lower)
            if match:
                query = match.group(1).strip()
                return self.web_controller.google_search(query)
            else:
                return "What would you like me to search for?"
        
        # Handle other commands
        elif 'screenshot' in command_lower or 'capture' in command_lower:
            return self.system_controller.take_screenshot()
        
        elif 'palindrome' in command_lower:
            return self.explain_palindrome()
        
        elif 'write' in command_lower and 'code' in command_lower:
            return self.write_code_example()
        
        elif any(word in command_lower for word in ['hello', 'hi', 'hey']):
            return "Hello! How can I help you today?"
        
        elif any(word in command_lower for word in ['emergency', 'help', '911']):
            return "EMERGENCY ALERT! I'm here to help. What do you need?"
        
        elif any(word in command_lower for word in ['exit', 'quit', 'goodbye', 'bye']):
            return "exit"  # Special return value for exit
        
        else:
            # Try to provide helpful response
            return f"I heard: '{voice_command}'. You can ask me to: open applications, search the web, tell time, take screenshots, etc."
    
    def explain_palindrome(self):
        """Explain what a palindrome is"""
        return "A palindrome is a word, phrase, number, or other sequence of characters that reads the same forward and backward, ignoring spaces, punctuation, and capitalization. Examples: 'racecar', 'madam', 'level'. Would you like me to write a Python code to check palindromes?"
    
    def write_code_example(self):
        """Write a Python code example"""
        code = '''# Python palindrome checker
def is_palindrome(text):
    # Remove spaces and convert to lowercase
    text = text.replace(" ", "").lower()
    # Check if it's the same forwards and backwards
    return text == text[::-1]

# Test the function
test_words = ["racecar", "hello", "A man a plan a canal Panama", "madam"]
for word in test_words:
    if is_palindrome(word):
        print(f'"{word}" is a palindrome')
    else:
        print(f'"{word}" is not a palindrome")'''
        
        # Save to file
        filename = "palindrome_example.py"
        with open(filename, 'w') as f:
            f.write(code)
        
        return f"I've created a Python file '{filename}' with palindrome checking code. I can open VS Code to edit it if you'd like!"
    
    # Alias for backward compatibility
    def execute(self, parsed_command):
        """Alternative method name"""
        if isinstance(parsed_command, dict) and 'original_command' in parsed_command:
            return self.execute_command(parsed_command['original_command'])
        elif isinstance(parsed_command, str):
            return self.execute_command(parsed_command)
        else:
            return "I'm not sure how to handle that command."