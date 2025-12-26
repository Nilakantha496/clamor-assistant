import json
import numpy as np
import pickle
from typing import Dict, List, Tuple, Any
import os
from datetime import datetime
import re

class AdvancedIntentClassifier:
    def __init__(self, config_path: str = "config/intent_patterns.json"):
        self.config_path = config_path
        self.intent_patterns = self._load_intent_patterns()
        self.intent_history = []
        self.context_window = []
        self.max_context_length = 10
        
        # Intent categories
        self.intent_categories = {
            'system': ['control', 'monitor', 'settings'],
            'file': ['create', 'read', 'update', 'delete', 'search'],
            'web': ['search', 'navigate', 'interact'],
            'communication': ['email', 'message', 'call'],
            'media': ['play', 'pause', 'volume', 'media_control'],
            'accessibility': ['read', 'navigate', 'assist'],
            'emergency': ['help', 'alert', 'emergency'],
            'general': ['question', 'conversation', 'information']
        }
        
        # Load or train model
        self.model = self._load_or_train_model()
    
    def _load_intent_patterns(self) -> Dict:
        """Load intent patterns from JSON file"""
        default_patterns = {
            "greeting": [
                "hello", "hi", "hey", "good morning", "good afternoon",
                "good evening", "how are you"
            ],
            "goodbye": [
                "goodbye", "bye", "see you", "farewell", "take care"
            ],
            "open_application": [
                "open (app|application|program) {app_name}",
                "start {app_name}",
                "launch {app_name}",
                "run {app_name}"
            ],
            "close_application": [
                "close (app|application|program) {app_name}",
                "exit {app_name}",
                "quit {app_name}",
                "stop {app_name}"
            ],
            "file_operation": [
                "create (file|document) {file_name}",
                "open file {file_name}",
                "delete file {file_name}",
                "rename file {old_name} to {new_name}",
                "move file {file_name} to {destination}",
                "copy file {file_name} to {destination}",
                "search for files named {search_term}",
                "list files in {directory}"
            ],
            "web_search": [
                "search (for|) {query} on (google|the internet|web)",
                "google {query}",
                "find information about {query}",
                "look up {query}"
            ],
            "system_control": [
                "shutdown (computer|system)",
                "restart (computer|system)",
                "sleep (computer|system)",
                "lock (computer|system)",
                "increase volume",
                "decrease volume",
                "mute volume",
                "unmute volume",
                "take screenshot",
                "show (my|) screen"
            ],
            "accessibility": [
                "read (screen|text|document)",
                "scroll (up|down|left|right)",
                "magnify (screen|text)",
                "zoom (in|out)",
                "type {text}",
                "click (button|link|icon) {target}",
                "navigate to {location}"
            ],
            "emergency": [
                "emergency",
                "help me",
                "call for help",
                "911",
                "contact emergency services",
                "I need help",
                "accident",
                "medical emergency"
            ],
            "email": [
                "send email to {recipient}",
                "compose email",
                "read (my|) emails",
                "check email",
                "reply to email",
                "forward email"
            ],
            "question": [
                "what (time|date|day) is it",
                "how (are you|is it going)",
                "who are you",
                "what can you do",
                "tell me about {topic}"
            ]
        }
        
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r') as f:
                    return json.load(f)
            else:
                # Save default patterns
                os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
                with open(self.config_path, 'w') as f:
                    json.dump(default_patterns, f, indent=2)
                return default_patterns
        except Exception as e:
            print(f"Error loading intent patterns: {e}")
            return default_patterns
    
    def _load_or_train_model(self):
        """Load or train intent classification model"""
        model_path = "models/intent_classifier.pkl"
        
        try:
            if os.path.exists(model_path):
                with open(model_path, 'rb') as f:
                    return pickle.load(f)
        except:
            pass
        
        # Return simple classifier for now
        # In production, you'd train an ML model here
        return {
            'type': 'rule_based',
            'version': '1.0',
            'trained_at': datetime.now().isoformat()
        }
    
    def classify_intent(self, text: str, context: List[str] = None) -> Dict[str, Any]:
        """Classify intent from text with context"""
        text_lower = text.lower().strip()
        
        # Update context
        self.context_window.append(text_lower)
        if len(self.context_window) > self.max_context_length:
            self.context_window.pop(0)
        
        # Extract entities
        entities = self._extract_entities(text_lower)
        
        # Match patterns
        matched_intent = None
        confidence = 0.0
        parameters = {}
        
        for intent_name, patterns in self.intent_patterns.items():
            for pattern in patterns:
                # Simple pattern matching
                if self._match_pattern(text_lower, pattern):
                    matched_intent = intent_name
                    confidence = 0.9
                    parameters = self._extract_parameters(text_lower, pattern)
                    break
            if matched_intent:
                break
        
        # If no pattern matched, use keyword matching
        if not matched_intent:
            matched_intent, confidence = self._keyword_classification(text_lower)
        
        # Add to history
        self.intent_history.append({
            'text': text_lower,
            'intent': matched_intent,
            'confidence': confidence,
            'timestamp': datetime.now().isoformat(),
            'entities': entities,
            'parameters': parameters
        })
        
        # Keep history limited
        if len(self.intent_history) > 100:
            self.intent_history = self.intent_history[-100:]
        
        return {
            'intent': matched_intent or 'unknown',
            'confidence': confidence,
            'entities': entities,
            'parameters': parameters,
            'context': self.context_window[-3:],  # Last 3 utterances
            'alternatives': self._get_alternative_intents(text_lower)
        }
    
    def _match_pattern(self, text: str, pattern: str) -> bool:
        """Match text against pattern with wildcards"""
        # Convert pattern to regex
        regex_pattern = pattern.replace('{', '(?P<').replace('}', '>[^ ]+)')
        regex_pattern = '^' + regex_pattern.replace(' ', '\\s+') + '$'
        
        try:
            match = re.match(regex_pattern, text, re.IGNORECASE)
            return match is not None
        except:
            return pattern in text
    
    def _extract_parameters(self, text: str, pattern: str) -> Dict:
        """Extract parameters from text using pattern"""
        parameters = {}
        
        # Simple extraction - in production use NLP
        if '{' in pattern and '}' in pattern:
            # Find all parameter placeholders
            param_names = re.findall(r'\{(\w+)\}', pattern)
            
            # Simple extraction logic
            for param in param_names:
                # Look for the parameter in text
                # This is simplified - would need proper NLP in production
                if param in ['app_name', 'file_name', 'query', 'recipient']:
                    # Extract the word after certain keywords
                    keywords = ['open', 'create', 'search', 'send', 'to']
                    for keyword in keywords:
                        if keyword in text:
                            parts = text.split(keyword)
                            if len(parts) > 1:
                                value = parts[1].strip()
                                if value:
                                    parameters[param] = value
                                    break
        
        return parameters
    
    def _extract_entities(self, text: str) -> List[Dict]:
        """Extract named entities from text"""
        entities = []
        
        # Simple entity extraction
        # In production, use spaCy or similar
        
        # Extract file names (ending with extensions)
        file_patterns = [
            r'\b\w+\.(txt|pdf|docx?|xlsx?|pptx?|jpg|png|gif|mp[34]|avi|mov)\b',
            r'file\s+([\w\s\-\.]+)',
            r'document\s+([\w\s\-\.]+)'
        ]
        
        for pattern in file_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                entities.append({
                    'text': match.group(),
                    'type': 'FILE',
                    'start': match.start(),
                    'end': match.end()
                })
        
        # Extract URLs
        url_pattern = r'https?://[^\s]+|www\.[^\s]+'
        url_matches = re.finditer(url_pattern, text)
        for match in url_matches:
            entities.append({
                'text': match.group(),
                'type': 'URL',
                'start': match.start(),
                'end': match.end()
            })
        
        # Extract email addresses
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        email_matches = re.finditer(email_pattern, text)
        for match in email_matches:
            entities.append({
                'text': match.group(),
                'type': 'EMAIL',
                'start': match.start(),
                'end': match.end()
            })
        
        return entities
    
    def _keyword_classification(self, text: str) -> Tuple[str, float]:
        """Classify intent based on keywords"""
        keyword_map = {
            'greeting': ['hello', 'hi', 'hey', 'morning', 'afternoon', 'evening'],
            'goodbye': ['bye', 'goodbye', 'see you', 'farewell'],
            'open': ['open', 'start', 'launch', 'run'],
            'close': ['close', 'exit', 'quit', 'stop'],
            'file': ['file', 'document', 'folder', 'directory'],
            'search': ['search', 'find', 'look up', 'google'],
            'system': ['shutdown', 'restart', 'sleep', 'volume', 'screenshot'],
            'help': ['help', 'emergency', '911', 'accident'],
            'email': ['email', 'mail', 'send', 'compose'],
            'question': ['what', 'how', 'who', 'when', 'where', 'why']
        }
        
        scores = {}
        for intent, keywords in keyword_map.items():
            score = sum(1 for keyword in keywords if keyword in text)
            if score > 0:
                scores[intent] = score
        
        if scores:
            best_intent = max(scores, key=scores.get)
            confidence = min(0.7, scores[best_intent] / 5)  # Normalize to 0-0.7
            return best_intent, confidence
        
        return 'unknown', 0.0
    
    def _get_alternative_intents(self, text: str) -> List[Dict]:
        """Get alternative intent classifications"""
        alternatives = []
        
        for intent_name in self.intent_patterns.keys():
            score = self._calculate_intent_score(text, intent_name)
            if score > 0.3:  # Threshold for alternatives
                alternatives.append({
                    'intent': intent_name,
                    'confidence': score
                })
        
        # Sort by confidence
        alternatives.sort(key=lambda x: x['confidence'], reverse=True)
        return alternatives[:3]  # Return top 3 alternatives
    
    def _calculate_intent_score(self, text: str, intent_name: str) -> float:
        """Calculate score for a specific intent"""
        patterns = self.intent_patterns.get(intent_name, [])
        
        max_score = 0.0
        for pattern in patterns:
            # Simple scoring based on keyword overlap
            pattern_words = set(pattern.lower().split())
            text_words = set(text.lower().split())
            
            common_words = pattern_words.intersection(text_words)
            if common_words:
                score = len(common_words) / len(pattern_words)
                max_score = max(max_score, score)
        
        return max_score
    
    def save_training_data(self, text: str, intent: str):
        """Save training data for future model improvement"""
        training_file = "data/training/intent_training.jsonl"
        os.makedirs(os.path.dirname(training_file), exist_ok=True)
        
        training_example = {
            'text': text,
            'intent': intent,
            'timestamp': datetime.now().isoformat(),
            'entities': self._extract_entities(text)
        }
        
        try:
            with open(training_file, 'a') as f:
                f.write(json.dumps(training_example) + '\n')
        except Exception as e:
            print(f"Error saving training data: {e}")
    
    def get_intent_statistics(self) -> Dict:
        """Get statistics about intent classification"""
        if not self.intent_history:
            return {"error": "No intent history"}
        
        intent_counts = {}
        for item in self.intent_history:
            intent = item['intent']
            intent_counts[intent] = intent_counts.get(intent, 0) + 1
        
        total = len(self.intent_history)
        
        return {
            'total_classifications': total,
            'intent_distribution': intent_counts,
            'most_common_intent': max(intent_counts, key=intent_counts.get) if intent_counts else None,
            'average_confidence': sum(item['confidence'] for item in self.intent_history) / total,
            'time_period': {
                'first': self.intent_history[0]['timestamp'],
                'last': self.intent_history[-1]['timestamp']
            }
        }