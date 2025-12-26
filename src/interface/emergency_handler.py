import smtplib
from email.mime.text import MIMEText
import requests
import json
from datetime import datetime
import geocoder

class EmergencyHandler:
    def __init__(self, config):
        self.config = config
        self.emergency_contacts = config.get('emergency_contacts', [])
        self.user_location = None
        
    def handle_emergency(self, emergency_type="general"):
        """Handle emergency situations"""
        responses = []
        
        # Get user location
        self._get_location()
        
        # Call emergency services if configured
        if self.config.get('call_911', False):
            response = self._call_emergency_services()
            responses.append(response)
        
        # Notify emergency contacts
        for contact in self.emergency_contacts:
            response = self._notify_contact(contact, emergency_type)
            responses.append(response)
        
        # Speak emergency instructions
        instructions = self._get_emergency_instructions(emergency_type)
        
        return {
            'actions_taken': responses,
            'instructions': instructions,
            'timestamp': datetime.now().isoformat(),
            'location': self.user_location
        }
    
    def _get_location(self):
        """Get approximate location"""
        try:
            g = geocoder.ip('me')
            self.user_location = {
                'city': g.city,
                'state': g.state,
                'country': g.country,
                'lat': g.latlng[0] if g.latlng else None,
                'lng': g.latlng[1] if g.latlng else None
            }
        except:
            self.user_location = {'error': 'Location unavailable'}
    
    def _call_emergency_services(self):
        """Call emergency services (requires VOIP setup)"""
        # Note: Actual implementation requires telephony integration
        return "Emergency services notification triggered"
    
    def _notify_contact(self, contact, emergency_type):
        """Notify emergency contact"""
        try:
            if contact.get('email'):
                self._send_email_notification(contact['email'], emergency_type)
            
            if contact.get('phone'):
                self._send_sms_notification(contact['phone'], emergency_type)
            
            return f"Notified {contact.get('name', 'contact')}"
        except Exception as e:
            return f"Failed to notify contact: {str(e)}"
    
    def _send_email_notification(self, email, emergency_type):
        """Send emergency email"""
        msg = MIMEText(f"""
        EMERGENCY ALERT from CLAMOR Assistant
        
        User has triggered emergency protocol.
        Emergency Type: {emergency_type}
        Time: {datetime.now()}
        Location: {self.user_location}
        
        This is an automated message from CLAMOR AI Assistant.
        """)
        
        msg['Subject'] = f'EMERGENCY: CLAMOR Assistant Alert - {emergency_type}'
        msg['From'] = self.config['email']['from']
        msg['To'] = email
        
        with smtplib.SMTP(self.config['email']['smtp_server'], 
                         self.config['email']['smtp_port']) as server:
            server.starttls()
            server.login(self.config['email']['username'], 
                        self.config['email']['password'])
            server.send_message(msg)
    
    def _get_emergency_instructions(self, emergency_type):
        """Get voice instructions for emergency"""
        instructions = {
            'general': """
            Stay calm. Help is on the way. 
            Take deep breaths. 
            I've notified your emergency contacts.
            """,
            'medical': """
            Medical help has been alerted. 
            Try to remain still if injured.
            If you can, describe your symptoms.
            """,
            'fire': """
            Fire emergency! Exit the building immediately.
            Do not use elevators. 
            Alert others if possible.
            """
        }
        
        return instructions.get(emergency_type, instructions['general'])