"""
Alert and notification models
"""
from sqlalchemy import Column, String, DateTime, Boolean, Integer, ForeignKey, Text, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
import enum

from app.db.session import Base


class AlertSeverity(str, enum.Enum):
    """Alert severity levels"""
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"


class AlertStatus(str, enum.Enum):
    """Alert status"""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged"
    RESOLVED = "resolved"


class AlertRule(Base):
    """
    Alert rules for monitoring conditions
    """
    __tablename__ = "alert_rules"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    
    # Rule type: device_down, high_cpu, high_memory, interface_down, etc.
    rule_type = Column(String(100), nullable=False)
    
    # Condition parameters (JSON)
    condition = Column(JSONB, nullable=False)
    # Example: {"metric": "cpu_usage", "operator": ">", "threshold": 90, "duration": 300}
    
    # Severity
    severity = Column(SQLEnum(AlertSeverity), default=AlertSeverity.INFO)
    
    # Target: specific device or all devices
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=True)
    device_type_filter = Column(String(50), nullable=True)  # Apply to specific device types
    
    # Status
    is_enabled = Column(Boolean, default=True)
    
    # Notification channels
    notify_email = Column(Boolean, default=False)
    email_addresses = Column(JSONB)  # List of email addresses
    notify_webhook = Column(Boolean, default=False)
    webhook_url = Column(String(500))
    notify_slack = Column(Boolean, default=False)
    slack_webhook_url = Column(String(500))
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, onupdate=datetime.utcnow)
    last_triggered = Column(DateTime)
    
    # Relationships
    device = relationship("Device", back_populates="alert_rules")
    alerts = relationship("Alert", back_populates="rule", cascade="all, delete-orphan")


class Alert(Base):
    """
    Generated alerts when rules are triggered
    """
    __tablename__ = "alerts"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Associated rule
    rule_id = Column(UUID(as_uuid=True), ForeignKey("alert_rules.id", ondelete="CASCADE"), nullable=True)
    
    # Alert details
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(SQLEnum(AlertSeverity), default=AlertSeverity.INFO)
    status = Column(SQLEnum(AlertStatus), default=AlertStatus.ACTIVE)
    
    # Target device
    device_id = Column(UUID(as_uuid=True), ForeignKey("devices.id", ondelete="CASCADE"), nullable=True)
    
    # Additional context
    details = Column(JSONB)  # Additional alert data
    
    # Timestamps
    triggered_at = Column(DateTime, default=datetime.utcnow, index=True)
    acknowledged_at = Column(DateTime)
    acknowledged_by = Column(String(100))
    resolved_at = Column(DateTime)
    resolved_by = Column(String(100))
    
    # Notification tracking
    email_sent = Column(Boolean, default=False)
    webhook_sent = Column(Boolean, default=False)
    slack_sent = Column(Boolean, default=False)
    
    # Relationships
    rule = relationship("AlertRule", back_populates="alerts")
    device = relationship("Device", back_populates="alerts")


class AlertNotification(Base):
    """
    Notification history for alerts
    """
    __tablename__ = "alert_notifications"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_id = Column(UUID(as_uuid=True), ForeignKey("alerts.id", ondelete="CASCADE"), nullable=False)
    
    # Notification details
    channel = Column(String(50), nullable=False)  # email, webhook, slack
    recipient = Column(String(500))  # Email address, webhook URL, etc.
    status = Column(String(50), nullable=False)  # sent, failed
    error_message = Column(Text)
    
    # Timestamps
    sent_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    alert = relationship("Alert")
