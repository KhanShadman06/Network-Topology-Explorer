from fastapi import APIRouter
from app.api.v1.endpoints import (
    devices, 
    topology, 
    connections, 
    sites, 
    discovery, 
    credentials, 
    search, 
    users,
    device_connection,
    metrics,
    flows,
    olts,
    auth,
    alerts
)

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(devices.router, prefix="/devices", tags=["devices"])
api_router.include_router(topology.router, prefix="/topology", tags=["topology"])
api_router.include_router(connections.router, prefix="/connections", tags=["connections"])
api_router.include_router(sites.router, prefix="/sites", tags=["sites"])
api_router.include_router(discovery.router, prefix="/discovery", tags=["discovery"])
api_router.include_router(credentials.router, prefix="/credentials", tags=["credentials"])
api_router.include_router(search.router, prefix="/search", tags=["search"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(device_connection.router, prefix="/device-connection", tags=["device-connection"])
api_router.include_router(metrics.router, prefix="/metrics", tags=["metrics"])
api_router.include_router(flows.router, prefix="/flows", tags=["flows"])
api_router.include_router(olts.router, prefix="/olts", tags=["olts"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
