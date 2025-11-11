# Network Topology Explorer - Installation Guide

## Quick Start with Docker (Recommended)

### Prerequisites
- Docker 20.10+
- Docker Compose 2.0+
- 4GB RAM minimum
- 20GB disk space

### Installation Steps

1. **Clone or navigate to the project directory:**
```bash
cd "Network Topology Explorer"
```

2. **Create environment file:**
```bash
cp .env.example .env
```

3. **Generate encryption keys:**
```bash
# Generate SECRET_KEY
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Generate ENCRYPTION_KEY (Fernet key)
python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

4. **Edit .env file and update:**
   - `SECRET_KEY` - Use generated secret key
   - `ENCRYPTION_KEY` - Use generated Fernet key
   - Database passwords (change `changeme` to secure passwords)
   - Redis password if desired

5. **Start all services:**
```bash
docker-compose up -d
```

6. **Wait for services to initialize (about 30 seconds)**

7. **Run database migrations:**
```bash
docker-compose exec backend alembic upgrade head
```

8. **Access the application:**
   - Frontend: http://localhost:3000
   - API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - Celery Flower: http://localhost:5555

### Common Commands

```bash
# View logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f celery_worker

# Restart a service
docker-compose restart backend

# Stop all services
docker-compose down

# Stop and remove volumes (CAUTION: This deletes all data)
docker-compose down -v

# Rebuild after code changes
docker-compose up -d --build
```

---

## Manual Installation (Development)

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 14+
- Redis 7+
- Git

### Backend Setup

1. **Navigate to backend directory:**
```bash
cd backend
```

2. **Create virtual environment:**
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables:**
```bash
cp ../.env.example .env
# Edit .env with your configuration
```

5. **Set up PostgreSQL database:**
```bash
# Create database
createdb network_topology

# Or using psql
psql -U postgres
CREATE DATABASE network_topology;
\q
```

6. **Run migrations:**
```bash
alembic upgrade head
```

7. **Start backend server:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Celery Workers Setup

Open new terminals for each:

**Terminal 1 - Celery Worker:**
```bash
cd backend
source venv/bin/activate
celery -A app.celery.celery_app worker --loglevel=info
```

**Terminal 2 - Celery Beat:**
```bash
cd backend
source venv/bin/activate
celery -A app.celery.celery_app beat --loglevel=info
```

**Terminal 3 - Flower (optional monitoring):**
```bash
cd backend
source venv/bin/activate
celery -A app.celery.celery_app flower
```

### Frontend Setup

1. **Navigate to frontend directory:**
```bash
cd frontend
```

2. **Install dependencies:**
```bash
npm install
```

3. **Create environment file:**
```bash
echo "VITE_API_URL=http://localhost:8000" > .env
echo "VITE_WS_URL=ws://localhost:8000/ws" >> .env
```

4. **Start development server:**
```bash
npm run dev
```

Frontend will be available at: http://localhost:3000

---

## Post-Installation Setup

### 1. Create Admin User

```bash
# Using Docker
docker-compose exec backend python -c "
from app.db.session import SessionLocal
from app.db.models.user import User
from passlib.context import CryptContext

pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')
db = SessionLocal()

admin = User(
    username='admin',
    email='admin@example.com',
    hashed_password=pwd_context.hash('admin123'),
    full_name='Administrator',
    role='admin',
    is_superuser=True
)

db.add(admin)
db.commit()
print('Admin user created: username=admin, password=admin123')
"

# Manual installation
cd backend
python -c "..." # Same script as above
```

### 2. Add Initial Device Credentials

Via API (http://localhost:8000/docs):

```json
POST /api/v1/credentials
{
  "name": "Default SSH Credentials",
  "username": "admin",
  "password": "your-device-password",
  "credential_type": "ssh"
}
```

### 3. Add Seed Devices

```json
POST /api/v1/devices
{
  "hostname": "core-router-1",
  "ip_address": "192.168.1.1",
  "device_type": "router",
  "vendor": "Cisco",
  "credentials_id": "<credential-id-from-step-2>"
}
```

### 4. Start Network Discovery

```json
POST /api/v1/discovery/scan
{
  "seed_ips": ["192.168.1.1"],
  "credentials_id": "<credential-id>"
}
```

---

## Configuration

### Environment Variables

Key environment variables in `.env`:

```bash
# Database
DATABASE_URL=postgresql://admin:password@localhost:5432/network_topology

# Redis
REDIS_URL=redis://localhost:6379/0

# Security
SECRET_KEY=your-secret-key-here
ENCRYPTION_KEY=your-fernet-key-here

# Discovery Settings
SNMP_TIMEOUT=5
SSH_TIMEOUT=30
DISCOVERY_INTERVAL=900  # 15 minutes
POLLING_INTERVAL=300    # 5 minutes
METRICS_INTERVAL=60     # 1 minute

# Concurrency
MAX_CONCURRENT_DEVICES=10
MAX_PARALLEL_SNMP=20
```

### Database Configuration

For production, consider:
- Increasing connection pool size
- Enabling connection pooling (PgBouncer)
- Setting up TimescaleDB for metrics
- Regular backups

### Redis Configuration

For production:
- Enable persistence (RDB + AOF)
- Set maxmemory policy
- Enable authentication
- Consider Redis Cluster for high availability

---

## Verification

### Health Checks

1. **Backend Health:**
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "healthy", "version": "1.0.0"}
```

2. **Readiness Check:**
```bash
curl http://localhost:8000/health/ready
```

Expected response:
```json
{
  "status": "ready",
  "database": "connected",
  "redis": "connected"
}
```

3. **Check Celery Workers:**
```bash
# Using flower
Open http://localhost:5555

# Using Docker
docker-compose logs celery_worker | grep "ready"
```

### Test API

```bash
# Get devices
curl http://localhost:8000/api/v1/devices

# Get topology
curl http://localhost:8000/api/v1/topology
```

---

## Troubleshooting

### Backend won't start

**Issue:** Database connection error
```bash
# Check PostgreSQL is running
docker-compose ps postgres
# Or for manual installation
sudo systemctl status postgresql

# Check database exists
psql -U admin -d network_topology -c "\l"
```

**Issue:** Redis connection error
```bash
# Check Redis is running
docker-compose ps redis
# Or
redis-cli ping

# Should return: PONG
```

### Frontend won't connect to backend

**Check CORS settings in backend:**
```python
# backend/app/core/config.py
CORS_ORIGINS = ["http://localhost:3000"]
```

**Check proxy settings in frontend:**
```typescript
// frontend/vite.config.ts
proxy: {
  '/api': {
    target: 'http://localhost:8000',
    changeOrigin: true,
  },
}
```

### Celery tasks not running

**Check broker connection:**
```bash
docker-compose logs celery_worker | grep "Connected"
```

**Manually test a task:**
```python
from app.celery.tasks import poll_devices
result = poll_devices.delay()
print(result.id)
```

### Database migrations fail

**Reset migrations (CAUTION - Development only):**
```bash
# Drop all tables
docker-compose exec backend python -c "from app.db.base import Base; from app.db.session import engine; Base.metadata.drop_all(bind=engine)"

# Recreate
docker-compose exec backend alembic upgrade head
```

---

## Next Steps

1. ✅ **Add your network devices** via the UI or API
2. ✅ **Configure credentials** for device access
3. ✅ **Start discovery** to map your network
4. ✅ **Explore the topology** in the visualization view
5. ✅ **Set up alerts** for network changes
6. ✅ **Configure backup schedules** for device configurations

---

## Production Deployment

See [DEPLOYMENT.md](./DEPLOYMENT.md) for:
- Kubernetes deployment
- High availability setup
- Security hardening
- Performance tuning
- Monitoring and logging
- Backup strategies

---

## Getting Help

- 📚 Documentation: http://localhost:8000/docs
- 🐛 Report Issues: GitHub Issues
- 💬 Community: Discussions tab
- 📧 Email: support@example.com

---

## Development

### Running Tests

**Backend:**
```bash
cd backend
pytest
pytest --cov=app tests/  # With coverage
```

**Frontend:**
```bash
cd frontend
npm test
npm run test:e2e  # E2E tests
```

### Code Formatting

**Backend:**
```bash
black backend/app
isort backend/app
```

**Frontend:**
```bash
npm run format
npm run lint
```

---

Congratulations! You now have Network Topology Explorer up and running! 🎉
