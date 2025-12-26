import time
class VoiceFeedback:
    def __init__(self):
        self.feedback_enabled = True
        self.confirmations_enabled = True
        
    def provide_feedback(self, action, status, details=None):
        """Provide appropriate voice feedback"""
        if not self.feedback_enabled:
            return
            
        feedback_messages = {
            'listening_started': "I'm listening. What can I help you with?",
            'command_received': "I heard: {command}",
            'processing': "Processing your request...",
            'completed': "Task completed successfully.",
            'failed': "I'm sorry, I couldn't complete that task.",
            'confirm_destructive': "This action cannot be undone. Say 'confirm' to proceed.",
            'file_opened': "Opened {filename}",
            'application_launched': "Launched {app_name}",
            'web_search': "Searching for {query}",
            'scrolling': "Scrolling {direction}",
            'typing': "Typing your message",
            'reading': "Reading the screen content",
            'emergency': "Emergency protocols activated. Help has been notified."
        }
        
        message = feedback_messages.get(action, "Done")
        
        if details:
            message = message.format(**details)
        
        return message
    
    def read_text(self, text, rate=150):
        """Read text aloud with pacing"""
        # Split into sentences for natural reading
        import re
        
        sentences = re.split(r'[.!?]+', text)
        for sentence in sentences:
            if sentence.strip():
                self.speak(sentence.strip(), wait=True)
                # Small pause between sentences
                time.sleep(0.3)