import customtkinter as ctk
import json
import yaml
from PIL import Image
import threading

class CLAMORGUI:
    def __init__(self, assistant):
        self.assistant = assistant
        self.root = ctk.CTk()
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the graphical interface"""
        self.root.title("CLAMOR Assistant")
        self.root.geometry("800x600")
        
        # Configure grid
        self.root.grid_columnconfigure(0, weight=1)
        self.root.grid_rowconfigure(0, weight=1)
        
        # Create main container
        self.main_frame = ctk.CTkFrame(self.root)
        self.main_frame.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        
        # Title
        title_label = ctk.CTkLabel(
            self.main_frame,
            text="CLAMOR - Voice Assistant",
            font=("Arial", 24, "bold")
        )
        title_label.pack(pady=20)
        
        # Status display
        self.status_label = ctk.CTkLabel(
            self.main_frame,
            text="Status: Ready",
            font=("Arial", 14)
        )
        self.status_label.pack(pady=10)
        
        # Voice command display
        self.command_display = ctk.CTkTextbox(
            self.main_frame,
            height=100,
            width=600,
            font=("Arial", 12)
        )
        self.command_display.pack(pady=10)
        
        # Control buttons
        button_frame = ctk.CTkFrame(self.main_frame)
        button_frame.pack(pady=20)
        
        self.listen_btn = ctk.CTkButton(
            button_frame,
            text="Start Listening",
            command=self.toggle_listening,
            width=150,
            height=40
        )
        self.listen_btn.pack(side="left", padx=10)
        
        self.emergency_btn = ctk.CTkButton(
            button_frame,
            text="EMERGENCY",
            command=self.trigger_emergency,
            fg_color="red",
            hover_color="dark red",
            width=150,
            height=40
        )
        self.emergency_btn.pack(side="left", padx=10)
        
        # Settings button
        settings_btn = ctk.CTkButton(
            self.main_frame,
            text="Settings",
            command=self.open_settings,
            width=100
        )
        settings_btn.pack(pady=10)
        
        # Log display
        self.log_display = ctk.CTkTextbox(
            self.main_frame,
            height=200,
            width=600
        )
        self.log_display.pack(pady=10)
        
    def toggle_listening(self):
        """Toggle listening state"""
        if self.assistant.is_listening:
            self.assistant.stop_listening()
            self.listen_btn.configure(text="Start Listening")
            self.status_label.configure(text="Status: Stopped")
        else:
            self.assistant.start_listening()
            self.listen_btn.configure(text="Stop Listening")
            self.status_label.configure(text="Status: Listening...")
    
    def trigger_emergency(self):
        """Trigger emergency protocol"""
        response = self.assistant.emergency_handler.handle_emergency()
        self.log(f"Emergency triggered: {response}")
    
    def log(self, message):
        """Add message to log display"""
        self.log_display.insert("end", f"{message}\n")
        self.log_display.see("end")
    
    def update_command_display(self, text):
        """Update command display"""
        self.command_display.delete("1.0", "end")
        self.command_display.insert("1.0", f"Command: {text}")
    
    def open_settings(self):
        """Open settings window"""
        settings_window = ctk.CTkToplevel(self.root)
        settings_window.title("Settings")
        settings_window.geometry("600x400")
        
        # Add settings controls here
        # (Voice settings, emergency contacts, permissions, etc.)
        
    def run(self):
        """Run the GUI"""
        self.root.mainloop()