import logging
import os
from datetime import datetime

class CLAMORLogger:
    def __init__(self, log_dir: str = "data/logs"):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        # Setup system logger
        self.system_logger = logging.getLogger("CLAMOR.System")
        self.system_logger.setLevel(logging.INFO)
        
        log_file = os.path.join(log_dir, "system.log")
        file_handler = logging.FileHandler(log_file)
        formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        file_handler.setFormatter(formatter)
        self.system_logger.addHandler(file_handler)
    
    def log_system(self, message: str, level: str = "INFO"):
        if level == "INFO":
            self.system_logger.info(message)
        elif level == "ERROR":
            self.system_logger.error(message)
    
    def log_command(self, command: str, user: str = "default", session_id: str = ""):
        # Log command to a separate file
        command_log_file = os.path.join(self.log_dir, "commands.log")
        with open(command_log_file, 'a') as f:
            f.write(f"{datetime.now().isoformat()} - {user} - {command}\n")
    
    def log_error(self, error_message: str, exception: Exception = None, context: dict = None):
        self.system_logger.error(f"{error_message} - Exception: {exception} - Context: {context}")
    
    def close(self):
        pass