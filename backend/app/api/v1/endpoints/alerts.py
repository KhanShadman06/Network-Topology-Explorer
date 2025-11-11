"""
Alert management endpoints
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.db.session import get_db
from app.db.models.alert import Alert, AlertRule, AlertSeverity, AlertStatus, AlertNotification

router = APIRouter()


class AlertRuleCreate(BaseModel):
    name: str
    description: Optional[str] = None
    rule_type: str
    condition: dict
    severity: AlertSeverity
    device_id: Optional[str] = None
    device_type_filter: Optional[str] = None
    is_enabled: bool = True
    notify_email: bool = False
    email_addresses: Optional[List[EmailStr]] = None
    notify_webhook: bool = False
    webhook_url: Optional[str] = None
    notify_slack: bool = False
    slack_webhook_url: Optional[str] = None


class AlertRuleUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    condition: Optional[dict] = None
    severity: Optional[AlertSeverity] = None
    is_enabled: Optional[bool] = None
    notify_email: Optional[bool] = None
    email_addresses: Optional[List[EmailStr]] = None
    notify_webhook: Optional[bool] = None
    webhook_url: Optional[str] = None
    notify_slack: Optional[bool] = None
    slack_webhook_url: Optional[str] = None


class AlertRuleResponse(BaseModel):
    id: str
    name: str
    description: Optional[str]
    rule_type: str
    condition: dict
    severity: str
    device_id: Optional[str]
    device_type_filter: Optional[str]
    is_enabled: bool
    created_at: str
    last_triggered: Optional[str]


class AlertResponse(BaseModel):
    id: str
    rule_id: Optional[str]
    title: str
    message: str
    severity: str
    status: str
    device_id: Optional[str]
    triggered_at: str
    acknowledged_at: Optional[str]
    resolved_at: Optional[str]


# Alert Rules Endpoints

@router.get("/rules", response_model=List[AlertRuleResponse])
async def list_alert_rules(
    enabled_only: bool = False,
    db: Session = Depends(get_db)
):
    """List all alert rules"""
    query = db.query(AlertRule)
    
    if enabled_only:
        query = query.filter(AlertRule.is_enabled == True)
    
    rules = query.all()
    
    return [
        AlertRuleResponse(
            id=str(rule.id),
            name=rule.name,
            description=rule.description,
            rule_type=rule.rule_type,
            condition=rule.condition,
            severity=rule.severity.value,
            device_id=str(rule.device_id) if rule.device_id else None,
            device_type_filter=rule.device_type_filter,
            is_enabled=rule.is_enabled,
            created_at=str(rule.created_at),
            last_triggered=str(rule.last_triggered) if rule.last_triggered else None
        )
        for rule in rules
    ]


@router.post("/rules", response_model=AlertRuleResponse, status_code=201)
async def create_alert_rule(
    rule_data: AlertRuleCreate,
    db: Session = Depends(get_db)
):
    """Create a new alert rule"""
    device_uuid = None
    if rule_data.device_id:
        try:
            device_uuid = UUID(rule_data.device_id)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid device ID format")
    
    rule = AlertRule(
        name=rule_data.name,
        description=rule_data.description,
        rule_type=rule_data.rule_type,
        condition=rule_data.condition,
        severity=rule_data.severity,
        device_id=device_uuid,
        device_type_filter=rule_data.device_type_filter,
        is_enabled=rule_data.is_enabled,
        notify_email=rule_data.notify_email,
        email_addresses=rule_data.email_addresses,
        notify_webhook=rule_data.notify_webhook,
        webhook_url=rule_data.webhook_url,
        notify_slack=rule_data.notify_slack,
        slack_webhook_url=rule_data.slack_webhook_url
    )
    
    db.add(rule)
    db.commit()
    db.refresh(rule)
    
    return AlertRuleResponse(
        id=str(rule.id),
        name=rule.name,
        description=rule.description,
        rule_type=rule.rule_type,
        condition=rule.condition,
        severity=rule.severity.value,
        device_id=str(rule.device_id) if rule.device_id else None,
        device_type_filter=rule.device_type_filter,
        is_enabled=rule.is_enabled,
        created_at=str(rule.created_at),
        last_triggered=str(rule.last_triggered) if rule.last_triggered else None
    )


@router.put("/rules/{rule_id}", response_model=AlertRuleResponse)
async def update_alert_rule(
    rule_id: str,
    rule_data: AlertRuleUpdate,
    db: Session = Depends(get_db)
):
    """Update an alert rule"""
    try:
        rule_uuid = UUID(rule_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid rule ID format")
    
    rule = db.query(AlertRule).filter(AlertRule.id == rule_uuid).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    
    # Update fields
    if rule_data.name is not None:
        rule.name = rule_data.name
    if rule_data.description is not None:
        rule.description = rule_data.description
    if rule_data.condition is not None:
        rule.condition = rule_data.condition
    if rule_data.severity is not None:
        rule.severity = rule_data.severity
    if rule_data.is_enabled is not None:
        rule.is_enabled = rule_data.is_enabled
    if rule_data.notify_email is not None:
        rule.notify_email = rule_data.notify_email
    if rule_data.email_addresses is not None:
        rule.email_addresses = rule_data.email_addresses
    if rule_data.notify_webhook is not None:
        rule.notify_webhook = rule_data.notify_webhook
    if rule_data.webhook_url is not None:
        rule.webhook_url = rule_data.webhook_url
    if rule_data.notify_slack is not None:
        rule.notify_slack = rule_data.notify_slack
    if rule_data.slack_webhook_url is not None:
        rule.slack_webhook_url = rule_data.slack_webhook_url
    
    db.commit()
    db.refresh(rule)
    
    return AlertRuleResponse(
        id=str(rule.id),
        name=rule.name,
        description=rule.description,
        rule_type=rule.rule_type,
        condition=rule.condition,
        severity=rule.severity.value,
        device_id=str(rule.device_id) if rule.device_id else None,
        device_type_filter=rule.device_type_filter,
        is_enabled=rule.is_enabled,
        created_at=str(rule.created_at),
        last_triggered=str(rule.last_triggered) if rule.last_triggered else None
    )


@router.delete("/rules/{rule_id}", status_code=204)
async def delete_alert_rule(rule_id: str, db: Session = Depends(get_db)):
    """Delete an alert rule"""
    try:
        rule_uuid = UUID(rule_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid rule ID format")
    
    rule = db.query(AlertRule).filter(AlertRule.id == rule_uuid).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Alert rule not found")
    
    db.delete(rule)
    db.commit()
    
    return None


# Alert Endpoints

@router.get("/", response_model=List[AlertResponse])
async def list_alerts(
    status: Optional[str] = None,
    severity: Optional[str] = None,
    device_id: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    """List alerts with optional filters"""
    query = db.query(Alert).order_by(Alert.triggered_at.desc())
    
    if status:
        query = query.filter(Alert.status == status)
    
    if severity:
        query = query.filter(Alert.severity == severity)
    
    if device_id:
        try:
            device_uuid = UUID(device_id)
            query = query.filter(Alert.device_id == device_uuid)
        except ValueError:
            pass
    
    alerts = query.limit(limit).all()
    
    return [
        AlertResponse(
            id=str(alert.id),
            rule_id=str(alert.rule_id) if alert.rule_id else None,
            title=alert.title,
            message=alert.message,
            severity=alert.severity.value,
            status=alert.status.value,
            device_id=str(alert.device_id) if alert.device_id else None,
            triggered_at=str(alert.triggered_at),
            acknowledged_at=str(alert.acknowledged_at) if alert.acknowledged_at else None,
            resolved_at=str(alert.resolved_at) if alert.resolved_at else None
        )
        for alert in alerts
    ]


@router.post("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    acknowledged_by: str,
    db: Session = Depends(get_db)
):
    """Acknowledge an alert"""
    try:
        alert_uuid = UUID(alert_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid alert ID format")
    
    alert = db.query(Alert).filter(Alert.id == alert_uuid).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert.status = AlertStatus.ACKNOWLEDGED
    alert.acknowledged_at = datetime.utcnow()
    alert.acknowledged_by = acknowledged_by
    
    db.commit()
    
    return {"message": "Alert acknowledged successfully"}


@router.post("/{alert_id}/resolve")
async def resolve_alert(
    alert_id: str,
    resolved_by: str,
    db: Session = Depends(get_db)
):
    """Resolve an alert"""
    try:
        alert_uuid = UUID(alert_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid alert ID format")
    
    alert = db.query(Alert).filter(Alert.id == alert_uuid).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    alert.status = AlertStatus.RESOLVED
    alert.resolved_at = datetime.utcnow()
    alert.resolved_by = resolved_by
    
    db.commit()
    
    return {"message": "Alert resolved successfully"}


@router.get("/statistics")
async def get_alert_statistics(db: Session = Depends(get_db)):
    """Get alert statistics"""
    total = db.query(Alert).count()
    active = db.query(Alert).filter(Alert.status == AlertStatus.ACTIVE).count()
    acknowledged = db.query(Alert).filter(Alert.status == AlertStatus.ACKNOWLEDGED).count()
    resolved = db.query(Alert).filter(Alert.status == AlertStatus.RESOLVED).count()
    
    critical = db.query(Alert).filter(
        Alert.severity == AlertSeverity.CRITICAL,
        Alert.status == AlertStatus.ACTIVE
    ).count()
    
    warning = db.query(Alert).filter(
        Alert.severity == AlertSeverity.WARNING,
        Alert.status == AlertStatus.ACTIVE
    ).count()
    
    return {
        "total": total,
        "active": active,
        "acknowledged": acknowledged,
        "resolved": resolved,
        "active_critical": critical,
        "active_warning": warning
    }
