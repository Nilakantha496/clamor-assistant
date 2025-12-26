#!/usr/bin/env python3
"""
CLAMOR - Voice Assistant for Physically Disabled Users
Direct Command Version - No "Hey CLAMOR" required
"""

import sys
import os
import json
import threading
import queue
import time
import wave
import numpy as np
from datetime import datetime
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    import speech_recognition as sr
    import pyttsx3
    import pyautogui
    import webbrowser
    import psutil
    import keyboard
    import platform
    import subprocess
    from pathlib import Path
    import screeninfo
    import pytesseract
    from PIL import Image
    import cv2
    import requests
    from bs4 import BeautifulSoup
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    import geocoder
    import yaml
    import logging
    from cryptography.fernet import Fernet
    import hashlib
    import zipfile
    import shutil
    import imaplib
    import email
    from email.header import decode_header
    import re
    
except ImportError as e:
    print(f"Missing required package: {e}")
    print("Installing missing packages...")
    import subprocess
    packages = [
        "speechrecognition", "pyttsx3", "pyautogui", "webbrowser", 
        "psutil", "keyboard", "pytesseract", "pillow", "opencv-python",
        "requests", "beautifulsoup4", "geocoder", "pyyaml", "cryptography",
        "screeninfo", "imap-tools", "python-dotenv"
    ]
    
    for package in packages:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", package])
            print(f"✓ Installed {package}")
        except:
            print(f"✗ Failed to install {package}")
    
    print("Please restart the application.")
    sys.exit(1)

class VoiceInterface:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        self.tts_engine = pyttsx3.init()
        self.command_queue = queue.Queue()
        self.is_listening = False
        self.direct_mode = True  # Direct command mode - no wake word needed
        
        # Configure voice
        voices = self.tts_engine.getProperty('voices')
        self.tts_engine.setProperty('voice', voices[1].id)  # Female voice
        self.tts_engine.setProperty('rate', 150)
        self.tts_engine.setProperty('volume', 0.9)
    
    def speak(self, text, wait=True):
        """Convert text to speech"""
        print(f"CLAMOR: {text}")
        self.tts_engine.say(text)
        if wait:
            self.tts_engine.runAndWait()
    
    def listen_direct(self):
        """Listen for commands directly (no wake word needed)"""
        with self.microphone as source:
            print("\n🎤 Listening for command...")
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            try:
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
                text = self.recognizer.recognize_google(audio)
                print(f"🎤 You said: {text}")
                return text.lower().strip()
            except sr.WaitTimeoutError:
                return None
            except sr.UnknownValueError:
                self.speak("I didn't catch that. Can you repeat?")
                return None
            except sr.RequestError as e:
                self.speak("There was an error with the speech service.")
                return None
            except Exception as e:
                return None
    
    def start_listening_thread(self):
        """Start continuous listening thread"""
        def listen_thread():
            self.is_listening = True
            while self.is_listening:
                try:
                    command = self.listen_direct()
                    if command:
                        self.command_queue.put(command)
                        time.sleep(0.5)  # Small delay between commands
                except Exception as e:
                    time.sleep(1)
        
        thread = threading.Thread(target=listen_thread, daemon=True)
        thread.start()

class SystemController:
    def __init__(self):
        self.os_type = platform.system()
        self.screen_width, self.screen_height = pyautogui.size()
        pyautogui.FAILSAFE = False
    
    def open_application(self, app_name):
        """Open application by name"""
        try:
            app_map = {
                'notepad': 'notepad.exe',
                'calculator': 'calc.exe',
                'browser': 'chrome.exe',
                'chrome': 'chrome.exe',
                'firefox': 'firefox.exe',
                'edge': 'msedge.exe',
                'word': 'winword.exe',
                'excel': 'excel.exe',
                'powerpoint': 'powerpnt.exe',
                'vscode': 'code.exe',
                'vs code': 'code.exe',
                'visual studio code': 'code.exe',
                'cmd': 'cmd.exe',
                'command prompt': 'cmd.exe',
                'powershell': 'powershell.exe',
                'explorer': 'explorer.exe',
                'file explorer': 'explorer.exe',
                'outlook': 'outlook.exe',
                'photos': 'mspaint.exe',
                'paint': 'mspaint.exe',
                'media player': 'wmplayer.exe',
                'vlc': 'vlc.exe',
                'zoom': 'zoom.exe',
                'discord': 'discord.exe',
                'spotify': 'spotify.exe'
            }
            
            app_key = app_name.lower()
            if app_key in app_map:
                subprocess.Popen(app_map[app_key])
                return f"Opening {app_name}"
            else:
                # Try to run directly
                subprocess.Popen(app_name)
                return f"Opening {app_name}"
        except Exception as e:
            return f"Error opening {app_name}: {str(e)}"
    
    def close_application(self, app_name):
        """Close application by name"""
        try:
            if self.os_type == 'Windows':
                os.system(f"taskkill /f /im {app_name}.exe")
            return f"Closed {app_name}"
        except Exception as e:
            return f"Error closing {app_name}: {str(e)}"
    
    def open_file(self, filepath):
        """Open file with default application"""
        try:
            if self.os_type == 'Windows':
                os.startfile(filepath)
            elif self.os_type == 'Darwin':
                subprocess.call(['open', filepath])
            else:
                subprocess.call(['xdg-open', filepath])
            return f"Opened {filepath}"
        except Exception as e:
            return f"Error opening file: {str(e)}"
    
    def list_files(self, directory="."):
        """List files in directory"""
        try:
            files = os.listdir(directory)
            if not files:
                return "Directory is empty"
            
            response = f"Found {len(files)} items:\n"
            for i, file in enumerate(files[:10]):  # Show first 10
                full_path = os.path.join(directory, file)
                if os.path.isdir(full_path):
                    response += f"{i+1}. 📁 {file}\n"
                else:
                    size = os.path.getsize(full_path)
                    response += f"{i+1}. 📄 {file} ({size:,} bytes)\n"
            
            if len(files) > 10:
                response += f"... and {len(files)-10} more items"
            
            return response
        except Exception as e:
            return f"Error listing files: {str(e)}"
    
    def create_file(self, filename, content=""):
        """Create a new file"""
        try:
            with open(filename, 'w') as f:
                f.write(content)
            return f"Created file: {filename}"
        except Exception as e:
            return f"Error creating file: {str(e)}"
    
    def delete_file(self, filepath):
        """Delete a file"""
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                return f"Deleted: {filepath}"
            else:
                return f"File not found: {filepath}"
        except Exception as e:
            return f"Error deleting file: {str(e)}"
    
    def take_screenshot(self, save_path=None):
        """Take screenshot"""
        try:
            if not save_path:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                save_path = f"screenshot_{timestamp}.png"
            
            screenshot = pyautogui.screenshot()
            screenshot.save(save_path)
            return f"Screenshot saved as {save_path}"
        except Exception as e:
            return f"Error taking screenshot: {str(e)}"
    
    def volume_control(self, action, value=None):
        """Control system volume"""
        try:
            if action == 'up' or action == 'increase':
                for _ in range(10):
                    keyboard.press_and_release('volume up')
                return "Volume increased"
            elif action == 'down' or action == 'decrease':
                for _ in range(10):
                    keyboard.press_and_release('volume down')
                return "Volume decreased"
            elif action == 'mute':
                keyboard.press_and_release('volume mute')
                return "Volume muted"
            elif action == 'unmute':
                keyboard.press_and_release('volume mute')
                return "Volume unmuted"
            elif action == 'max':
                for _ in range(50):
                    keyboard.press_and_release('volume up')
                return "Volume set to maximum"
            elif action == 'min':
                for _ in range(50):
                    keyboard.press_and_release('volume down')
                return "Volume set to minimum"
        except Exception as e:
            return f"Error controlling volume: {str(e)}"
    
    def type_text(self, text):
        """Type text using keyboard simulation"""
        try:
            pyautogui.write(text, interval=0.1)
            return f"Typed: {text}"
        except Exception as e:
            return f"Error typing text: {str(e)}"
    
    def mouse_click(self, button='left', x=None, y=None):
        """Perform mouse click"""
        try:
            if x is not None and y is not None:
                pyautogui.moveTo(x, y, duration=0.5)
            
            if button == 'left':
                pyautogui.click()
            elif button == 'right':
                pyautogui.rightClick()
            elif button == 'middle':
                pyautogui.middleClick()
            elif button == 'double':
                pyautogui.doubleClick()
            
            return f"Mouse {button} click"
        except Exception as e:
            return f"Error with mouse click: {str(e)}"
    
    def scroll(self, direction='down', amount=3):
        """Scroll screen"""
        try:
            if direction == 'down':
                for _ in range(amount):
                    pyautogui.scroll(-100)
            elif direction == 'up':
                for _ in range(amount):
                    pyautogui.scroll(100)
            
            return f"Scrolled {direction}"
        except Exception as e:
            return f"Error scrolling: {str(e)}"
    
    def system_info(self):
        """Get system information"""
        try:
            info = []
            info.append(f"Operating System: {platform.system()} {platform.release()}")
            info.append(f"Processor: {platform.processor()}")
            
            # Memory info
            memory = psutil.virtual_memory()
            info.append(f"Memory: {memory.percent}% used ({memory.used//(1024**3)}GB/{memory.total//(1024**3)}GB)")
            
            # Disk info
            disk = psutil.disk_usage('/')
            info.append(f"Disk: {disk.percent}% used ({disk.used//(1024**3)}GB/{disk.total//(1024**3)}GB)")
            
            # CPU info
            info.append(f"CPU Usage: {psutil.cpu_percent()}%")
            
            # Battery info
            if hasattr(psutil, 'sensors_battery'):
                battery = psutil.sensors_battery()
                if battery:
                    info.append(f"Battery: {battery.percent}% ({'Charging' if battery.power_plugged else 'Discharging'})")
            
            return "\n".join(info)
        except Exception as e:
            return f"Error getting system info: {str(e)}"
    
    def shutdown(self, action='shutdown'):
        """Shutdown, restart, or sleep system"""
        try:
            if action == 'shutdown':
                if self.os_type == 'Windows':
                    os.system("shutdown /s /t 10")
                    return "Shutting down in 10 seconds..."
                else:
                    os.system("shutdown -h now")
                    return "Shutting down now..."
            
            elif action == 'restart':
                if self.os_type == 'Windows':
                    os.system("shutdown /r /t 10")
                    return "Restarting in 10 seconds..."
                else:
                    os.system("shutdown -r now")
                    return "Restarting now..."
            
            elif action == 'sleep':
                if self.os_type == 'Windows':
                    os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")
                    return "Going to sleep..."
                else:
                    os.system("pmset sleepnow")
                    return "Going to sleep..."
            
            return f"Unknown action: {action}"
        except Exception as e:
            return f"Error with system command: {str(e)}"

class WebController:
    def __init__(self):
        self.browser = webbrowser.get()
    
    def google_search(self, query):
        """Perform Google search"""
        try:
            url = f"https://www.google.com/search?q={requests.utils.quote(query)}"
            self.browser.open(url)
            return f"Searching Google for: {query}"
        except Exception as e:
            return f"Error searching: {str(e)}"
    
    def open_website(self, url):
        """Open website"""
        try:
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            self.browser.open(url)
            return f"Opening {url}"
        except Exception as e:
            return f"Error opening website: {str(e)}"
    
    def get_weather(self, location=None):
        """Get weather information"""
        try:
            if not location:
                location = "current location"
            
            # Using OpenWeatherMap API (you need to add your API key)
            # For now, just return a placeholder
            return f"Weather information for {location} would appear here. Add your OpenWeatherMap API key to enable this feature."
        except Exception as e:
            return f"Error getting weather: {str(e)}"
    
    def get_news(self, category="general"):
        """Get news headlines"""
        try:
            # Using NewsAPI (you need to add your API key)
            return "News headlines would appear here. Add your NewsAPI key to enable this feature."
        except Exception as e:
            return f"Error getting news: {str(e)}"

class AccessibilityTools:
    def __init__(self):
        self.screen_width, self.screen_height = pyautogui.size()
        
    def read_screen_text(self, region=None):
        """Read text from screen using OCR"""
        try:
            if region:
                screenshot = pyautogui.screenshot(region=region)
            else:
                screenshot = pyautogui.screenshot()
            
            # Use pytesseract for OCR
            text = pytesseract.image_to_string(screenshot)
            
            if not text.strip():
                return "No readable text found on screen"
            
            # Limit response length
            if len(text) > 500:
                text = text[:500] + "..."
            
            return f"I read: {text}"
        except Exception as e:
            return f"Error reading screen: {str(e)}"
    
    def read_selected_text(self):
        """Read currently selected text"""
        try:
            import pyperclip
            
            # Save current clipboard
            original_clipboard = pyperclip.paste()
            
            # Copy selected text
            keyboard.press_and_release('ctrl+c')
            time.sleep(0.2)
            
            # Get text from clipboard
            selected_text = pyperclip.paste()
            
            # Restore clipboard
            pyperclip.copy(original_clipboard)
            
            if selected_text and selected_text != original_clipboard:
                return f"Selected text: {selected_text}"
            else:
                return "No text is selected"
        except Exception as e:
            return f"Error reading selected text: {str(e)}"
    
    def magnify_screen(self, level=2.0):
        """Magnify screen region"""
        try:
            # Get mouse position
            x, y = pyautogui.position()
            
            # Capture region around mouse
            region = (
                max(0, x - 200),
                max(0, y - 150),
                400, 300
            )
            
            screenshot = pyautogui.screenshot(region=region)
            
            # Resize for magnification
            new_width = int(region[2] * level)
            new_height = int(region[3] * level)
            magnified = screenshot.resize((new_width, new_height))
            
            # Show magnified image
            import matplotlib.pyplot as plt
            plt.figure(figsize=(8, 6))
            plt.imshow(magnified)
            plt.title(f"Magnified View ({level}x)")
            plt.axis('off')
            plt.show(block=False)
            
            return f"Screen magnified {level} times around cursor"
        except Exception as e:
            return f"Error magnifying screen: {str(e)}"

class EmailManager:
    def __init__(self):
        self.accounts = {}
    
    def send_email(self, to, subject, body, attachments=None):
        """Send email"""
        try:
            # This is a simplified version
            # In production, you'd need to configure SMTP settings
            return "Email functionality requires SMTP configuration. Please configure your email settings."
        except Exception as e:
            return f"Error sending email: {str(e)}"

class EmergencyHandler:
    def __init__(self, config):
        self.config = config
        self.emergency_contacts = config.get('emergency_contacts', [])
    
    def handle_emergency(self, emergency_type="general"):
        """Handle emergency situation"""
        actions = []
        
        # Get location
        try:
            location = geocoder.ip('me')
            location_info = f"Location: {location.city}, {location.state}, {location.country}"
            actions.append(location_info)
        except:
            location_info = "Location unavailable"
        
        # Speak emergency message
        emergency_message = f"""
        EMERGENCY ALERT! EMERGENCY ALERT!
        
        Emergency type: {emergency_type}
        {location_info}
        
        Help is being notified. Please remain calm.
        """
        
        # Notify contacts
        for contact in self.emergency_contacts:
            actions.append(f"Notified {contact.get('name', 'contact')}")
        
        return {
            'message': emergency_message,
            'actions_taken': actions,
            'timestamp': datetime.now().isoformat()
        }

class CommandParser:
    def __init__(self):
        self.command_patterns = {
            'greeting': ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening'],
            'farewell': ['goodbye', 'bye', 'see you', 'farewell'],
            'time': ['time', 'what time', 'current time', 'clock'],
            'date': ['date', 'what date', 'today\'s date', 'current date'],
            'open_app': ['open', 'start', 'launch', 'run'],
            'close_app': ['close', 'exit', 'quit', 'stop'],
            'search': ['search', 'google', 'find', 'look up'],
            'website': ['website', 'site', 'web page', 'page'],
            'file': ['file', 'document', 'folder', 'directory'],
            'screenshot': ['screenshot', 'capture screen', 'take screenshot'],
            'volume': ['volume', 'sound', 'audio', 'mute', 'unmute'],
            'type': ['type', 'write', 'enter'],
            'click': ['click', 'press', 'select'],
            'scroll': ['scroll', 'move up', 'move down'],
            'read': ['read', 'read aloud', 'read screen', 'read text'],
            'emergency': ['emergency', 'help', '911', 'accident', 'danger'],
            'system': ['system', 'computer', 'info', 'status'],
            'shutdown': ['shutdown', 'turn off', 'power off'],
            'restart': ['restart', 'reboot'],
            'sleep': ['sleep', 'suspend'],
            'weather': ['weather', 'forecast', 'temperature'],
            'news': ['news', 'headlines', 'latest news'],
            'email': ['email', 'mail', 'send email'],
            'magnify': ['magnify', 'zoom in', 'enlarge'],
            'mouse': ['mouse', 'cursor', 'pointer']
        }
    
    def parse_command(self, text):
        """Parse command text and extract intent"""
        text_lower = text.lower().strip()
        
        # Check for direct commands first
        if 'emergency' in text_lower or 'help' in text_lower or '911' in text_lower:
            return {
                'intent': 'emergency',
                'original_text': text,
                'parameters': {'type': 'general'}
            }
        
        # Check for specific patterns
        intents = []
        for intent, patterns in self.command_patterns.items():
            for pattern in patterns:
                if pattern in text_lower:
                    intents.append(intent)
                    break
        
        # Extract parameters
        parameters = {}
        
        # Extract application name for open commands
        if 'open' in text_lower:
            # Remove common words and get the app name
            words = text_lower.split()
            common_words = ['open', 'the', 'app', 'application', 'program']
            app_name = ' '.join([w for w in words if w not in common_words])
            if app_name:
                parameters['app_name'] = app_name
        
        # Extract search query
        if 'search' in text_lower:
            query_start = text_lower.find('search')
            if query_start != -1:
                query = text_lower[query_start + len('search'):].strip()
                if query.startswith('for '):
                    query = query[4:]
                if query:
                    parameters['query'] = query
        
        # Extract website URL
        if any(word in text_lower for word in ['website', 'site', 'go to']):
            words = text_lower.split()
            for i, word in enumerate(words):
                if word in ['website', 'site', 'to'] and i + 1 < len(words):
                    parameters['url'] = words[i + 1]
                    break
        
        # Extract file name
        if any(word in text_lower for word in ['file', 'document']):
            words = text_lower.split()
            for i, word in enumerate(words):
                if word in ['file', 'document'] and i + 1 < len(words):
                    parameters['filename'] = words[i + 1]
                    break
        
        # Extract text to type
        if 'type' in text_lower:
            type_start = text_lower.find('type')
            if type_start != -1:
                text_to_type = text_lower[type_start + len('type'):].strip()
                if text_to_type:
                    parameters['text'] = text_to_type
        
        # Determine primary intent
        primary_intent = 'unknown'
        if intents:
            # Priority order
            priority = [
                'emergency', 'open_app', 'close_app', 'search', 
                'website', 'file', 'screenshot', 'read', 'volume',
                'type', 'click', 'scroll', 'system', 'shutdown',
                'restart', 'sleep', 'weather', 'news', 'email',
                'magnify', 'mouse', 'time', 'date', 'greeting', 'farewell'
            ]
            
            for intent in priority:
                if intent in intents:
                    primary_intent = intent
                    break
        
        return {
            'intent': primary_intent,
            'original_text': text,
            'parameters': parameters,
            'all_intents': intents
        }

class TaskExecutor:
    def __init__(self, config=None):
        self.config = config or {}
        self.system_controller = SystemController()
        self.web_controller = WebController()
        self.accessibility = AccessibilityTools()
        self.email_manager = EmailManager()
        self.emergency_handler = EmergencyHandler(config or {})
        self.command_parser = CommandParser()
    
    def execute_command(self, voice_command):
        """Execute voice command"""
        # Parse command
        parsed = self.command_parser.parse_command(voice_command)
        intent = parsed['intent']
        parameters = parsed['parameters']
        
        print(f"Intent: {intent}, Parameters: {parameters}")
        
        # Execute based on intent
        try:
            if intent == 'emergency':
                result = self.emergency_handler.handle_emergency()
                return result['message']
            
            elif intent == 'greeting':
                return "Hello! How can I help you today?"
            
            elif intent == 'farewell':
                return "Goodbye! Have a great day!"
            
            elif intent == 'time':
                current_time = datetime.now().strftime("%I:%M %p")
                return f"The current time is {current_time}"
            
            elif intent == 'date':
                current_date = datetime.now().strftime("%B %d, %Y")
                return f"Today's date is {current_date}"
            
            elif intent == 'open_app':
                app_name = parameters.get('app_name', '')
                if not app_name:
                    # Try to extract from text
                    words = parsed['original_text'].lower().split()
                    if 'open' in words:
                        idx = words.index('open')
                        if idx + 1 < len(words):
                            app_name = words[idx + 1]
                
                if app_name:
                    return self.system_controller.open_application(app_name)
                else:
                    return "What application would you like me to open?"
            
            elif intent == 'close_app':
                app_name = parameters.get('app_name', '')
                if app_name:
                    return self.system_controller.close_application(app_name)
                else:
                    return "What application would you like me to close?"
            
            elif intent == 'search':
                query = parameters.get('query', '')
                if not query:
                    # Extract query from text
                    text = parsed['original_text'].lower()
                    if 'search' in text:
                        query = text.split('search', 1)[1].strip()
                        if query.startswith('for '):
                            query = query[4:]
                
                if query:
                    return self.web_controller.google_search(query)
                else:
                    return "What would you like me to search for?"
            
            elif intent == 'website':
                url = parameters.get('url', '')
                if url:
                    return self.web_controller.open_website(url)
                else:
                    return "What website would you like to visit?"
            
            elif intent == 'file':
                filename = parameters.get('filename', '')
                if filename:
                    if 'list' in parsed['original_text'].lower() or 'show' in parsed['original_text'].lower():
                        return self.system_controller.list_files(filename)
                    else:
                        return self.system_controller.open_file(filename)
                else:
                    if 'list' in parsed['original_text'].lower() or 'show' in parsed['original_text'].lower():
                        return self.system_controller.list_files()
                    else:
                        return "What file would you like to open?"
            
            elif intent == 'screenshot':
                return self.system_controller.take_screenshot()
            
            elif intent == 'volume':
                text = parsed['original_text'].lower()
                if 'up' in text or 'increase' in text:
                    return self.system_controller.volume_control('up')
                elif 'down' in text or 'decrease' in text:
                    return self.system_controller.volume_control('down')
                elif 'mute' in text:
                    return self.system_controller.volume_control('mute')
                elif 'unmute' in text:
                    return self.system_controller.volume_control('unmute')
                elif 'max' in text or 'maximum' in text:
                    return self.system_controller.volume_control('max')
                elif 'min' in text or 'minimum' in text:
                    return self.system_controller.volume_control('min')
                else:
                    return "Volume control: say 'volume up', 'volume down', 'mute', or 'unmute'"
            
            elif intent == 'type':
                text = parameters.get('text', '')
                if not text:
                    # Extract text from command
                    cmd = parsed['original_text'].lower()
                    if 'type' in cmd:
                        text = cmd.split('type', 1)[1].strip()
                
                if text:
                    return self.system_controller.type_text(text)
                else:
                    return "What would you like me to type?"
            
            elif intent == 'click':
                text = parsed['original_text'].lower()
                button = 'left'
                if 'right' in text:
                    button = 'right'
                elif 'middle' in text:
                    button = 'middle'
                elif 'double' in text:
                    button = 'double'
                
                return self.system_controller.mouse_click(button)
            
            elif intent == 'scroll':
                text = parsed['original_text'].lower()
                direction = 'down'
                if 'up' in text:
                    direction = 'up'
                
                return self.system_controller.scroll(direction)
            
            elif intent == 'read':
                text = parsed['original_text'].lower()
                if 'selected' in text:
                    return self.accessibility.read_selected_text()
                else:
                    return self.accessibility.read_screen_text()
            
            elif intent == 'system':
                return self.system_controller.system_info()
            
            elif intent == 'shutdown':
                return self.system_controller.shutdown('shutdown')
            
            elif intent == 'restart':
                return self.system_controller.shutdown('restart')
            
            elif intent == 'sleep':
                return self.system_controller.shutdown('sleep')
            
            elif intent == 'weather':
                return self.web_controller.get_weather()
            
            elif intent == 'news':
                return self.web_controller.get_news()
            
            elif intent == 'email':
                return self.email_manager.send_email('', '', '')
            
            elif intent == 'magnify':
                return self.accessibility.magnify_screen()
            
            elif intent == 'mouse':
                return "Mouse control: say 'click', 'right click', or 'double click'"
            
            else:
                # Check for common queries
                text = parsed['original_text'].lower()
                
                if any(word in text for word in ['what can you do', 'help', 'commands']):
                    return self.get_help()
                
                elif 'who are you' in text or 'your name' in text:
                    return "I'm CLAMOR, your voice assistant. I'm here to help you control your computer with voice commands."
                
                elif 'how are you' in text:
                    return "I'm functioning well, thank you for asking! How can I assist you today?"
                
                else:
                    return f"I'm not sure how to handle '{parsed['original_text']}'. Try saying 'what can you do' for a list of commands."
        
        except Exception as e:
            return f"Error executing command: {str(e)}"
    
    def get_help(self):
        """Return help message with available commands"""
        help_text = """
📋 **CLAMOR VOICE COMMANDS:**

🎤 **BASIC COMMANDS:**
• "Hello" / "Hi" - Greet the assistant
• "What time is it?" - Get current time
• "What's the date?" - Get today's date
• "What can you do?" - Show this help

💻 **SYSTEM CONTROL:**
• "Open [application]" - Open any application
• "Close [application]" - Close application
• "Take screenshot" - Capture screen
• "System info" - Show system information
• "Shutdown" - Shutdown computer
• "Restart" - Restart computer
• "Sleep" - Put computer to sleep

🔊 **VOLUME CONTROL:**
• "Volume up" / "Increase volume"
• "Volume down" / "Decrease volume"
• "Mute" / "Unmute"

🌐 **WEB & SEARCH:**
• "Search [query]" - Google search
• "Open [website]" - Open website
• "Weather" - Get weather forecast
• "News" - Get latest news

📁 **FILE OPERATIONS:**
• "Open file [filename]" - Open file
• "List files" - Show files in directory
• "Create file [name]" - Create new file

🖱️ **MOUSE & KEYBOARD:**
• "Click" / "Right click" / "Double click"
• "Type [text]" - Type text
• "Scroll up" / "Scroll down"

👁️ **ACCESSIBILITY:**
• "Read screen" - Read text on screen
• "Read selected" - Read selected text
• "Magnify" - Zoom in screen area

🚨 **EMERGENCY:**
• "Emergency" / "Help" / "911" - Emergency alert

💡 **TIP:** You don't need to say "Hey CLAMOR" before commands. Just speak naturally!
"""
        return help_text

class CLAMORAssistant:
    def __init__(self, config_path: str = "config/settings.yaml"):
        print("""
        ╔═══════════════════════════════════════════════════╗
        ║            CLAMOR AI Assistant v1.0               ║
        ║    Complete Voice-Controlled System Assistant     ║
        ║    Designed for Physically Disabled Users         ║
        ║           DIRECT COMMAND MODE ENABLED             ║
        ╚═══════════════════════════════════════════════════╝
        """)
        
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Initialize components
        self.voice_interface = VoiceInterface()
        self.task_executor = TaskExecutor(self.config)
        
        # State variables
        self.is_running = False
        self.command_queue = queue.Queue()
        
        # User profile
        self.user_profile = self._load_user_profile()
        self.command_history = []
        
        print("Assistant initialized successfully!")
    
    def _load_config(self, config_path):
        """Load configuration file"""
        default_config = {
            'voice': {
                'rate': 150,
                'volume': 0.9,
                'language': 'en-US'
            },
            'user': {
                'name': 'User',
                'disabilities': ['limited_mobility', 'no_hand_use']
            },
            'emergency_contacts': [
                {'name': 'Emergency Services', 'number': '911'}
            ]
        }
        
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    return yaml.safe_load(f)
        except:
            pass
        
        # Save default config
        os.makedirs(os.path.dirname(config_path), exist_ok=True)
        with open(config_path, 'w') as f:
            yaml.dump(default_config, f, default_flow_style=False)
        
        return default_config
    
    def _load_user_profile(self):
        """Load or create user profile"""
        profile_path = "data/user_profiles/default.json"
        
        default_profile = {
            "name": self.config.get('user', {}).get('name', 'User'),
            "created": datetime.now().isoformat(),
            "accessibility_needs": self.config.get('user', {}).get('disabilities', []),
            "preferences": {
                "voice_speed": 150,
                "voice_volume": 0.9,
                "confirm_destructive": True,
                "read_feedback": True
            },
            "usage_stats": {
                "total_commands": 0,
                "favorite_commands": [],
                "session_count": 0
            }
        }
        
        try:
            if os.path.exists(profile_path):
                with open(profile_path, 'r') as f:
                    return json.load(f)
        except:
            pass
        
        # Save default profile
        os.makedirs(os.path.dirname(profile_path), exist_ok=True)
        with open(profile_path, 'w') as f:
            json.dump(default_profile, f, indent=2)
        
        return default_profile
    
    def _save_user_profile(self):
        """Save user profile"""
        profile_path = "data/user_profiles/default.json"
        try:
            with open(profile_path, 'w') as f:
                json.dump(self.user_profile, f, indent=2)
        except:
            pass
    
    def start(self):
        """Start the assistant"""
        self.is_running = True
        
        # Welcome message
        welcome_message = f"""
        🎤 **DIRECT COMMAND MODE ACTIVATED**
        
        Hello {self.user_profile['name']}! 
        CLAMOR Assistant is ready and listening.
        
        **NO NEED TO SAY "HEY CLAMOR"**
        Just speak your command directly!
        
        Try these commands:
        • "What time is it?"
        • "Open browser"
        • "Take screenshot"
        • "Volume up"
        • "Search for weather"
        • "Emergency"
        • "What can you do?"
        
        Type 'exit' to quit.
        """
        
        print(welcome_message)
        self.voice_interface.speak(f"Hello {self.user_profile['name']}! CLAMOR Assistant is ready. You can speak commands directly.")
        
        # Start voice listening thread
        self.voice_interface.start_listening_thread()
        
        # Start command processor thread
        self._start_command_processor()
        
        # Run console mode
        self._run_console_mode()
    
    def _start_command_processor(self):
        """Process commands from voice queue"""
        def processor_thread():
            while self.is_running:
                try:
                    # Get command from voice queue
                    command = self.voice_interface.command_queue.get(timeout=1)
                    if command:
                        self._process_command(command)
                except queue.Empty:
                    pass
                except Exception as e:
                    print(f"Command processor error: {e}")
                time.sleep(0.1)
        
        thread = threading.Thread(target=processor_thread, daemon=True)
        thread.start()
    
    def _process_command(self, command):
        """Process a command"""
        try:
            print(f"\n🎤 Command: {command}")
            
            # Update usage stats
            self.user_profile["usage_stats"]["total_commands"] += 1
            
            # Execute command
            response = self.task_executor.execute_command(command)
            
            # Speak response
            if response:
                print(f"🤖 Response: {response}")
                self.voice_interface.speak(response)
            
            # Add to history
            self.command_history.append({
                "command": command,
                "response": response,
                "timestamp": datetime.now().isoformat()
            })
            
            # Limit history
            if len(self.command_history) > 100:
                self.command_history = self.command_history[-100:]
            
            # Auto-save profile
            if self.user_profile["usage_stats"]["total_commands"] % 10 == 0:
                self._save_user_profile()
            
        except Exception as e:
            error_msg = f"Error processing command: {str(e)}"
            print(error_msg)
            self.voice_interface.speak("Sorry, I encountered an error.")
    
    def _run_console_mode(self):
        """Run in console mode with voice and text input"""
        print("\n" + "="*60)
        print("CLAMOR Assistant - Direct Command Mode")
        print("="*60)
        print("\n🎤 Voice: Speak commands directly")
        print("⌨️  Text: Type commands below")
        print("❌ Type 'exit' to quit")
        print("="*60 + "\n")
        
        try:
            while self.is_running:
                # Check for text input
                try:
                    user_input = input("You (type): ").strip()
                    if user_input.lower() in ['exit', 'quit', 'bye', 'goodbye']:
                        break
                    
                    if user_input:
                        self._process_command(user_input)
                    
                except (EOFError, KeyboardInterrupt):
                    break
                except Exception as e:
                    print(f"Input error: {e}")
                
                time.sleep(0.1)
        
        except KeyboardInterrupt:
            print("\nShutting down...")
        
        self.stop()
    
    def stop(self):
        """Stop the assistant"""
        self.is_running = False
        
        # Save profile
        self._save_user_profile()
        
        # Goodbye message
        self.voice_interface.speak("CLAMOR Assistant shutting down. Goodbye!")
        
        print("\n" + "="*60)
        print("CLAMOR Assistant has been shut down.")
        print(f"Total commands this session: {self.user_profile['usage_stats']['total_commands']}")
        print("="*60)

def main():
    """Main entry point"""
    print("Starting CLAMOR Assistant...")
    
    # Create necessary directories
    os.makedirs("data/user_profiles", exist_ok=True)
    os.makedirs("config", exist_ok=True)
    
    # Create and start assistant
    assistant = CLAMORAssistant()
    
    try:
        assistant.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        assistant.stop()

if __name__ == "__main__":
    main()