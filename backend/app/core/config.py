from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings"""
    
    # Project Info
    PROJECT_NAME: str = "Network Topology Explorer"
    VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"
    
    # Database
    DATABASE_URL: str = "postgresql://admin:changeme@localhost:5432/network_topology"
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 40
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_CACHE_TTL: int = 300
    
    # Security
    SECRET_KEY: str = "change-this-to-a-random-secret-key-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # Encryption (loaded from environment only - see security.py)
    # ENCRYPTION_KEY: str = "set-in-environment-variable"
    
    # CORS
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    
    # Discovery Settings
    SNMP_TIMEOUT: int = 5
    SNMP_RETRIES: int = 3
    SSH_TIMEOUT: int = 30
    SSH_KEEPALIVE_INTERVAL: int = 10
    DISCOVERY_INTERVAL: int = 900  # 15 minutes
    POLLING_INTERVAL: int = 300    # 5 minutes
    METRICS_INTERVAL: int = 60     # 1 minute
    
    # Concurrency
    MAX_CONCURRENT_DEVICES: int = 10
    MAX_PARALLEL_SNMP: int = 20
    
    # Network Defaults
    DEFAULT_SSH_PORT: int = 22
    DEFAULT_SNMP_PORT: int = 161
    DEFAULT_SNMP_VERSION: str = "2c"
    
    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_FILE: str = "/var/log/network-topology/app.log"
    
    # Monitoring
    ENABLE_METRICS: bool = True
    METRICS_PORT: int = 9090
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # Session
    SESSION_EXPIRE_HOURS: int = 24
    
    # File Upload
    MAX_UPLOAD_SIZE: int = 10485760  # 10MB
    
    # Backup
    BACKUP_RETENTION_DAYS: int = 30
    CONFIG_BACKUP_PATH: str = "/var/backups/network-configs"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()


settings = get_settings()
