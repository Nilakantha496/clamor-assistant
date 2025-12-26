# core/command_parser.py
import re

class CommandParser:
    def __init__(self):
        pass
    
    def parse(self, text):  # CHANGED FROM parse_command TO parse
        """Parse text command and return structured data"""
        text_lower = text.lower().strip()
        
        # Parse time commands
        if any(word in text_lower for word in ['time', 'what time', 'current time', 'time now']):
            return {
                'action': 'get_time',
                'original_command': text
            }
        
        # Parse date commands
        elif any(word in text_lower for word in ['date', 'today', 'what date', 'current date']):
            return {
                'action': 'get_date',
                'original_command': text
            }
        
        # Parse open commands
        elif 'open' in text_lower:
            if 'browser' in text_lower or 'chrome' in text_lower:
                return {
                    'action': 'open_app',
                    'app': 'browser',
                    'original_command': text
                }
            elif 'youtube' in text_lower:
                return {
                    'action': 'open_website',
                    'url': 'https://www.youtube.com',
                    'original_command': text
                }
            elif 'whatsapp' in text_lower:
                return {
                    'action': 'open_app',
                    'app': 'whatsapp',
                    'original_command': text
                }
            else:
                # Extract app name after "open"
                app_match = re.search(r'open\s+(.+)', text_lower)
                if app_match:
                    app_name = app_match.group(1).strip()
                    return {
                        'action': 'open_app',
                        'app': app_name,
                        'original_command': text
                    }
        
        # Parse search commands
        elif 'search' in text_lower or 'google' in text_lower:
            # Extract search query
            search_match = re.search(r'(?:search|google)\s+(.+)', text_lower)
            if search_match:
                query = search_match.group(1).strip()
                return {
                    'action': 'web_search',
                    'query': query,
                    'original_command': text
                }
        
        # Parse greeting commands
        elif any(word in text_lower for word in ['hello', 'hi', 'hey', 'good morning', 'good afternoon']):
            return {
                'action': 'greeting',
                'original_command': text
            }
        
        # Parse screenshot commands
        elif any(word in text_lower for word in ['screenshot', 'capture', 'screen']):
            return {
                'action': 'screenshot',
                'original_command': text
            }
        
        # Parse emergency commands
        elif any(word in text_lower for word in ['emergency', 'help me', 'help', '911', 'accident']):
            return {
                'action': 'emergency',
                'original_command': text
            }
        
        # Parse exit commands
        elif any(word in text_lower for word in ['exit', 'quit', 'goodbye', 'bye', 'shutdown']):
            return {
                'action': 'exit',
                'original_command': text
            }
        
        # Default for unknown commands
        return {
            'action': 'unknown',
            'original_command': text
        }
    
    def parse_command(self, text):  # Keep for backward compatibility
        """Legacy method - alias for parse"""
        return self.parse(text)