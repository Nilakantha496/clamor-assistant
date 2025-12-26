#!/usr/bin/env python3
import os
import sys
import subprocess
import platform

class CLAMORInstaller:
    def __init__(self):
        self.os_type = platform.system()
        
    def check_dependencies(self):
        """Check system dependencies"""
        print("Checking system requirements...")
        
        # Check Python version
        if sys.version_info < (3, 9):
            print("ERROR: Python 3.9 or higher required")
            return False
        
        # Check OS
        supported_os = ['Windows', 'Darwin', 'Linux']
        if self.os_type not in supported_os:
            print(f"WARNING: {self.os_type} is not officially supported")
        
        return True
    
    def install_python_deps(self):
        """Install Python dependencies"""
        print("Installing Python dependencies...")
        
        try:
            subprocess.check_call([
                sys.executable, 
                "-m", 
                "pip", 
                "install", 
                "-r", 
                "requirements.txt"
            ])
            return True
        except Exception as e:
            print(f"Error installing dependencies: {e}")
            return False
    
    def setup_directories(self):
        """Create necessary directories"""
        dirs = [
            'data/user_profiles',
            'data/voice_samples',
            'data/command_history',
            'data/system_logs',
            'config',
            'models'
        ]
        
        for directory in dirs:
            os.makedirs(directory, exist_ok=True)
            print(f"Created directory: {directory}")
        
        return True
    
    def setup_configuration(self):
        """Setup initial configuration"""
        import yaml
        
        default_config = {
            'voice': {
                'engine': 'pyttsx3',
                'rate': 150,
                'volume': 0.9,
                'language': 'en-US',
                'wake_word': 'clamor'
            },
            'user': {
                'name': 'User',
                'accessibility_needs': ['voice_control', 'hands_free'],
                'emergency_contacts': []
            }
        }
        
        config_path = 'config/settings.yaml'
        
        if not os.path.exists(config_path):
            with open(config_path, 'w') as f:
                yaml.dump(default_config, f, default_flow_style=False)
            print("Created default configuration")
        
        return True
    
    def run(self):
        """Run complete installation"""
        print("=== CLAMOR Assistant Installation ===")
        
        if not self.check_dependencies():
            return False
        
        if not self.setup_directories():
            return False
        
        if not self.install_python_deps():
            return False
        
        if not self.setup_configuration():
            return False
        
        print("\n=== Installation Complete ===")
        print("\nNext steps:")
        print("1. Run 'python main.py' to start CLAMOR")
        print("2. Say 'Hey CLAMOR' to activate")
        print("3. Configure emergency contacts in settings")
        
        return True

if __name__ == "__main__":
    installer = CLAMORInstaller()
    installer.run()