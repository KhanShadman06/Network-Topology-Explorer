# Quick Command Reference - Network Topology Explorer

## 🚀 Starting Services

```bash
# Start all services (backend, database, frontend)
cd "/home/jim/Downloads/kendroo/Ongoing Projects/Network Topology Explorer"
docker compose up -d                    # Start backend & database
cd frontend && npm run dev              # Start frontend
```

## 🧪 Adding Test Data

```bash
# Populate database with 16 test devices
./populate_test_data.sh

# Or manually add devices via API:
curl -X POST http://localhost:8000/api/v1/devices/ \
  -H "Content-Type: application/json" \
  -d '{
    "hostname": "my-device",
    "ip_address": "192.168.1.50",
    "device_type": "router",
    "vendor": "Cisco",
    "model": "ISR4451"
  }'
```

## 📊 Checking Status

```bash
# Check if backend is healthy
curl http://localhost:8000/health

# Check database and redis connection
curl http://localhost:8000/health/ready

# List all devices
curl http://localhost:8000/api/v1/devices/ | python3 -m json.tool

# Get topology data
curl http://localhost:8000/api/v1/topology/ | python3 -m json.tool

# Count devices
curl -s http://localhost:8000/api/v1/devices/ | python3 -c "import sys, json; print(f\"Total devices: {json.load(sys.stdin)['total']}\")"
```

## 🔍 Viewing Services

```bash
# Check Docker services status
docker compose ps

# View backend logs
docker compose logs -f backend

# View database logs
docker compose logs -f postgres

# Check if frontend is running
ps aux | grep vite
```

## 🛠️ Troubleshooting

```bash
# Restart all services
docker compose restart

# Restart just backend
docker compose restart backend

# Stop all services
docker compose down

# Start fresh (removes data!)
docker compose down -v
docker compose up -d

# Check ports in use
lsof -i :8000    # Backend
lsof -i :3000    # Frontend
lsof -i :5432    # Database

# Kill stuck frontend process
pkill -f vite
# or
killall node
```

## 🧹 Cleanup

```bash
# Delete all devices via API
curl -X DELETE http://localhost:8000/api/v1/devices/{device-id}

# Reset database (careful!)
docker compose down -v
docker compose up -d
cd backend && docker compose exec backend alembic upgrade head
```

## 📖 Useful URLs

- Frontend: http://localhost:3000
- Backend API Docs: http://localhost:8000/docs
- Backend Health: http://localhost:8000/health
- Alternative API Docs: http://localhost:8000/redoc

## 🎯 Quick Tests

```bash
# Test 1: Check system health
curl http://localhost:8000/health && echo " ✅ Backend OK"

# Test 2: Count devices
curl -s http://localhost:8000/api/v1/devices/ | python3 -c "import sys, json; print(f\"Devices: {json.load(sys.stdin)['total']}\")"

# Test 3: Test adding a device
curl -X POST http://localhost:8000/api/v1/devices/ \
  -H "Content-Type: application/json" \
  -d '{"hostname":"test","ip_address":"1.2.3.4","device_type":"router"}' \
  && echo " ✅ Device created"

# Test 4: Get first 3 devices
curl -s http://localhost:8000/api/v1/devices/ | python3 -c "import sys, json; [print(f\"  • {d['hostname']} - {d['ip_address']}\") for d in json.load(sys.stdin)['devices'][:3]]"
```

## 🎨 Frontend Development

```bash
# Install dependencies
cd frontend && npm install

# Start dev server
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Clear cache and restart
rm -rf node_modules/.vite
npm run dev
```

## 📝 Git Operations

```bash
# Check status
git status

# Add all changes
git add .

# Commit
git commit -m "Add network topology feature"

# Push
git push
```

## 🔐 Database Access

```bash
# Access PostgreSQL directly
docker compose exec postgres psql -U postgres -d network_topology

# Run SQL query
docker compose exec postgres psql -U postgres -d network_topology -c "SELECT COUNT(*) FROM devices;"

# Backup database
docker compose exec postgres pg_dump -U postgres network_topology > backup.sql

# Restore database
cat backup.sql | docker compose exec -T postgres psql -U postgres network_topology
```

## 📦 Docker Commands

```bash
# View running containers
docker compose ps

# View all containers
docker ps -a

# Remove all stopped containers
docker compose down

# Rebuild containers
docker compose build

# View container resource usage
docker stats

# Access backend container shell
docker compose exec backend bash
```

## 🌐 Network Testing

```bash
# Test connectivity from frontend to backend
curl http://localhost:8000/health

# Test from inside backend container
docker compose exec backend curl http://localhost:8000/health

# Check if ports are accessible
nc -zv localhost 8000
nc -zv localhost 3000
nc -zv localhost 5432
```

---

**Pro Tip:** Add these to your `.bashrc` or `.zshrc` for quick access:

```bash
alias nte-start='cd "/home/jim/Downloads/kendroo/Ongoing Projects/Network Topology Explorer" && docker compose up -d'
alias nte-stop='cd "/home/jim/Downloads/kendroo/Ongoing Projects/Network Topology Explorer" && docker compose down'
alias nte-logs='cd "/home/jim/Downloads/kendroo/Ongoing Projects/Network Topology Explorer" && docker compose logs -f backend'
alias nte-test='cd "/home/jim/Downloads/kendroo/Ongoing Projects/Network Topology Explorer" && ./populate_test_data.sh'
```
