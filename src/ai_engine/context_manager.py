import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import threading
import time

class ContextManager:
    def __init__(self, max_context_length: int = 50, max_sessions: int = 100):
        self.max_context_length = max_context_length
        self.max_sessions = max_sessions
        self.current_session = None
        self.sessions = {}
        self.session_file = "data/context/sessions.json"
        
        self._load_sessions()
        self._cleanup_thread = threading.Thread(target=self._periodic_cleanup, daemon=True)
        self._cleanup_thread.start()
    
    def _load_sessions(self):
        """Load sessions from disk"""
        try:
            if os.path.exists(self.session_file):
                with open(self.session_file, 'r') as f:
                    self.sessions = json.load(f)
        except Exception as e:
            print(f"Error loading sessions: {e}")
            self.sessions = {}
    
    def _save_sessions(self):
        """Save sessions to disk"""
        try:
            os.makedirs(os.path.dirname(self.session_file), exist_ok=True)
            with open(self.session_file, 'w') as f:
                json.dump(self.sessions, f, indent=2)
        except Exception as e:
            print(f"Error saving sessions: {e}")
    
    def create_session(self, session_id: str = None, metadata: Dict = None) -> str:
        """Create a new conversation session"""
        if session_id is None:
            session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        self.sessions[session_id] = {
            'id': session_id,
            'created_at': datetime.now().isoformat(),
            'last_activity': datetime.now().isoformat(),
            'context': [],
            'metadata': metadata or {},
            'variables': {},
            'state': 'active'
        }
        
        self.current_session = session_id
        self._save_sessions()
        
        return session_id
    
    def add_to_context(self, role: str, content: str, session_id: str = None):
        """Add message to context"""
        if session_id is None:
            session_id = self.current_session
        
        if session_id not in self.sessions:
            self.create_session(session_id)
        
        message = {
            'role': role,  # 'user', 'assistant', or 'system'
            'content': content,
            'timestamp': datetime.now().isoformat()
        }
        
        self.sessions[session_id]['context'].append(message)
        self.sessions[session_id]['last_activity'] = datetime.now().isoformat()
        
        # Trim context if too long
        if len(self.sessions[session_id]['context']) > self.max_context_length:
            self.sessions[session_id]['context'] = self.sessions[session_id]['context'][-self.max_context_length:]
        
        self._save_sessions()
    
    def get_context(self, session_id: str = None, max_messages: int = None) -> List[Dict]:
        """Get conversation context"""
        if session_id is None:
            session_id = self.current_session
        
        if session_id not in self.sessions:
            return []
        
        context = self.sessions[session_id]['context']
        
        if max_messages:
            context = context[-max_messages:]
        
        return context
    
    def set_variable(self, name: str, value: Any, session_id: str = None):
        """Set a session variable"""
        if session_id is None:
            session_id = self.current_session
        
        if session_id not in self.sessions:
            self.create_session(session_id)
        
        self.sessions[session_id]['variables'][name] = {
            'value': value,
            'set_at': datetime.now().isoformat()
        }
        
        self._save_sessions()
    
    def get_variable(self, name: str, session_id: str = None) -> Optional[Any]:
        """Get a session variable"""
        if session_id is None:
            session_id = self.current_session
        
        if session_id in self.sessions:
            var = self.sessions[session_id]['variables'].get(name)
            if var:
                return var['value']
        
        return None
    
    def update_metadata(self, key: str, value: Any, session_id: str = None):
        """Update session metadata"""
        if session_id is None:
            session_id = self.current_session
        
        if session_id not in self.sessions:
            self.create_session(session_id)
        
        self.sessions[session_id]['metadata'][key] = value
        self._save_sessions()
    
    def get_session_summary(self, session_id: str = None) -> Dict:
        """Get session summary"""
        if session_id is None:
            session_id = self.current_session
        
        if session_id not in self.sessions:
            return {}
        
        session = self.sessions[session_id]
        
        # Count messages by role
        role_counts = {}
        for message in session['context']:
            role = message['role']
            role_counts[role] = role_counts.get(role, 0) + 1
        
        return {
            'id': session['id'],
            'created_at': session['created_at'],
            'last_activity': session['last_activity'],
            'message_count': len(session['context']),
            'role_counts': role_counts,
            'variables': len(session['variables']),
            'metadata': session['metadata'],
            'state': session['state']
        }
    
    def end_session(self, session_id: str = None):
        """End a session"""
        if session_id is None:
            session_id = self.current_session
        
        if session_id in self.sessions:
            self.sessions[session_id]['state'] = 'ended'
            self.sessions[session_id]['ended_at'] = datetime.now().isoformat()
            
            if session_id == self.current_session:
                self.current_session = None
            
            self._save_sessions()
    
    def _periodic_cleanup(self):
        """Periodically clean up old sessions"""
        while True:
            time.sleep(3600)  # Run every hour
            
            try:
                expired_sessions = []
                expiration_time = datetime.now() - timedelta(days=7)  # Keep for 7 days
                
                for session_id, session in list(self.sessions.items()):
                    last_activity = datetime.fromisoformat(session['last_activity'])
                    
                    # Remove inactive sessions older than 7 days
                    if last_activity < expiration_time and session['state'] == 'ended':
                        expired_sessions.append(session_id)
                
                # Remove expired sessions
                for session_id in expired_sessions:
                    del self.sessions[session_id]
                
                if expired_sessions:
                    self._save_sessions()
                    print(f"Cleaned up {len(expired_sessions)} expired sessions")
                    
            except Exception as e:
                print(f"Error in session cleanup: {e}")
    
    def search_context(self, query: str, session_id: str = None) -> List[Dict]:
        """Search for messages containing query"""
        if session_id is None:
            session_id = self.current_session
        
        if session_id not in self.sessions:
            return []
        
        results = []
        query_lower = query.lower()
        
        for message in self.sessions[session_id]['context']:
            if query_lower in message['content'].lower():
                results.append(message)
        
        return results
    
    def export_session(self, session_id: str = None) -> Dict:
        """Export session data"""
        if session_id is None:
            session_id = self.current_session
        
        if session_id not in self.sessions:
            return {}
        
        session = self.sessions[session_id].copy()
        
        # Add statistics
        session['statistics'] = {
            'total_messages': len(session['context']),
            'user_messages': len([m for m in session['context'] if m['role'] == 'user']),
            'assistant_messages': len([m for m in session['context'] if m['role'] == 'assistant']),
            'session_duration': self._calculate_session_duration(session)
        }
        
        return session
    
    def _calculate_session_duration(self, session: Dict) -> Optional[str]:
        """Calculate session duration"""
        try:
            created_at = datetime.fromisoformat(session['created_at'])
            
            if 'ended_at' in session:
                ended_at = datetime.fromisoformat(session['ended_at'])
                duration = ended_at - created_at
            else:
                duration = datetime.now() - created_at
            
            # Format duration
            hours, remainder = divmod(duration.total_seconds(), 3600)
            minutes, seconds = divmod(remainder, 60)
            
            return f"{int(hours)}h {int(minutes)}m {int(seconds)}s"
        except:
            return None
    
    def get_all_sessions(self, include_context: bool = False) -> List[Dict]:
        """Get all sessions"""
        sessions_list = []
        
        for session_id, session in self.sessions.items():
            session_data = {
                'id': session_id,
                'created_at': session['created_at'],
                'last_activity': session['last_activity'],
                'state': session['state'],
                'message_count': len(session['context']),
                'variables_count': len(session['variables'])
            }
            
            if include_context:
                session_data['context'] = session['context']
                session_data['variables'] = session['variables']
                session_data['metadata'] = session['metadata']
            
            sessions_list.append(session_data)
        
        # Sort by last activity (most recent first)
        sessions_list.sort(key=lambda x: x['last_activity'], reverse=True)
        
        return sessions_list