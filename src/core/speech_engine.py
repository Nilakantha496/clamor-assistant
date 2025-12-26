import whisper
import numpy as np
import sounddevice as sd
import soundfile as sf
import threading
import queue
import tempfile
import os
from datetime import datetime
from typing import Optional, Dict, Any

class AdvancedSpeechEngine:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.model = None
        self.audio_queue = queue.Queue()
        self.is_recording = False
        self.sample_rate = 16000
        self.channels = 1
        self.audio_data = []
        
        # Load Whisper model
        self._load_model()
        
    def _load_model(self):
        """Load Whisper model for offline speech recognition"""
        try:
            # Load base model for faster performance
            self.model = whisper.load_model("base")
            print("Whisper model loaded successfully")
        except Exception as e:
            print(f"Error loading Whisper model: {e}")
            self.model = None
    
    def record_audio(self, duration: float = 5.0) -> Optional[np.ndarray]:
        """Record audio from microphone"""
        try:
            print(f"Recording for {duration} seconds...")
            recording = sd.rec(
                int(duration * self.sample_rate),
                samplerate=self.sample_rate,
                channels=self.channels,
                dtype='float32'
            )
            sd.wait()
            return recording.flatten()
        except Exception as e:
            print(f"Error recording audio: {e}")
            return None
    
    def transcribe_audio(self, audio_data: np.ndarray) -> Dict[str, Any]:
        """Transcribe audio to text using Whisper"""
        if self.model is None:
            return {"text": "", "confidence": 0.0, "error": "Model not loaded"}
        
        try:
            # Save audio to temporary file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmpfile:
                sf.write(tmpfile.name, audio_data, self.sample_rate)
                
                # Transcribe using Whisper
                result = self.model.transcribe(
                    tmpfile.name,
                    language="en",
                    fp16=False,  # Disable for CPU
                    temperature=0.0
                )
                
                # Clean up
                os.unlink(tmpfile.name)
                
                return {
                    "text": result["text"].strip(),
                    "confidence": 1.0,  # Whisper doesn't provide confidence scores
                    "language": result.get("language", "en"),
                    "segments": result.get("segments", [])
                }
                
        except Exception as e:
            return {"text": "", "confidence": 0.0, "error": str(e)}
    
    def continuous_listen(self, callback):
        """Continuously listen and transcribe"""
        def listen_thread():
            self.is_recording = True
            
            def audio_callback(indata, frames, time, status):
                if status:
                    print(f"Audio status: {status}")
                self.audio_queue.put(indata.copy())
            
            with sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                callback=audio_callback,
                blocksize=int(self.sample_rate * 0.5)  # 0.5 second blocks
            ):
                while self.is_recording:
                    try:
                        # Collect 3 seconds of audio
                        audio_blocks = []
                        for _ in range(6):  # 6 * 0.5s = 3s
                            audio_blocks.append(self.audio_queue.get())
                        
                        if audio_blocks:
                            audio_data = np.concatenate(audio_blocks)
                            transcription = self.transcribe_audio(audio_data)
                            
                            if transcription["text"]:
                                callback(transcription["text"])
                                
                    except Exception as e:
                        print(f"Error in continuous listen: {e}")
        
        thread = threading.Thread(target=listen_thread, daemon=True)
        thread.start()
        return thread
    
    def detect_wake_word(self, text: str, wake_words: list = None) -> bool:
        """Check if wake word is present in text"""
        if wake_words is None:
            wake_words = ["clamor", "hey clamor", "okay clamor"]
        
        text_lower = text.lower().strip()
        return any(wake_word in text_lower for wake_word in wake_words)
    
    def extract_command(self, text: str, wake_words: list = None) -> str:
        """Remove wake word from command"""
        if wake_words is None:
            wake_words = ["clamor", "hey clamor", "okay clamor"]
        
        text_lower = text.lower().strip()
        
        for wake_word in wake_words:
            if wake_word in text_lower:
                # Remove wake word and any following punctuation
                command = text_lower.replace(wake_word, "").strip()
                # Remove leading/trailing punctuation
                command = command.lstrip(".,!?;:").strip()
                return command
        
        return text_lower
    
    def save_audio_sample(self, audio_data: np.ndarray, label: str):
        """Save audio sample for training"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"data/voice_samples/{label}_{timestamp}.wav"
        
        os.makedirs(os.path.dirname(filename), exist_ok=True)
        sf.write(filename, audio_data, self.sample_rate)
        print(f"Saved audio sample: {filename}")
        
    def calibrate_microphone(self):
        """Calibrate microphone sensitivity"""
        print("Starting microphone calibration...")
        print("Please remain silent for 5 seconds...")
        
        # Record ambient noise
        ambient_noise = self.record_audio(duration=5.0)
        
        if ambient_noise is not None:
            ambient_level = np.std(ambient_noise)
            threshold = ambient_level * 2.0  # 2x ambient noise
            
            print(f"Ambient noise level: {ambient_level:.4f}")
            print(f"Detection threshold set to: {threshold:.4f}")
            
            return threshold
        return 0.01  # Default threshold