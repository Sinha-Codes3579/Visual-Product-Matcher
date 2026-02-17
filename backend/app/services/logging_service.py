import json
import time
import os
from datetime import datetime
from typing import Dict, Any, Optional
import logging
from logging.handlers import RotatingFileHandler

class LoggingStore:
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = log_dir
        os.makedirs(log_dir, exist_ok=True)
        
        # JSONL file for structured logging
        self.jsonl_path = os.path.join(log_dir, "requests.jsonl")
        
        # Setup Python logger
        self.logger = logging.getLogger("product_matcher")
        self.logger.setLevel(logging.INFO)
        
        # Rotating file handler
        handler = RotatingFileHandler(
            os.path.join(log_dir, "app.log"),
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
    
    def log(self, record: Dict[str, Any], level: str = "INFO"):
        """Log a record to JSONL and standard log"""
        # Add timestamp
        record['timestamp'] = datetime.utcnow().isoformat()
        record['timestamp_epoch'] = time.time()
        
        # Write to JSONL
        try:
            with open(self.jsonl_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(record) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to write to JSONL: {e}")
        
        # Write to standard logger
        log_msg = f"{record.get('endpoint', 'unknown')} - {record.get('status', 'unknown')}"
        if level == "ERROR":
            self.logger.error(log_msg, extra=record)
        else:
            self.logger.info(log_msg, extra=record)
    
    def log_request(self, endpoint: str, method: str, ip: str, user_agent: str):
        """Log API request"""
        self.log({
            'type': 'request',
            'endpoint': endpoint,
            'method': method,
            'ip': ip,
            'user_agent': user_agent
        })
    
    def log_response(self, endpoint: str, status_code: int, response_time_ms: float):
        """Log API response"""
        self.log({
            'type': 'response',
            'endpoint': endpoint,
            'status_code': status_code,
            'response_time_ms': response_time_ms
        })
    
    def log_error(self, endpoint: str, error: str, traceback: Optional[str] = None):
        """Log error"""
        record = {
            'type': 'error',
            'endpoint': endpoint,
            'error': error
        }
        if traceback:
            record['traceback'] = traceback
        self.log(record, level="ERROR")
    
    def get_recent_logs(self, limit: int = 100) -> list:
        """Get recent logs from JSONL file"""
        logs = []
        try:
            with open(self.jsonl_path, 'r', encoding='utf-8') as f:
                for line in f:
                    try:
                        logs.append(json.loads(line))
                    except:
                        continue
            return logs[-limit:]
        except:
            return []