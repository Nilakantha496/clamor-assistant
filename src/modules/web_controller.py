import webbrowser
import requests
from bs4 import BeautifulSoup
import json
import keyboard

class WebController:
    def __init__(self):
        self.browser = webbrowser.get()
        self.session = requests.Session()
        
    def google_search(self, query):
        """Perform Google search"""
        try:
            url = f"https://www.google.com/search?q={requests.utils.quote(query)}"
            webbrowser.open(url)
            return f"Searching Google for: {query}"
        except Exception as e:
            return f"Error searching: {str(e)}"
    
    def open_website(self, url):
        """Open website"""
        try:
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            webbrowser.open(url)
            return f"Opening {url}"
        except Exception as e:
            return f"Error opening website: {str(e)}"
    
    def read_webpage(self, url):
        """Read webpage content"""
        try:
            response = self.session.get(url, timeout=10)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text
            text = soup.get_text()
            
            # Break into lines and remove leading/trailing space
            lines = (line.strip() for line in text.splitlines())
            
            # Break multi-headlines into a line each
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            
            # Drop blank lines
            text = '\n'.join(chunk for chunk in chunks if chunk)
            
            return text[:1000]  # Limit response
        except Exception as e:
            return f"Error reading webpage: {str(e)}"
    
    def close_browser_tab(self):
        """Close current browser tab"""
        try:
            keyboard.press_and_release('ctrl+w')
            return "Closed browser tab"
        except Exception as e:
            return f"Error closing tab: {str(e)}"