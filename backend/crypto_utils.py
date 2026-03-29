from cryptography.fernet import Fernet
import base64
import os
import hashlib

class CryptoUtils:
    def __init__(self):
        self.key = None
    
    def generate_key_from_password(self, password: str):
        """Generate encryption key from user password"""
        # Use SHA256 to generate a consistent key from password
        key = hashlib.sha256(password.encode()).digest()
        # Convert to base64 for Fernet
        key_base64 = base64.urlsafe_b64encode(key)
        return key_base64
    
    def encrypt_data(self, data: str, password: str):
        """Encrypt sensitive data using user's password"""
        key = self.generate_key_from_password(password)
        f = Fernet(key)
        encrypted_data = f.encrypt(data.encode())
        
        return {
            'encrypted_data': encrypted_data.decode(),
            'salt': base64.b64encode(key).decode()  # Store key hash as salt
        }
    
    def decrypt_data(self, encrypted_data: str, password: str, salt_b64: str):
        """Decrypt data using user's password"""
        key = self.generate_key_from_password(password)
        f = Fernet(key)
        decrypted_data = f.decrypt(encrypted_data.encode())
        return decrypted_data.decode()