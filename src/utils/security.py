from cryptography.fernet import Fernet
import hashlib
import os
import json

class SecurityManager:
    def __init__(self):
        self.key_path = "config/secret.key"
        self.encryption_key = self._load_or_create_key()
        self.cipher = Fernet(self.encryption_key)
        
    def _load_or_create_key(self):
        """Load or create encryption key"""
        if os.path.exists(self.key_path):
            with open(self.key_path, 'rb') as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(self.key_path, 'wb') as f:
                f.write(key)
            return key
    
    def encrypt_data(self, data):
        """Encrypt sensitive data"""
        if isinstance(data, dict):
            data = json.dumps(data).encode()
        elif isinstance(data, str):
            data = data.encode()
        
        encrypted = self.cipher.encrypt(data)
        return encrypted
    
    def decrypt_data(self, encrypted_data):
        """Decrypt data"""
        decrypted = self.cipher.decrypt(encrypted_data)
        try:
            return json.loads(decrypted.decode())
        except:
            return decrypted.decode()
    
    def hash_sensitive_info(self, data):
        """Hash sensitive information"""
        return hashlib.sha256(data.encode()).hexdigest()
    
    def secure_delete(self, filepath, passes=3):
        """Securely delete files"""
        try:
            length = os.path.getsize(filepath)
            with open(filepath, "ba+") as f:
                for _ in range(passes):
                    f.seek(0)
                    f.write(os.urandom(length))
            os.remove(filepath)
            return True
        except:
            return False
    
    def check_permissions(self, operation, path=None):
        """Check if operation is allowed"""
        restricted_operations = [
            'format',
            'delete_system_files',
            'modify_registry'
        ]
        
        restricted_paths = [
            '/system',
            '/windows',
            '/etc',
            '/bin',
            '/usr'
        ]
        
        if operation in restricted_operations:
            return False
        
        if path:
            for restricted in restricted_paths:
                if restricted in path.lower():
                    return False
        
        return True