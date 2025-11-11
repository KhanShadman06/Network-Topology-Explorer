# Import all models here for Alembic to detect them
from app.db.session import Base
from app.db.models.device import Device
from app.db.models.interface import Interface
from app.db.models.connection import Connection
from app.db.models.site import Site
from app.db.models.credential import Credential
from app.db.models.metric import DeviceMetric
from app.db.models.topology_snapshot import TopologySnapshot
from app.db.models.user import User
from app.db.models.flow_record import FlowRecord, FlowSummary
from app.db.models.olt_onu import OLT, PONInterface, ONU, PONTechnology, ONUState
from app.db.models.alert import AlertRule, Alert, AlertNotification

__all__ = [
    "Base",
    "Device",
    "Interface",
    "Connection",
    "Site",
    "Credential",
    "DeviceMetric",
    "TopologySnapshot",
    "User",
    "FlowRecord",
    "FlowSummary",
    "OLT",
    "PONInterface",
    "ONU",
    "PONTechnology",
    "ONUState",
    "AlertRule",
    "Alert",
    "AlertNotification"
]
