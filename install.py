#!/usr/bin/env python3
"""
CLAMOR Assistant Installation Script
"""

import os
import sys
import subprocess
import platform
import shutil
from pathlib import Path
import json
import yaml

class CLAMORInstaller:
    def __init__(self):
        self.os_type = platform.system()
        self.install_dir = Path.cwd()
        self.requirements_file = "requirements.txt"
        
        # Colors for terminal output
        self.COLORS = {
            'HEADER': '\033[95m',
            'OKBLUE': '\033[94m',
            'OKGREEN': '\033[92m',
            'WARNING': '\033[93m',
            'FAIL': '\033[91m',
            'ENDC': '\033[0m',
            'BOLD': '\033[1m'
        }
    
    def print_color(self, text, color='OKGREEN'):
        """Print colored text"""
        if color in self.COLORS:
            print(f"{self.COLORS[color]}{text}{self.COLORS['ENDC']}")
        else:
            print(text)
    
    def print_header(self, text):
        """Print header"""
        print("\n" + "="*60)
        self.print_color(f"  {text}", 'HEADER')
        print("="*60)
    
    def check_system_requirements(self):
        """Check system requirements"""
        self.print_header("Checking System Requirements")
        
        # Check Python version
        python_version = sys.version_info
        if python_version < (3, 9):
            self.print_color(f"ERROR: Python 3.9+ required (you have {python_version[0]}.{python_version[1]})", 'FAIL')
            return False
        
        self.print_color(f"✓ Python {python_version[0]}.{python_version[1]}.{python_version[2]} detected", 'OKGREEN')
        
        # Check OS
        supported_os = ['Windows', 'Darwin', 'Linux']
        if self.os_type not in supported_os:
            self.print_color(f"WARNING: {self.os_type} is not officially supported", 'WARNING')
        else:
            self.print_color(f"✓ OS: {self.os_type}", 'OKGREEN')
        
        # Check available RAM
        try:
            import psutil
            ram_gb = psutil.virtual_memory().total / (1024**3)
            if ram_gb < 4:
                self.print_color(f"WARNING: Only {ram_gb:.1f}GB RAM detected (4GB+ recommended)", 'WARNING')
            else:
                self.print_color(f"✓ RAM: {ram_gb:.1f}GB", 'OKGREEN')
        except:
            self.print_color("ℹ Could not check RAM", 'OKBLUE')
        
        # Check disk space
        try:
            disk_free_gb = shutil.disk_usage(self.install_dir).free / (1024**3)
            if disk_free_gb < 2:
                self.print_color(f"WARNING: Only {disk_free_gb:.1f}GB free space (2GB+ recommended)", 'WARNING')
            else:
                self.print_color(f"✓ Disk space: {disk_free_gb:.1f}GB free", 'OKGREEN')
        except:
            self.print_color("ℹ Could not check disk space", 'OKBLUE')
        
        return True
    
    def create_directory_structure(self):
        """Create directory structure"""
        self.print_header("Creating Directory Structure")
        
        directories = [
            "src/core",
            "src/modules",
            "src/ai_engine",
            "src/utils",
            "src/interface",
            "data/user_profiles",
            "data/voice_samples",
            "data/command_history",
            "data/system_logs",
            "data/backups",
            "data/training",
            "config",
            "models",
            "tests"
        ]
        
        for directory in directories:
            dir_path = Path(directory)
            dir_path.mkdir(parents=True, exist_ok=True)
            self.print_color(f"✓ Created: {directory}", 'OKGREEN')
        
        # Create empty __init__.py files
        init_files = [
            "src/__init__.py",
            "src/core/__init__.py",
            "src/modules/__init__.py",
            "src/ai_engine/__init__.py",
            "src/utils/__init__.py",
            "src/interface/__init__.py"
        ]
        
        for init_file in init_files:
            with open(init_file, 'w') as f:
                f.write('"""CLAMOR Assistant module"""\n')
            self.print_color(f"✓ Created: {init_file}", 'OKGREEN')
        
        return True
    
    def install_dependencies(self):
        """Install Python dependencies"""
        self.print_header("Installing Python Dependencies")
        
        if not os.path.exists(self.requirements_file):
            self.print_color("ERROR: requirements.txt not found", 'FAIL')
            return False
        
        try:
            # Upgrade pip first
            self.print_color("Upgrading pip...", 'OKBLUE')
            subprocess.check_call([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])
            
            # Install requirements
            self.print_color("Installing dependencies...", 'OKBLUE')
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", self.requirements_file])
            
            # Install additional dependencies based on OS
            if self.os_type == "Windows":
                self.print_color("Installing Windows-specific dependencies...", 'OKBLUE')
                subprocess.check_call([sys.executable, "-m", "pip", "install", "pywin32", "pypiwin32"])
            elif self.os_type == "Darwin":
                self.print_color("Installing macOS-specific dependencies...", 'OKBLUE')
                subprocess.check_call([sys.executable, "-m", "pip", "install", "pyobjc"])
            
            self.print_color("✓ Dependencies installed successfully", 'OKGREEN')
            return True
            
        except subprocess.CalledProcessError as e:
            self.print_color(f"ERROR: Failed to install dependencies: {e}", 'FAIL')
            return False
        except Exception as e:
            self.print_color(f"ERROR: {e}", 'FAIL')
            return False
    
    def create_configuration_files(self):
        """Create configuration files"""
        self.print_header("Creating Configuration Files")
        
        # Create settings.yaml
        settings = {
            "voice": {
                "engine": "pyttsx3",
                "rate": 150,
                "volume": 0.9,
                "language": "en-US",
                "wake_word": "clamor"
            },
            "speech_recognition": {
                "engine": "google",
                "energy_threshold": 300,
                "timeout": 5,
                "phrase_time_limit": 10
            },
            "ai": {
                "mode": "local",
                "local_model": "llama-2-7b",
                "online_provider": "openai",
                "api_key": "",
                "model": "gpt-3.5-turbo"
            },
            "system": {
                "allowed_operations": ["file_operations", "application_control", "system_settings"],
                "restricted_paths": ["/system", "/windows", "/etc"],
                "confirm_destructive": True
            },
            "accessibility": {
                "screen_reader": True,
                "voice_feedback": True,
                "confirmation_required": True,
                "emergency_mode": True
            },
            "emergency": {
                "contacts": [
                    {
                        "name": "Emergency Contact 1",
                        "phone": "+1234567890",
                        "email": "emergency1@example.com"
                    }
                ],
                "auto_call_911": False,
                "location_sharing": True
            },
            "security": {
                "encryption": True,
                "session_timeout": 3600,
                "log_retention_days": 30,
                "backup_enabled": True
            },
            "user": {
                "name": "User",
                "disabilities": ["limited_mobility", "no_hand_use"],
                "preferred_commands": ["open", "read", "scroll", "type", "search"],
                "custom_shortcuts": {
                    "email": "open outlook",
                    "browser": "open chrome",
                    "documents": "open documents folder"
                }
            }
        }
        
        with open("config/settings.yaml", 'w') as f:
            yaml.dump(settings, f, default_flow_style=False)
        self.print_color("✓ Created: config/settings.yaml", 'OKGREEN')
        
        # Create commands_map.json
        commands_map = {
            "greetings": {
                "patterns": ["hello", "hi", "hey"],
                "response": "Hello! How can I help you?",
                "action": "greet"
            },
            "open_applications": {
                "patterns": ["open (.*)", "start (.*)", "launch (.*)"],
                "action": "open_application"
            }
        }
        
        with open("config/commands_map.json", 'w') as f:
            json.dump(commands_map, f, indent=2)
        self.print_color("✓ Created: config/commands_map.json", 'OKGREEN')
        
        # Create security_rules.json
        security_rules = {
            "access_control": {
                "require_authentication": True,
                "session_timeout_minutes": 60
            }
        }
        
        with open("config/security_rules.json", 'w') as f:
            json.dump(security_rules, f, indent=2)
        self.print_color("✓ Created: config/security_rules.json", 'OKGREEN')
        
        return True
    
    def setup_user_profile(self):
        """Setup initial user profile"""
        self.print_header("Setting Up User Profile")
        
        profile = {
            "name": "User",
            "created": "2024-01-01T00:00:00",
            "accessibility_needs": ["voice_control", "hands_free"],
            "preferences": {
                "voice_speed": 150,
                "voice_volume": 0.9,
                "wake_word": "clamor",
                "confirm_destructive": True,
                "read_feedback": True
            },
            "custom_commands": {},
            "emergency_contacts": [],
            "usage_stats": {
                "total_commands": 0,
                "favorite_commands": [],
                "session_count": 0
            }
        }
        
        with open("data/user_profiles/default.json", 'w') as f:
            json.dump(profile, f, indent=2)
        self.print_color("✓ Created: data/user_profiles/default.json", 'OKGREEN')
        
        return True
    
    def setup_voice_training(self):
        """Setup voice training environment"""
        self.print_header("Setting Up Voice Training")
        
        # Create voice samples directory
        voice_samples_dir = Path("data/voice_samples")
        voice_samples_dir.mkdir(exist_ok=True)
        
        # Create training instructions
        instructions = """
        Voice Training Instructions:
        
        1. To train the wake word detection:
           - Say "Hey CLAMOR" clearly 5-10 times
           - The system will record your voice samples
           
        2. To train command recognition:
           - Use common commands like "open browser", "read screen"
           - The system will learn your speech patterns
           
        3. For best results:
           - Speak clearly and naturally
           - Train in a quiet environment
           - Use the same microphone you'll use regularly
        """
        
        with open("data/voice_samples/README.txt", 'w') as f:
            f.write(instructions)
        
        self.print_color("✓ Voice training environment ready", 'OKGREEN')
        return True
    
    def create_startup_scripts(self):
        """Create startup scripts for different platforms"""
        self.print_header("Creating Startup Scripts")
        
        # Create main launcher script
        launcher_content = '''#!/usr/bin/env python3
"""
CLAMOR Assistant Launcher
"""
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from clamor_main import main

if __name__ == "__main__":
    main()
'''
        
        with open("clamor.py", 'w') as f:
            f.write(launcher_content)
        
        # Make executable on Unix-like systems
        if self.os_type != "Windows":
            os.chmod("clamor.py", 0o755)
        
        self.print_color("✓ Created: clamor.py (main launcher)", 'OKGREEN')
        
        # Create Windows batch file
        if self.os_type == "Windows":
            batch_content = '''@echo off
echo Starting CLAMOR Assistant...
python clamor.py
pause
'''
            with open("start_clamor.bat", 'w') as f:
                f.write(batch_content)
            self.print_color("✓ Created: start_clamor.bat", 'OKGREEN')
        
        # Create Unix shell script
        else:
            shell_content = '''#!/bin/bash
echo "Starting CLAMOR Assistant..."
python3 clamor.py
'''
            with open("start_clamor.sh", 'w') as f:
                f.write(shell_content)
            os.chmod("start_clamor.sh", 0o755)
            self.print_color("✓ Created: start_clamor.sh", 'OKGREEN')
        
        return True
    
    def run_tests(self):
        """Run basic tests"""
        self.print_header("Running Basic Tests")
        
        test_modules = [
            ("Core modules", "import sys; sys.path.insert(0, 'src'); import core.voice_interface"),
            ("Utilities", "import sys; sys.path.insert(0, 'src'); import utils.logger"),
            ("Config check", "import yaml; yaml.safe_load(open('config/settings.yaml'))")
        ]
        
        all_passed = True
        for test_name, test_code in test_modules:
            try:
                exec(test_code)
                self.print_color(f"✓ {test_name}: PASSED", 'OKGREEN')
            except Exception as e:
                self.print_color(f"✗ {test_name}: FAILED - {e}", 'FAIL')
                all_passed = False
        
        return all_passed
    
    def print_installation_complete(self):
        """Print installation completion message"""
        self.print_header("Installation Complete!")
        
        print("\n" + "="*60)
        self.print_color("🎉 CLAMOR Assistant has been successfully installed!", 'OKGREEN')
        print("="*60)
        
        print("\nNext Steps:")
        print("1. Configure your settings in 'config/settings.yaml'")
        print("2. Add emergency contacts in the configuration")
        print("3. Run voice training for better recognition")
        print("4. Start the assistant")
        
        print("\nTo start CLAMOR Assistant:")
        
        if self.os_type == "Windows":
            print("   Double-click 'start_clamor.bat'")
            print("   OR run: python clamor.py")
        else:
            print("   Run: ./start_clamor.sh")
            print("   OR run: python3 clamor.py")
        
        print("\nVoice Commands to try:")
        print("   'Hey CLAMOR, what can you do?'")
        print("   'Hey CLAMOR, open browser'")
        print("   'Hey CLAMOR, read screen'")
        print("   'Hey CLAMOR, EMERGENCY' (for emergency help)")
        
        print("\nFor assistance:")
        print("   - Check the documentation in docs/")
        print("   - Review configuration files in config/")
        print("   - Voice training samples in data/voice_samples/")
        
        print("\n" + "="*60)
        self.print_color("Thank you for choosing CLAMOR Assistant!", 'HEADER')
        print("="*60 + "\n")
    
    def run(self):
        """Run complete installation"""
        try:
            self.print_color("="*60, 'OKBLUE')
            self.print_color("   CLAMOR AI Assistant - Installation Wizard   ", 'HEADER')
            self.print_color("="*60, 'OKBLUE')
            
            # Run installation steps
            steps = [
                ("Checking system requirements", self.check_system_requirements),
                ("Creating directory structure", self.create_directory_structure),
                ("Installing dependencies", self.install_dependencies),
                ("Creating configuration files", self.create_configuration_files),
                ("Setting up user profile", self.setup_user_profile),
                ("Setting up voice training", self.setup_voice_training),
                ("Creating startup scripts", self.create_startup_scripts),
                ("Running basic tests", self.run_tests)
            ]
            
            for step_name, step_function in steps:
                self.print_header(step_name)
                if not step_function():
                    self.print_color(f"\n✗ Installation failed at: {step_name}", 'FAIL')
                    return False
            
            # Installation complete
            self.print_installation_complete()
            return True
            
        except KeyboardInterrupt:
            self.print_color("\n\nInstallation cancelled by user.", 'WARNING')
            return False
        except Exception as e:
            self.print_color(f"\n✗ Installation failed with error: {e}", 'FAIL')
            return False

if __name__ == "__main__":
    installer = CLAMORInstaller()
    success = installer.run()
    
    if not success:
        sys.exit(1)