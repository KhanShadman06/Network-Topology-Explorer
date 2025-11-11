from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from uuid import UUID

from app.db.session import get_db
from app.db.models.credential import Credential
from app.core.security import encrypt_credential, decrypt_credential

router = APIRouter()


class CredentialCreate(BaseModel):
    name: str
    credential_type: str  # ssh, snmp, api
    username: Optional[str] = None
    password: Optional[str] = None
    snmp_community: Optional[str] = None
    snmp_version: Optional[str] = "2c"
    enable_password: Optional[str] = None
    description: Optional[str] = None


class CredentialUpdate(BaseModel):
    name: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    snmp_community: Optional[str] = None
    snmp_version: Optional[str] = None
    enable_password: Optional[str] = None
    description: Optional[str] = None


class CredentialResponse(BaseModel):
    id: str
    name: str
    credential_type: str
    username: Optional[str]
    snmp_version: Optional[str]
    description: Optional[str]
    created_at: str
    updated_at: Optional[str]
    # Password fields are never returned


@router.get("/", response_model=List[CredentialResponse])
async def list_credentials(db: Session = Depends(get_db)):
    """List all credentials (passwords are never returned)"""
    credentials = db.query(Credential).all()
    return [
        CredentialResponse(
            id=str(cred.id),
            name=cred.name,
            credential_type=cred.credential_type,
            username=cred.username,
            snmp_version=cred.snmp_version,
            description=cred.description,
            created_at=str(cred.created_at),
            updated_at=str(cred.updated_at) if cred.updated_at else None
        )
        for cred in credentials
    ]


@router.post("/", response_model=CredentialResponse, status_code=201)
async def create_credential(credential_data: CredentialCreate, db: Session = Depends(get_db)):
    """Create new credential with encrypted password"""
    # Encrypt sensitive fields
    encrypted_password = None
    encrypted_snmp_community = None
    encrypted_enable_password = None
    
    if credential_data.password:
        encrypted_password = encrypt_credential(credential_data.password)
    
    if credential_data.snmp_community:
        encrypted_snmp_community = encrypt_credential(credential_data.snmp_community)
    
    if credential_data.enable_password:
        encrypted_enable_password = encrypt_credential(credential_data.enable_password)
    
    credential = Credential(
        name=credential_data.name,
        credential_type=credential_data.credential_type,
        username=credential_data.username,
        password=encrypted_password,
        snmp_community=encrypted_snmp_community,
        snmp_version=credential_data.snmp_version,
        enable_password=encrypted_enable_password,
        description=credential_data.description
    )
    
    db.add(credential)
    db.commit()
    db.refresh(credential)
    
    return CredentialResponse(
        id=str(credential.id),
        name=credential.name,
        credential_type=credential.credential_type,
        username=credential.username,
        snmp_version=credential.snmp_version,
        description=credential.description,
        created_at=str(credential.created_at),
        updated_at=str(credential.updated_at) if credential.updated_at else None
    )


@router.get("/{credential_id}", response_model=CredentialResponse)
async def get_credential(credential_id: str, db: Session = Depends(get_db)):
    """Get a specific credential (passwords are never returned)"""
    try:
        cred_uuid = UUID(credential_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid credential ID format")
    
    credential = db.query(Credential).filter(Credential.id == cred_uuid).first()
    if not credential:
        raise HTTPException(status_code=404, detail="Credential not found")
    
    return CredentialResponse(
        id=str(credential.id),
        name=credential.name,
        credential_type=credential.credential_type,
        username=credential.username,
        snmp_version=credential.snmp_version,
        description=credential.description,
        created_at=str(credential.created_at),
        updated_at=str(credential.updated_at) if credential.updated_at else None
    )


@router.put("/{credential_id}", response_model=CredentialResponse)
async def update_credential(
    credential_id: str,
    credential_data: CredentialUpdate,
    db: Session = Depends(get_db)
):
    """Update a credential"""
    try:
        cred_uuid = UUID(credential_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid credential ID format")
    
    credential = db.query(Credential).filter(Credential.id == cred_uuid).first()
    if not credential:
        raise HTTPException(status_code=404, detail="Credential not found")
    
    # Update fields
    if credential_data.name is not None:
        credential.name = credential_data.name
    if credential_data.username is not None:
        credential.username = credential_data.username
    if credential_data.password is not None:
        credential.password = encrypt_credential(credential_data.password)
    if credential_data.snmp_community is not None:
        credential.snmp_community = encrypt_credential(credential_data.snmp_community)
    if credential_data.snmp_version is not None:
        credential.snmp_version = credential_data.snmp_version
    if credential_data.enable_password is not None:
        credential.enable_password = encrypt_credential(credential_data.enable_password)
    if credential_data.description is not None:
        credential.description = credential_data.description
    
    db.commit()
    db.refresh(credential)
    
    return CredentialResponse(
        id=str(credential.id),
        name=credential.name,
        credential_type=credential.credential_type,
        username=credential.username,
        snmp_version=credential.snmp_version,
        description=credential.description,
        created_at=str(credential.created_at),
        updated_at=str(credential.updated_at) if credential.updated_at else None
    )


@router.delete("/{credential_id}", status_code=204)
async def delete_credential(credential_id: str, db: Session = Depends(get_db)):
    """Delete a credential"""
    try:
        cred_uuid = UUID(credential_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid credential ID format")
    
    credential = db.query(Credential).filter(Credential.id == cred_uuid).first()
    if not credential:
        raise HTTPException(status_code=404, detail="Credential not found")
    
    db.delete(credential)
    db.commit()
    
    return None


@router.get("/{credential_id}/decrypt")
async def decrypt_credential_value(
    credential_id: str,
    field: str,  # password, snmp_community, or enable_password
    db: Session = Depends(get_db)
):
    """
    Decrypt a specific credential field (use with caution, for internal use only)
    This endpoint should be restricted in production
    """
    try:
        cred_uuid = UUID(credential_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid credential ID format")
    
    credential = db.query(Credential).filter(Credential.id == cred_uuid).first()
    if not credential:
        raise HTTPException(status_code=404, detail="Credential not found")
    
    if field == "password" and credential.password:
        return {"value": decrypt_credential(credential.password)}
    elif field == "snmp_community" and credential.snmp_community:
        return {"value": decrypt_credential(credential.snmp_community)}
    elif field == "enable_password" and credential.enable_password:
        return {"value": decrypt_credential(credential.enable_password)}
    else:
        raise HTTPException(status_code=400, detail="Invalid field or field is empty")
