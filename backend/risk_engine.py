import time
from datetime import datetime
import random

class RiskEngine:
    def __init__(self):
        self.risk_factors = {
            'location_change': 30,
            'device_change': 25,
            'time_since_checkin': 0,
            'failed_logins': 0,
            'suspicious_hours': 15
        }
    
    def calculate_risk_score(self, user_data, current_ip=None, current_device=None):
        """Calculate risk score based on various factors"""
        score = 0
        
        # Factor 1: Location change simulation
        if user_data and user_data.get('last_location') and current_ip:
            if user_data['last_location'] != current_ip:
                score += self.risk_factors['location_change']
        
        # Factor 2: Device change
        if user_data and user_data.get('last_device') and current_device:
            if user_data['last_device'] != current_device:
                score += self.risk_factors['device_change']
        
        # Factor 3: Time since last check-in
        if user_data and user_data.get('last_checkin'):
            time_diff = time.time() - user_data['last_checkin']
            hours_since = time_diff / 3600
            if hours_since > 24:
                score += min(40, int(hours_since))
        
        # Factor 4: Failed login attempts simulation
        if user_data:
            failed_logins = user_data.get('failed_logins', 0)
            score += min(30, failed_logins * 5)
        
        # Factor 5: Suspicious hours (midnight to 5 AM)
        current_hour = datetime.now().hour
        if 0 <= current_hour <= 5:
            score += self.risk_factors['suspicious_hours']
        
        # Add random simulation factor for demo
        score += random.randint(0, 10)
        
        return min(100, score)
    
    def get_risk_level(self, score):
        """Get risk level based on score"""
        if score < 30:
            return "LOW", "🟢", "success"
        elif score < 60:
            return "MEDIUM", "🟡", "warning"
        else:
            return "HIGH", "🔴", "error"