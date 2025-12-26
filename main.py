#!/usr/bin/env python3
"""
CLAMOR - Complete Voice Assistant for Physically Disabled Users
Simplified working version
"""

import sys
import os
import json
import time
from datetime import datetime
from pathlib import Path
import queue

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

# Import only essential modules
try:
    from core.voice_interface import VoiceInterface
    from core.command_parser import CommandParser
    from ai_engine.task_executor import TaskExecutor
    from utils.logger import CLAMORLogger
    from utils.config_manager import ConfigManager
except ImportError as e:
    print(f"Import error: {e}")
    print("Please install required packages: pip install -r requirements.txt")
    sys.exit(1)


class CLAMORAssistant:
    def __init__(self, config_path: str = "config/settings.yaml"):
        print("""
╔═══════════════════════════════════════════════════╗
║            CLAMOR AI Assistant v1.0               ║
║    Complete Voice-Controlled System Assistant     ║
║    Designed for Physically Disabled Users         ║
╚═══════════════════════════════════════════════════╝
""")

        # Initialize configuration
        self.config_manager = ConfigManager()
        self.config = self.config_manager.config

        # Initialize logging
        self.logger = CLAMORLogger()
        self.logger.log_system("CLAMOR Assistant starting up...")

        # Initialize core components
        self.voice_interface = VoiceInterface()
        self.command_parser = CommandParser()
        self.task_executor = TaskExecutor(self.config)

        # State variables
        self.is_running = False
        self.command_queue = queue.Queue()

        # User state
        self.user_profile = self._load_user_profile()
        self.command_history = []

        self.logger.log_system("CLAMOR Assistant initialized successfully")

    def _load_user_profile(self) -> dict:
        """Load user profile"""
        profile_path = "data/user_profiles/default.json"

        default_profile = {
            "name": "User",
            "created": datetime.now().isoformat(),
            "accessibility_needs": [],
            "preferences": {
                "voice_speed": 150,
                "voice_volume": 0.9,
                "wake_word": "clamor",
                "confirm_destructive": True,
                "read_feedback": True
            }
        }

        os.makedirs(os.path.dirname(profile_path), exist_ok=True)

        if os.path.exists(profile_path):
            try:
                with open(profile_path, "r") as f:
                    return json.load(f)
            except Exception:
                pass

        with open(profile_path, "w") as f:
            json.dump(default_profile, f, indent=2)

        return default_profile

    def start(self, gui_mode: bool = False):
        """Start the assistant"""
        self.is_running = True

        print(f"""
Hello {self.user_profile['name']}!
CLAMOR Assistant is ready and listening.

Say 'Hey CLAMOR' followed by your command.
For emergency help, say 'EMERGENCY' or 'HELP ME'.
""")

        self.voice_interface.speak(
            f"Hello {self.user_profile['name']}! CLAMOR Assistant is ready."
        )

        self._run_console_mode()

    def _process_command(self, command: str):
        """Process a single command"""
        try:
            print(f"\nCommand received: {command}")

            response = self.task_executor.execute_command(command)

            if response == "exit":
                return "exit"

            if response:
                print(f"CLAMOR: {response}")
                self.voice_interface.speak(response)

            self.command_history.append({
                "command": command,
                "response": response,
                "timestamp": datetime.now().isoformat()
            })

            if len(self.command_history) > 100:
                self.command_history = self.command_history[-100:]

            return response

        except Exception as e:
            print(f"Error: {e}")
            self.voice_interface.speak("I'm sorry, I encountered an error.")
            return None

    def _run_console_mode(self):
        """Run in console mode without GUI"""
        print("\n" + "=" * 60)
        print("CLAMOR Assistant - Console Mode")
        print("Say commands or press Ctrl+C to exit")
        print("=" * 60 + "\n")

        try:
            while self.is_running:
                command = self.voice_interface.listen()

                if command:
                    print(f"You said: {command}")
                    response = self._process_command(command)

                    if response == "exit":
                        break

                time.sleep(0.1)

        except KeyboardInterrupt:
            print("\nShutting down...")

        self.stop()

    def stop(self):
        """Stop the assistant"""
        self.is_running = False
        goodbye_message = "CLAMOR Assistant shutting down. Goodbye!"
        print(goodbye_message)
        self.voice_interface.speak(goodbye_message)


def main():
    assistant = CLAMORAssistant()
    try:
        assistant.start()
    except Exception as e:
        print(f"Fatal error: {e}")
    finally:
        assistant.stop()


if __name__ == "__main__":
    main()
