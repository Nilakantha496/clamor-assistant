# core/voice_interface.py
import speech_recognition as sr
import pyttsx3
import queue
import threading

class VoiceInterface:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.tts_engine = pyttsx3.init()
        self.microphone = sr.Microphone()
        self.command_queue = queue.Queue()
        self.is_listening = False
        
        # Voice customization
        self.setup_voice_engine()
    
    def setup_voice_engine(self):
        voices = self.tts_engine.getProperty('voices')
        self.tts_engine.setProperty('voice', voices[1].id)
        self.tts_engine.setProperty('rate', 150)
        self.tts_engine.setProperty('volume', 0.9)
    
    def speak(self, text, wait=True):
        print(f"CLAMOR: {text}")
        self.tts_engine.say(text)
        if wait:
            self.tts_engine.runAndWait()
    
    def listen(self):  # ADD THIS METHOD - Used by main.py
        """Listen for a single command and return text"""
        with self.microphone as source:
            print("Listening for command...")
            self.recognizer.adjust_for_ambient_noise(source)
            
            try:
                audio = self.recognizer.listen(
                    source, 
                    timeout=5,
                    phrase_time_limit=8
                )
                text = self.recognizer.recognize_google(audio, language='en-US')
                return text.lower()
            except sr.WaitTimeoutError:
                return None
            except sr.UnknownValueError:
                return None
            except Exception as e:
                print(f"Error listening: {e}")
                return None
    
    def listen_continuous(self):
        """Continuous listening without wake word detection"""
        self.is_listening = True
        
        with self.microphone as source:
            self.recognizer.adjust_for_ambient_noise(source)
            
            while self.is_listening:
                try:
                    print("Listening for command...")
                    audio = self.recognizer.listen(
                        source, 
                        timeout=5,  # Increased timeout to wait for command
                        phrase_time_limit=10
                    )
                    
                    # Convert audio to text
                    text = self.recognizer.recognize_google(
                        audio, 
                        language='en-US'
                    ).lower()
                    
                    # Put the command in the queue directly
                    if text:
                        self.command_queue.put(text)
                        
                except sr.WaitTimeoutError:
                    continue
                except sr.UnknownValueError:
                    continue
                except Exception as e:
                    print(f"Error: {e}")
                    continue
    
    def start_listening_thread(self):
        listener_thread = threading.Thread(
            target=self.listen_continuous,
            daemon=True
        )
        listener_thread.start()