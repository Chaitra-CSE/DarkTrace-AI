import hashlib
import json
import time
from datetime import datetime
from typing import List, Dict

class Block:
    def __init__(self, index, timestamp, data, previous_hash):
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.hash = self.calculate_hash()
    
    def calculate_hash(self):
        block_string = json.dumps({
            "index": self.index,
            "timestamp": self.timestamp,
            "data": self.data,
            "previous_hash": self.previous_hash
        }, sort_keys=True)
        return hashlib.sha256(block_string.encode()).hexdigest()
    
    def to_dict(self):
        return {
            'index': self.index,
            'timestamp': datetime.fromtimestamp(self.timestamp).isoformat(),
            'data': self.data,
            'hash': self.hash,
            'previous_hash': self.previous_hash
        }

class BlockchainLog:
    def __init__(self):
        self.chain = [self.create_genesis_block()]
    
    def create_genesis_block(self):
        return Block(0, time.time(), {"type": "genesis", "message": "DarkTrace Blockchain Initialized"}, "0")
    
    def get_latest_block(self):
        return self.chain[-1]
    
    def add_block(self, data):
        latest_block = self.get_latest_block()
        new_block = Block(
            len(self.chain),
            time.time(),
            data,
            latest_block.hash
        )
        self.chain.append(new_block)
        return new_block
    
    def get_user_logs(self, user_id):
        """Get all logs for a specific user"""
        logs = []
        for block in self.chain:
            if block.data.get('user_id') == user_id or block.data.get('type') == 'genesis':
                logs.append(block.to_dict())
        return logs
    
    def get_all_logs(self):
        """Get all blockchain logs"""
        return [block.to_dict() for block in self.chain]
    
    def is_chain_valid(self):
        """Validate blockchain integrity"""
        for i in range(1, len(self.chain)):
            current_block = self.chain[i]
            previous_block = self.chain[i-1]
            
            if current_block.hash != current_block.calculate_hash():
                return False
            
            if current_block.previous_hash != previous_block.hash:
                return False
        
        return True

# Global blockchain instance
blockchain = BlockchainLog()