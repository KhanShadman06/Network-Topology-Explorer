# Network Topology Visualization & Management System

A comprehensive, production-ready network topology visualization and management system for ISP companies. This system enables network administrators to interactively explore their entire network infrastructure, drilling down through routers, switches, and connected devices in real-time.

## Features

- 🔍 **Multi-Protocol Discovery**: SNMP, SSH (netmiko/napalm), LLDP/CDP support
- 🗺️ **Interactive Visualization**: React Flow-based topology canvas with drill-down capabilities
- ⚡ **Real-time Updates**: WebSocket-based live topology and device status updates
- 📊 **Metrics Collection**: Time-series data for bandwidth, CPU, memory, and custom metrics
- 🔔 **Alerting System**: Automated notifications for topology changes and device issues
- 🔐 **Security**: JWT authentication, RBAC, encrypted credential storage
- 📝 **Configuration Management**: Automated backup, versioning, and diff capabilities
- 🔍 **Path Analysis**: Trace routes, redundancy analysis, and impact simulation
- 🌐 **Multi-Vendor Support**: Cisco, Juniper, Arista, MikroTik, Huawei, and more

## Technology Stack

### Backend
- **FastAPI** - High-performance async API framework
- **PostgreSQL** - Primary data store with TimescaleDB for metrics
- **Redis** - Caching and real-time updates
- **Celery** - Background task processing
- **SQLAlchemy** - ORM and database management
- **netmiko/napalm** - Network device automation
- **pysnmp** - SNMP v2c/v3 support

### Frontend
- **React 18+** with TypeScript
- **React Flow** - Network visualization
- **TailwindCSS** - Styling
- **Zustand** - State management
- **React Query** - Data fetching
- **WebSocket** - Real-time communication

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- Redis 7+

### Development Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd "Network Topology Explorer"
```

2. Copy environment file:
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. Start all services with Docker Compose:
```bash
docker-compose up -d
```

4. Run database migrations:
```bash
docker-compose exec backend alembic upgrade head
```

5. Access the application:
- Frontend: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Manual Development Setup

#### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

#### Start Celery Workers
```bash
cd backend
celery -A app.celery.celery_app worker --loglevel=info
celery -A app.celery.celery_app beat --loglevel=info
```

## Project Structure

```
Network Topology Explorer/
├── backend/
│   ├── app/
│   │   ├── api/           # API routes and endpoints
│   │   ├── core/          # Core configurations
│   │   ├── db/            # Database models and sessions
│   │   ├── discovery/     # Network discovery engines
│   │   ├── services/      # Business logic services
│   │   ├── celery/        # Background tasks
│   │   ├── schemas/       # Pydantic schemas
│   │   └── utils/         # Utility functions
│   ├── alembic/           # Database migrations
│   ├── tests/             # Backend tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/    # React components
│   │   ├── pages/         # Page components
│   │   ├── hooks/         # Custom React hooks
│   │   ├── store/         # State management
│   │   ├── services/      # API services
│   │   ├── types/         # TypeScript types
│   │   └── utils/         # Utility functions
│   ├── public/
│   └── package.json
├── docker-compose.yml
├── .env.example
└── README.md
```

## API Documentation

API documentation is automatically generated and available at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Configuration

Key environment variables:

```bash
# Database
DATABASE_URL=postgresql://admin:password@postgres:5432/network_topology

# Redis
REDIS_URL=redis://redis:6379/0

# Security
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Discovery Settings
SNMP_TIMEOUT=5
SSH_TIMEOUT=30
DISCOVERY_INTERVAL=900  # 15 minutes
POLLING_INTERVAL=300    # 5 minutes

# Credentials Encryption
ENCRYPTION_KEY=your-fernet-key-here
```

## Testing

### Backend Tests
```bash
cd backend
pytest
pytest --cov=app tests/  # With coverage
```

### Frontend Tests
```bash
cd frontend
npm test
npm run test:e2e  # E2E tests with Playwright
```

## Deployment

### Docker Production Build
```bash
docker-compose -f docker-compose.prod.yml up -d
```

### Kubernetes
See `k8s/` directory for Kubernetes manifests.

## Monitoring

- Prometheus metrics: http://localhost:8000/metrics
- Health check: http://localhost:8000/health
- Celery monitoring (Flower): http://localhost:5555

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For issues and questions, please open an issue on GitHub.

## Roadmap

- [x] Core discovery engine (SNMP + SSH)
- [x] Interactive topology visualization
- [x] Real-time updates via WebSocket
- [ ] Advanced path analysis
- [ ] AI-powered anomaly detection
- [ ] Mobile app
- [ ] Multi-tenancy support
- [ ] Compliance reporting
- [ ] Network simulation
