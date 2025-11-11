from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from uuid import UUID
from pydantic import BaseModel
from typing import Optional
from app.db.session import get_db
from app.db.models.connection import Connection
from app.db.models.interface import Interface
import uuid as uuid_lib

router = APIRouter()


class ConnectionCreate(BaseModel):
    source_device_id: str
    target_device_id: str
    source_interface: Optional[str] = None
    target_interface: Optional[str] = None
    link_type: Optional[str] = "ethernet"
    status: Optional[str] = "active"
    bandwidth: Optional[int] = None


@router.get("/")
async def list_connections(db: Session = Depends(get_db)):
    """List all connections"""
    connections = db.query(Connection).options(
        joinedload(Connection.source_device),
        joinedload(Connection.target_device)
    ).all()
    return {
        "connections": [
            {
                "id": str(conn.id),
                "source_device_id": str(conn.source_device_id),
                "target_device_id": str(conn.target_device_id),
                "source_interface_id": str(conn.source_interface_id) if conn.source_interface_id else None,
                "target_interface_id": str(conn.target_interface_id) if conn.target_interface_id else None,
                "source_device": {
                    "hostname": conn.source_device.hostname,
                    "ip_address": conn.source_device.ip_address
                } if conn.source_device else None,
                "target_device": {
                    "hostname": conn.target_device.hostname,
                    "ip_address": conn.target_device.ip_address
                } if conn.target_device else None,
                "link_type": conn.link_type,
                "bandwidth": conn.bandwidth,
                "status": conn.status,
                "latency": conn.latency,
                "created_at": str(conn.created_at)
            }
            for conn in connections
        ]
    }


@router.post("/")
async def create_connection(connection_data: ConnectionCreate, db: Session = Depends(get_db)):
    """Create a new connection between devices"""
    try:
        source_device_uuid = UUID(connection_data.source_device_id)
        target_device_uuid = UUID(connection_data.target_device_id)
        
        # Create or find interfaces for the connection
        # For simplicity, create generic interfaces if not specified
        source_interface = Interface(
            id=uuid_lib.uuid4(),
            device_id=source_device_uuid,
            name=connection_data.source_interface or f"eth-to-{connection_data.target_device_id[:8]}",
            interface_type="ethernet",
            status="up"
        )
        target_interface = Interface(
            id=uuid_lib.uuid4(),
            device_id=target_device_uuid,
            name=connection_data.target_interface or f"eth-to-{connection_data.source_device_id[:8]}",
            interface_type="ethernet",
            status="up"
        )
        
        db.add(source_interface)
        db.add(target_interface)
        db.flush()
        
        # Create the connection
        connection = Connection(
            source_device_id=source_device_uuid,
            target_device_id=target_device_uuid,
            source_interface_id=source_interface.id,
            target_interface_id=target_interface.id,
            link_type=connection_data.link_type,
            status=connection_data.status,
            bandwidth=connection_data.bandwidth
        )
        
        db.add(connection)
        db.commit()
        db.refresh(connection)
        
        return {
            "connection": {
                "id": str(connection.id),
                "source_device_id": str(connection.source_device_id),
                "target_device_id": str(connection.target_device_id),
                "link_type": connection.link_type,
                "status": connection.status,
                "bandwidth": connection.bandwidth
            }
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{connection_id}")
async def get_connection(connection_id: str, db: Session = Depends(get_db)):
    """Get connection by ID"""
    try:
        conn_uuid = UUID(connection_id)
        connection = db.query(Connection).filter(Connection.id == conn_uuid).first()
        if not connection:
            raise HTTPException(status_code=404, detail="Connection not found")
        
        return {
            "connection": {
                "id": str(connection.id),
                "source_device_id": str(connection.source_device_id),
                "target_device_id": str(connection.target_device_id),
                "source_interface_id": str(connection.source_interface_id),
                "target_interface_id": str(connection.target_interface_id),
                "link_type": connection.link_type,
                "bandwidth": connection.bandwidth,
                "status": connection.status,
                "created_at": str(connection.created_at)
            }
        }
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid UUID format")
