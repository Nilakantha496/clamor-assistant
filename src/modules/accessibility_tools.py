import pyautogui
import keyboard
import screeninfo
from PIL import Image, ImageEnhance, ImageFilter
import pytesseract
import numpy as np
import cv2
import time
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import threading
import queue

@dataclass
class ScreenRegion:
    x: int
    y: int
    width: int
    height: int
    
    def center(self):
        return (self.x + self.width // 2, self.y + self.height // 2)

class AccessibilityTools:
    def __init__(self):
        self.screen_width, self.screen_height = pyautogui.size()
        self.monitors = screeninfo.get_monitors()
        self.current_monitor = 0
        self.magnification_level = 1.0
        self.max_magnification = 5.0
        self.min_magnification = 1.0
        self.contrast_level = 1.0
        self.brightness_level = 1.0
        self.high_contrast_mode = False
        
        # Screen reader settings
        self.screen_reader_enabled = False
        self.read_speed = 150  # words per minute
        self.voice_feedback = True
        
        # Navigation settings
        self.navigation_grid = 10  # 10x10 grid for screen navigation
        self.current_grid_position = (5, 5)  # Center of grid
        
        # Initialize Tesseract path if needed
        try:
            pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'  # Windows
        except:
            pass
    
    def enable_high_contrast(self):
        """Enable high contrast mode"""
        self.high_contrast_mode = True
        self.contrast_level = 2.0
        self.brightness_level = 1.2
        return "High contrast mode enabled"
    
    def disable_high_contrast(self):
        """Disable high contrast mode"""
        self.high_contrast_mode = False
        self.contrast_level = 1.0
        self.brightness_level = 1.0
        return "High contrast mode disabled"
    
    def magnify_screen(self, region: ScreenRegion = None, level: float = None) -> Dict:
        """Magnify a region of the screen"""
        if level:
            self.magnification_level = max(self.min_magnification, 
                                         min(level, self.max_magnification))
        
        if region is None:
            # Use current mouse position
            x, y = pyautogui.position()
            region = ScreenRegion(
                x=max(0, x - 200),
                y=max(0, y - 150),
                width=400,
                height=300
            )
        
        try:
            # Capture screen region
            screenshot = pyautogui.screenshot(region=(region.x, region.y, 
                                                    region.width, region.height))
            
            # Apply magnification
            new_width = int(region.width * self.magnification_level)
            new_height = int(region.height * self.magnification_level)
            magnified = screenshot.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            # Apply contrast and brightness if needed
            if self.high_contrast_mode:
                enhancer = ImageEnhance.Contrast(magnified)
                magnified = enhancer.enhance(self.contrast_level)
                
                enhancer = ImageEnhance.Brightness(magnified)
                magnified = enhancer.enhance(self.brightness_level)
            
            # Convert to numpy array for OpenCV display
            magnified_np = np.array(magnified)
            
            # Display the magnified region
            window_name = f"CLAMOR Magnifier (Level: {self.magnification_level:.1f}x)"
            cv2.imshow(window_name, magnified_np)
            cv2.waitKey(1)  # Non-blocking wait
            
            return {
                "success": True,
                "message": f"Screen magnified to {self.magnification_level:.1f}x",
                "region": {
                    "x": region.x,
                    "y": region.y,
                    "width": region.width,
                    "height": region.height
                },
                "magnification": self.magnification_level
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def read_screen_text(self, region: ScreenRegion = None, 
                        lang: str = 'eng') -> Dict:
        """Read text from screen using OCR"""
        try:
            if region is None:
                # Read entire screen
                screenshot = pyautogui.screenshot()
            else:
                screenshot = pyautogui.screenshot(
                    region=(region.x, region.y, region.width, region.height)
                )
            
            # Convert to grayscale for better OCR
            screenshot_gray = screenshot.convert('L')
            
            # Apply image enhancement for better OCR
            enhancer = ImageEnhance.Contrast(screenshot_gray)
            screenshot_enhanced = enhancer.enhance(2.0)
            
            enhancer = ImageEnhance.Sharpness(screenshot_enhanced)
            screenshot_enhanced = enhancer.enhance(2.0)
            
            # Use Tesseract OCR
            text = pytesseract.image_to_string(screenshot_enhanced, lang=lang)
            
            # Clean up text
            text = text.strip()
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            text = '\n'.join(lines)
            
            return {
                "success": True,
                "text": text,
                "character_count": len(text),
                "line_count": len(lines),
                "region": {
                    "x": region.x if region else 0,
                    "y": region.y if region else 0,
                    "width": region.width if region else self.screen_width,
                    "height": region.height if region else self.screen_height
                }
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def read_selected_text(self) -> Dict:
        """Read currently selected text"""
        try:
            # Save current clipboard content
            import pyperclip
            original_clipboard = pyperclip.paste()
            
            # Copy selected text
            keyboard.press_and_release('ctrl+c')
            time.sleep(0.1)  # Small delay for copy to complete
            
            # Get text from clipboard
            selected_text = pyperclip.paste()
            
            # Restore original clipboard
            pyperclip.copy(original_clipboard)
            
            if selected_text and selected_text != original_clipboard:
                return {
                    "success": True,
                    "text": selected_text.strip(),
                    "character_count": len(selected_text)
                }
            else:
                return {
                    "success": False,
                    "message": "No text selected"
                }
                
        except Exception as e:
            return {"error": str(e)}
    
    def navigate_screen_grid(self, direction: str = None, 
                           position: Tuple[int, int] = None) -> Dict:
        """Navigate screen using a grid system"""
        if direction:
            x, y = self.current_grid_position
            
            if direction == 'up':
                y = max(0, y - 1)
            elif direction == 'down':
                y = min(self.navigation_grid - 1, y + 1)
            elif direction == 'left':
                x = max(0, x - 1)
            elif direction == 'right':
                x = min(self.navigation_grid - 1, x + 1)
            elif direction == 'center':
                x = self.navigation_grid // 2
                y = self.navigation_grid // 2
            
            self.current_grid_position = (x, y)
        elif position:
            x, y = position
            x = max(0, min(x, self.navigation_grid - 1))
            y = max(0, min(y, self.navigation_grid - 1))
            self.current_grid_position = (x, y)
        
        # Calculate actual screen position
        grid_cell_width = self.screen_width // self.navigation_grid
        grid_cell_height = self.screen_height // self.navigation_grid
        
        screen_x = self.current_grid_position[0] * grid_cell_width + grid_cell_width // 2
        screen_y = self.current_grid_position[1] * grid_cell_height + grid_cell_height // 2
        
        # Move mouse to position
        pyautogui.moveTo(screen_x, screen_y, duration=0.1)
        
        # Read what's at that position
        region = ScreenRegion(
            x=max(0, screen_x - 100),
            y=max(0, screen_y - 50),
            width=200,
            height=100
        )
        
        text_result = self.read_screen_text(region)
        
        return {
            "success": True,
            "grid_position": self.current_grid_position,
            "screen_position": (screen_x, screen_y),
            "description": f"Position {self.current_grid_position} of {self.navigation_grid}x{self.navigation_grid}",
            "text_at_position": text_result.get('text', '') if text_result.get('success') else ''
        }
    
    def type_text(self, text: str, delay: float = 0.1) -> Dict:
        """Type text using keyboard simulation"""
        try:
            # Split into smaller chunks for reliability
            chunks = [text[i:i+50] for i in range(0, len(text), 50)]
            
            for chunk in chunks:
                pyautogui.write(chunk, interval=delay)
                time.sleep(0.05)  # Small pause between chunks
            
            return {
                "success": True,
                "text": text,
                "character_count": len(text),
                "delay_per_character": delay
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def perform_click(self, button: str = 'left', clicks: int = 1, 
                     location: Tuple[int, int] = None) -> Dict:
        """Perform mouse click at specified location"""
        try:
            if location:
                x, y = location
                pyautogui.moveTo(x, y, duration=0.1)
            
            if button == 'left':
                pyautogui.click(clicks=clicks)
            elif button == 'right':
                pyautogui.rightClick(clicks=clicks)
            elif button == 'middle':
                pyautogui.middleClick(clicks=clicks)
            elif button == 'double':
                pyautogui.doubleClick()
            
            return {
                "success": True,
                "button": button,
                "clicks": clicks,
                "location": pyautogui.position() if not location else location
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def scroll_screen(self, direction: str = 'down', amount: int = 100) -> Dict:
        """Scroll screen in specified direction"""
        try:
            if direction == 'up':
                pyautogui.scroll(amount)
            elif direction == 'down':
                pyautogui.scroll(-amount)
            elif direction == 'left':
                pyautogui.hscroll(-amount)
            elif direction == 'right':
                pyautogui.hscroll(amount)
            
            return {
                "success": True,
                "direction": direction,
                "amount": amount
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def detect_clickable_elements(self, region: ScreenRegion = None) -> List[Dict]:
        """Detect clickable elements on screen (buttons, links)"""
        try:
            if region is None:
                screenshot = pyautogui.screenshot()
                region = ScreenRegion(0, 0, self.screen_width, self.screen_height)
            else:
                screenshot = pyautogui.screenshot(
                    region=(region.x, region.y, region.width, region.height)
                )
            
            # Convert to OpenCV format
            screenshot_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
            
            # Simple detection based on color and shape
            elements = []
            
            # Detect bright/colored regions (potential buttons)
            hsv = cv2.cvtColor(screenshot_cv, cv2.COLOR_BGR2HSV)
            
            # Define color ranges for common button colors
            color_ranges = [
                ('blue', (100, 150, 50), (140, 255, 255)),
                ('green', (40, 50, 50), (80, 255, 255)),
                ('red', (0, 100, 100), (10, 255, 255)),
                ('yellow', (20, 100, 100), (40, 255, 255))
            ]
            
            for color_name, lower, upper in color_ranges:
                mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
                contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                for contour in contours:
                    area = cv2.contourArea(contour)
                    if area > 100:  # Minimum size for button
                        x, y, w, h = cv2.boundingRect(contour)
                        
                        elements.append({
                            'type': 'button',
                            'color': color_name,
                            'x': region.x + x,
                            'y': region.y + y,
                            'width': w,
                            'height': h,
                            'area': area,
                            'center': (region.x + x + w // 2, region.y + y + h // 2)
                        })
            
            # Detect text regions (potential links or labels)
            gray = cv2.cvtColor(screenshot_cv, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
            
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for contour in contours:
                area = cv2.contourArea(contour)
                if 50 < area < 10000:  # Text region size range
                    x, y, w, h = cv2.boundingRect(contour)
                    
                    # Aspect ratio check for text-like regions
                    aspect_ratio = w / h if h > 0 else 0
                    if 0.5 < aspect_ratio < 10:
                        elements.append({
                            'type': 'text_region',
                            'x': region.x + x,
                            'y': region.y + y,
                            'width': w,
                            'height': h,
                            'area': area,
                            'center': (region.x + x + w // 2, region.y + y + h // 2)
                        })
            
            return {
                "success": True,
                "element_count": len(elements),
                "elements": elements,
                "region": {
                    "x": region.x,
                    "y": region.y,
                    "width": region.width,
                    "height": region.height
                }
            }
            
        except Exception as e:
            return {"error": str(e)}
    
    def enable_screen_reader(self, speed: int = None):
        """Enable continuous screen reader"""
        if speed:
            self.read_speed = max(50, min(speed, 300))
        
        self.screen_reader_enabled = True
        
        # Start screen reader in background thread
        def screen_reader_thread():
            last_text = ""
            while self.screen_reader_enabled:
                try:
                    # Read text around mouse position
                    x, y = pyautogui.position()
                    region = ScreenRegion(
                        x=max(0, x - 200),
                        y=max(0, y - 100),
                        width=400,
                        height=200
                    )
                    
                    result = self.read_screen_text(region)
                    if result.get('success') and result.get('text'):
                        current_text = result['text']
                        
                        # Only read if text has changed significantly
                        if current_text != last_text and len(current_text) > 10:
                            # In a real implementation, this would use TTS
                            print(f"Screen reader: {current_text[:100]}...")
                            last_text = current_text
                    
                    time.sleep(2)  # Check every 2 seconds
                    
                except Exception as e:
                    print(f"Screen reader error: {e}")
                    time.sleep(2)
        
        thread = threading.Thread(target=screen_reader_thread, daemon=True)
        thread.start()
        
        return {
            "success": True,
            "message": f"Screen reader enabled at {self.read_speed} WPM",
            "speed": self.read_speed
        }
    
    def disable_screen_reader(self):
        """Disable screen reader"""
        self.screen_reader_enabled = False
        return {
            "success": True,
            "message": "Screen reader disabled"
        }
    
    def get_screen_info(self) -> Dict:
        """Get detailed screen information"""
        monitors = []
        for i, monitor in enumerate(self.monitors):
            monitors.append({
                'id': i,
                'name': monitor.name,
                'width': monitor.width,
                'height': monitor.height,
                'x': monitor.x,
                'y': monitor.y,
                'width_mm': monitor.width_mm,
                'height_mm': monitor.height_mm
            })
        
        return {
            "primary_screen": {
                "width": self.screen_width,
                "height": self.screen_height,
                "dpi": self._calculate_dpi()
            },
            "monitors": monitors,
            "current_monitor": self.current_monitor,
            "accessibility_settings": {
                "magnification_level": self.magnification_level,
                "high_contrast_mode": self.high_contrast_mode,
                "contrast_level": self.contrast_level,
                "brightness_level": self.brightness_level,
                "screen_reader_enabled": self.screen_reader_enabled,
                "read_speed": self.read_speed,
                "navigation_grid": self.navigation_grid
            },
            "mouse_position": pyautogui.position()
        }
    
    def _calculate_dpi(self) -> float:
        """Calculate approximate DPI"""
        try:
            if self.monitors:
                monitor = self.monitors[0]
                if monitor.width_mm and monitor.height_mm:
                    # Calculate diagonal in inches
                    diagonal_pixels = (monitor.width**2 + monitor.height**2)**0.5
                    diagonal_mm = (monitor.width_mm**2 + monitor.height_mm**2)**0.5
                    diagonal_inches = diagonal_mm / 25.4
                    return diagonal_pixels / diagonal_inches
        except:
            pass
        
        return 96.0  # Default DPI
    
    def create_screen_magnifier_window(self):
        """Create a persistent magnifier window"""
        import tkinter as tk
        from PIL import ImageTk
        
        class MagnifierWindow:
            def __init__(self, parent):
                self.parent = parent
                self.window = tk.Toplevel(parent)
                self.window.title("CLAMOR Magnifier")
                self.window.geometry("400x300+100+100")
                
                self.canvas = tk.Canvas(self.window, width=400, height=300)
                self.canvas.pack()
                
                self.update_magnifier()
            
            def update_magnifier(self):
                try:
                    # Get mouse position
                    x, y = pyautogui.position()
                    
                    # Capture region around mouse
                    region = (max(0, x - 100), max(0, y - 75), 200, 150)
                    screenshot = pyautogui.screenshot(region=region)
                    
                    # Apply magnification
                    magnified = screenshot.resize((400, 300), Image.Resampling.LANCZOS)
                    
                    # Convert to PhotoImage
                    self.photo = ImageTk.PhotoImage(magnified)
                    self.canvas.create_image(0, 0, anchor=tk.NW, image=self.photo)
                    
                    # Draw crosshair
                    self.canvas.create_line(200, 0, 200, 300, fill='red', width=1)
                    self.canvas.create_line(0, 150, 400, 150, fill='red', width=1)
                    
                except Exception as e:
                    print(f"Magnifier error: {e}")
                
                # Update every 100ms
                self.window.after(100, self.update_magnifier)
        
        return MagnifierWindow