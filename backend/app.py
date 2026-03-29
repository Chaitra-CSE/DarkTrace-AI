from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from pymongo import MongoClient
from datetime import datetime, timedelta
import os
import json
import time
import random
from dotenv import load_dotenv
from crypto_utils import CryptoUtils
from risk_engine import RiskEngine
from blockchain_log import blockchain

load_dotenv()

app = Flask(__name__)
CORS(app)

# Configuration
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'darktrace-secret-key-2024')
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
jwt = JWTManager(app)

# MongoDB connection
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
client = MongoClient(MONGO_URI)
db = client['darktrace']

# Collections
users_collection = db['users']
data_collection = db['encrypted_data']
contacts_collection = db['trusted_contacts']
checkins_collection = db['checkins']
triggers_collection = db['triggers']

# Create indexes for better performance
users_collection.create_index('username', unique=True)
checkins_collection.create_index([('user_id', 1), ('timestamp', -1)])

# Initialize utilities
crypto_utils = CryptoUtils()
risk_engine = RiskEngine()

def simulate_email_send(to_email, subject, body):
    """Simulate email sending"""
    log_entry = {
        'to': to_email,
        'subject': subject,
        'body': body[:200],  # Truncate for display
        'timestamp': datetime.now().isoformat(),
        'status': 'sent'
    }
    
    # Log to blockchain
    blockchain.add_block({
        'type': 'email_sent',
        'data': log_entry
    })
    
    print(f"\n📧 [EMAIL SIMULATION]")
    print(f"   To: {to_email}")
    print(f"   Subject: {subject}")
    print(f"   Body: {body[:100]}...")
    
    return log_entry

def evaluate_trigger(user_id):
    """Evaluate if trigger conditions are met"""
    user_data = users_collection.find_one({'username': user_id})
    if not user_data:
        return None
    
    # Get last check-in
    last_checkin = checkins_collection.find_one(
        {'user_id': user_id},
        sort=[('timestamp', -1)]
    )
    
    # Get active trigger
    active_trigger = triggers_collection.find_one({
        'user_id': user_id,
        'status': 'active'
    })
    
    current_time = time.time()
    last_checkin_time = last_checkin['timestamp'] if last_checkin else 0
    time_since_checkin = current_time - last_checkin_time
    
    # Check conditions
    risk_score = risk_engine.calculate_risk_score(user_data)
    high_risk = risk_score > 70
    missed_checkin = time_since_checkin > 86400  # 24 hours
    
    if (missed_checkin or high_risk) and not active_trigger:
        # Start countdown trigger
        trigger_data = {
            'user_id': user_id,
            'status': 'active',
            'stage': 1,
            'triggered_at': current_time,
            'risk_score': risk_score,
            'reason': 'high_risk' if high_risk else 'missed_checkin',
            'countdown_start': current_time
        }
        triggers_collection.insert_one(trigger_data)
        
        # Log trigger start
        blockchain.add_block({
            'user_id': user_id,
            'type': 'trigger_activated',
            'data': trigger_data
        })
        
        return {'trigger_active': True, 'stage': 1}
    
    elif active_trigger:
        # Check if stage should progress
        time_since_trigger = current_time - active_trigger['triggered_at']
        
        # Stage progression: 5 seconds per stage for demo
        if time_since_trigger > 15 and active_trigger['stage'] < 3:
            triggers_collection.update_one(
                {'_id': active_trigger['_id']},
                {'$set': {'stage': 3}}
            )
            execute_data_release(user_id, stage=3)
            return {'trigger_active': True, 'stage': 3}
            
        elif time_since_trigger > 10 and active_trigger['stage'] < 2:
            triggers_collection.update_one(
                {'_id': active_trigger['_id']},
                {'$set': {'stage': 2}}
            )
            execute_data_release(user_id, stage=2)
            return {'trigger_active': True, 'stage': 2}
            
        elif time_since_trigger > 5 and active_trigger['stage'] == 1:
            execute_alert_notification(user_id)
            triggers_collection.update_one(
                {'_id': active_trigger['_id']},
                {'$set': {'stage': 1.5}}
            )
        
        return {'trigger_active': True, 'stage': active_trigger['stage']}
    
    return {'trigger_active': False, 'stage': 0}

def execute_alert_notification(user_id):
    """Stage 1: Send alert notifications to trusted contacts"""
    contacts = contacts_collection.find({'user_id': user_id})
    
    for contact in contacts:
        simulate_email_send(
            contact['email'],
            "🚨 URGENT: DarkTrace Security Alert",
            f"""
            Alert: User {user_id} has missed check-in or unusual activity detected.
            Countdown timer has been activated.
            Stage 1: Immediate notification sent.
            
            Action Required: If this is an emergency, please contact the authorities.
            """
        )
    
    # Log to blockchain
    blockchain.add_block({
        'user_id': user_id,
        'type': 'stage_1_alert',
        'timestamp': time.time(),
        'contacts_notified': len(list(contacts))
    })

def execute_data_release(user_id, stage=2):
    """Stage 2 or 3: Release data to contacts"""
    # Get user's encrypted data
    user_data = data_collection.find_one({'user_id': user_id})
    contacts = list(contacts_collection.find({'user_id': user_id}))
    
    if not contacts:
        return
    
    if stage == 2:
        # Partial release (metadata only)
        release_data = {
            'type': 'partial',
            'metadata': user_data.get('metadata', {}) if user_data else {},
            'message': '⚠️ Stage 2: Partial information release triggered due to security concern.',
            'timestamp': datetime.now().isoformat()
        }
        
        for contact in contacts:
            simulate_email_send(
                contact['email'],
                "⚠️ DarkTrace: Stage 2 - Partial Data Release",
                json.dumps(release_data, indent=2)
            )
        
        blockchain.add_block({
            'user_id': user_id,
            'type': 'stage_2_partial_release',
            'timestamp': time.time(),
            'contacts_notified': len(contacts)
        })
        
    elif stage == 3:
        # Full release
        release_data = {
            'type': 'full',
            'encrypted_data_preview': user_data['encrypted_content'][:200] + "..." if user_data else "No data stored",
            'message': '🚨 EMERGENCY: FULL DATA RELEASE TRIGGERED! This is a critical security event.',
            'timestamp': datetime.now().isoformat(),
            'action_required': 'Immediate attention required for user safety'
        }
        
        for contact in contacts:
            simulate_email_send(
                contact['email'],
                "🔴 URGENT: DarkTrace - Full Data Release",
                json.dumps(release_data, indent=2)
            )
        
        blockchain.add_block({
            'user_id': user_id,
            'type': 'stage_3_full_release',
            'timestamp': time.time(),
            'emergency': True,
            'contacts_notified': len(contacts)
        })
        
        # Mark trigger as completed
        triggers_collection.update_one(
            {'user_id': user_id, 'status': 'active'},
            {'$set': {'status': 'completed', 'completed_at': time.time()}}
        )

# API Endpoints
@app.route('/api/signup', methods=['POST'])
def signup():
    try:
        data = request.json
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        
        if users_collection.find_one({'username': username}):
            return jsonify({'error': 'Username already exists'}), 400
        
        # Hash password
        import bcrypt
        salt = bcrypt.gensalt()
        password_hash = bcrypt.hashpw(password.encode('utf-8'), salt)
        
        user = {
            'username': username,
            'email': email,
            'password_hash': password_hash.decode('utf-8'),
            'salt': salt.decode('utf-8'),
            'created_at': datetime.now(),
            'last_location': 'default',
            'last_device': 'default',
            'failed_logins': 0,
            'last_checkin': None
        }
        
        users_collection.insert_one(user)
        
        # Log to blockchain
        blockchain.add_block({
            'user_id': username,
            'type': 'user_created',
            'timestamp': time.time()
        })
        
        return jsonify({'message': 'User created successfully'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        
        user = users_collection.find_one({'username': username})
        
        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        import bcrypt
        if not bcrypt.checkpw(password.encode('utf-8'), user['password_hash'].encode('utf-8')):
            # Increment failed login attempts
            users_collection.update_one(
                {'username': username},
                {'$inc': {'failed_logins': 1}}
            )
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Reset failed logins
        users_collection.update_one(
            {'username': username},
            {'$set': {
                'failed_logins': 0,
                'last_location': data.get('location', 'unknown'),
                'last_device': data.get('device', 'unknown')
            }}
        )
        
        access_token = create_access_token(identity=username)
        
        # Log to blockchain
        blockchain.add_block({
            'user_id': username,
            'type': 'user_login',
            'timestamp': time.time()
        })
        
        return jsonify({'access_token': access_token, 'username': username}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/store-data', methods=['POST'])
@jwt_required()
def store_data():
    try:
        username = get_jwt_identity()
        data = request.json
        sensitive_text = data.get('sensitive_text')
        password = data.get('password')
        
        if not sensitive_text or not password:
            return jsonify({'error': 'Missing required fields'}), 400
        
        # Encrypt the data
        encrypted = crypto_utils.encrypt_data(sensitive_text, password)
        
        # Store in database
        data_record = {
            'user_id': username,
            'encrypted_content': encrypted['encrypted_data'],
            'salt': encrypted['salt'],
            'metadata': {
                'size': len(sensitive_text),
                'stored_at': datetime.now().isoformat(),
                'type': 'sensitive_data'
            },
            'created_at': datetime.now()
        }
        
        # Update or insert
        data_collection.update_one(
            {'user_id': username},
            {'$set': data_record},
            upsert=True
        )
        
        # Log to blockchain
        blockchain.add_block({
            'user_id': username,
            'type': 'data_stored',
            'timestamp': time.time(),
            'data_size': len(sensitive_text)
        })
        
        return jsonify({'message': 'Data stored securely'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/retrieve-data', methods=['POST'])
@jwt_required()
def retrieve_data():
    try:
        username = get_jwt_identity()
        data = request.json
        password = data.get('password')
        
        stored_data = data_collection.find_one({'user_id': username})
        
        if not stored_data:
            return jsonify({'error': 'No data found'}), 404
        
        decrypted = crypto_utils.decrypt_data(
            stored_data['encrypted_content'],
            password,
            stored_data['salt']
        )
        return jsonify({'data': decrypted}), 200
    except Exception as e:
        return jsonify({'error': 'Decryption failed. Wrong password or corrupted data.'}), 400

@app.route('/api/checkin', methods=['POST'])
@jwt_required()
def checkin():
    try:
        username = get_jwt_identity()
        data = request.json
        
        checkin_record = {
            'user_id': username,
            'timestamp': time.time(),
            'location': data.get('location', 'unknown'),
            'device_info': data.get('device_info', 'unknown'),
            'datetime': datetime.now().isoformat()
        }
        
        checkins_collection.insert_one(checkin_record)
        
        # Update user's last check-in
        users_collection.update_one(
            {'username': username},
            {'$set': {'last_checkin': time.time()}}
        )
        
        # Cancel any active triggers
        triggers_collection.update_many(
            {'user_id': username, 'status': 'active'},
            {'$set': {'status': 'cancelled', 'cancelled_at': time.time()}}
        )
        
        # Log to blockchain
        blockchain.add_block({
            'user_id': username,
            'type': 'checkin',
            'timestamp': time.time()
        })
        
        return jsonify({'message': 'Check-in successful', 'timestamp': time.time()}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/add-contact', methods=['POST'])
@jwt_required()
def add_contact():
    try:
        username = get_jwt_identity()
        data = request.json
        email = data.get('email')
        name = data.get('name', '')
        
        contact = {
            'user_id': username,
            'email': email,
            'name': name,
            'added_at': datetime.now()
        }
        
        contacts_collection.insert_one(contact)
        
        # Log to blockchain
        blockchain.add_block({
            'user_id': username,
            'type': 'contact_added',
            'email': email,
            'timestamp': time.time()
        })
        
        return jsonify({'message': 'Contact added successfully'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/contacts', methods=['GET'])
@jwt_required()
def get_contacts():
    try:
        username = get_jwt_identity()
        contacts = list(contacts_collection.find({'user_id': username}, {'_id': 0}))
        return jsonify({'contacts': contacts}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/status', methods=['GET'])
@jwt_required()
def get_status():
    try:
        username = get_jwt_identity()
        
        # Get last check-in
        last_checkin = checkins_collection.find_one(
            {'user_id': username},
            sort=[('timestamp', -1)]
        )
        
        # Get user data
        user_data = users_collection.find_one({'username': username})
        
        # Calculate risk score
        risk_score = risk_engine.calculate_risk_score(user_data or {})
        risk_level, risk_icon, risk_color = risk_engine.get_risk_level(risk_score)
        
        # Check trigger status
        trigger_status = evaluate_trigger(username)
        active_trigger = triggers_collection.find_one({
            'user_id': username,
            'status': 'active'
        })
        
        # Calculate countdown if trigger active
        countdown = 0
        if active_trigger:
            time_elapsed = time.time() - active_trigger['triggered_at']
            if time_elapsed < 15:
                countdown = 15 - time_elapsed
        
        # Get contacts count
        contacts_count = contacts_collection.count_documents({'user_id': username})
        
        # Get blockchain logs
        logs = blockchain.get_user_logs(username)[-10:]
        
        return jsonify({
            'last_checkin': last_checkin['timestamp'] if last_checkin else None,
            'risk_score': risk_score,
            'risk_level': risk_level,
            'risk_icon': risk_icon,
            'risk_color': risk_color,
            'trigger_active': trigger_status['trigger_active'],
            'trigger_stage': trigger_status.get('stage', 0),
            'countdown': countdown,
            'blockchain_logs': logs,
            'blockchain_valid': blockchain.is_chain_valid(),
            'contacts_count': contacts_count
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/evaluate-trigger', methods=['POST'])
@jwt_required()
def evaluate_trigger_endpoint():
    username = get_jwt_identity()
    result = evaluate_trigger(username)
    return jsonify(result), 200

@app.route('/api/blockchain-logs', methods=['GET'])
@jwt_required()
def get_blockchain_logs():
    try:
        username = get_jwt_identity()
        logs = blockchain.get_user_logs(username)
        return jsonify({
            'logs': logs,
            'chain_valid': blockchain.is_chain_valid(),
            'chain_length': len(blockchain.chain)
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    try:
        # Test MongoDB connection
        client.admin.command('ping')
        return jsonify({
            'status': 'healthy',
            'mongodb': 'connected',
            'mongodb_version': client.server_info()['version']
        }), 200
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

if __name__ == '__main__':
    print("🚀 DarkTrace Backend Server Starting...")
    print(f"📊 MongoDB: {MONGO_URI}")
    print(f"🔐 JWT Secret: {'*' * 20}")
    print("=" * 50)
    app.run(debug=True, port=5000, host='0.0.0.0')