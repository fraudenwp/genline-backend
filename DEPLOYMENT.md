# Production Deployment Guide

## Overview
This guide explains how to deploy the Genline backend to production using Docker Compose.

## Prerequisites

- Docker Engine 20.10 or higher
- Docker Compose V2
- **External PostgreSQL Database** (AWS RDS, Google Cloud SQL, DigitalOcean, Azure, Supabase, Neon, etc.)
- Domain name configured (optional but recommended)
- SSL/TLS certificates (recommended for HTTPS)

## Quick Start

### 1. Prepare Environment File

```bash
# Copy the production environment template
cp .env.production.example .env.production

# Edit the file with your production values
nano .env.production
```

**IMPORTANT**: Change all security keys and passwords before deploying!

Generate secure keys using:
```bash
# For SECRET_KEY and JWT_SECRET_KEY
openssl rand -hex 32

# For SECRET_KEY_ENCRYPTION (Base64)
openssl rand -base64 32
```

### 2. Update Configuration

Edit `.env.production` and update:
- `BASE_URL`: Your API domain (e.g., https://api.yourdomain.com)
- `FRONTEND_BASE_URL`: Your frontend domain
- `POSTGRES_PASSWORD`: Strong database password
- `SECRET_KEY`: Generated secure key
- `SECRET_KEY_ENCRYPTION`: Generated secure base64 key
- `JWT_SECRET_KEY`: Generated secure JWT key
- R2 credentials for cloud storage

### 3. Build and Start Services

```bash
# Build the images
docker compose build

# Start services in detached mode
docker compose up -d

# Check service status
docker compose ps

# View logs
docker compose logs -f
```

### 4. Run Database Migrations

```bash
# Run migrations
docker compose exec web alembic upgrade head
```

### 5. Verify Deployment

```bash
# Check web service health
curl http://localhost:8000/health

# Check all services are running
docker compose ps

# View logs
docker compose logs web
docker compose logs worker
```

## Production Differences from Development

| Feature | Development | Production |
|---------|------------|------------|
| Debug Tools | ✅ debugpy enabled | ❌ Removed |
| Code Reload | ✅ Auto-reload | ❌ Disabled |
| Volume Mounts | ✅ Source code mounted | ❌ Code in image |
| Workers | 1 uvicorn worker | 4 uvicorn workers |
| Task Workers | 1 taskiq worker | 4 taskiq workers |
| Restart Policy | No | unless-stopped |
| Health Checks | ❌ None | ✅ Configured |
| Resource Limits | Basic | Optimized |
| Logging | Console only | Rotated JSON logs |

## Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │
       ▼
┌─────────────┐     ┌──────────────┐
│  Web (API)  │────▶│   Valkey     │
│  (4 workers)│     │   (Redis)    │
└──────┬──────┘     └──────────────┘
       │                    ▲
       │                    │
       ▼                    │
┌─────────────┐     ┌──────┴───────┐
│  PostgreSQL │     │   Worker     │
│  Database   │────▶│ (4 workers)  │
└─────────────┘     └──────────────┘
```

## Resource Allocation

### Web Service
- **CPU**: 1-2 cores
- **Memory**: 512MB-1GB
- **Workers**: 4 uvicorn workers

### Worker Service
- **CPU**: 1-2 cores
- **Memory**: 1GB-2GB
- **Workers**: 4 taskiq workers

### Database (PostgreSQL)
- **CPU**: 0.5-1 core
- **Memory**: 512MB-1GB
- **Storage**: Persistent volume

### Valkey (Redis)
- **CPU**: 0.25-0.5 core
- **Memory**: 128MB-256MB
- **Policy**: allkeys-lru

## Health Checks

All services include health checks:

- **Web**: HTTP check on `/health` endpoint
- **Database**: PostgreSQL `pg_isready` check
- **Valkey**: Redis `PING` command

## Logging

Logs are configured with rotation:
- **Format**: JSON
- **Max Size**: 10MB per file
- **Max Files**: 3 files kept
- **Location**: Docker logging system

View logs:
```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f web
docker compose logs -f worker

# Last 100 lines
docker compose logs --tail=100 web
```

## Maintenance

### Backup Database

```bash
# Create backup
docker compose exec db pg_dump -U postgres genline > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore backup
docker compose exec -T db psql -U postgres genline < backup_file.sql
```

### Update Application

```bash
# Pull latest code
git pull

# Rebuild images
docker compose build

# Recreate containers
docker compose up -d

# Run migrations if needed
docker compose exec web alembic upgrade head
```

### Scale Services

```bash
# Scale worker service to 2 instances
docker compose up -d --scale worker=2

# Scale back to 1
docker compose up -d --scale worker=1
```

### Monitor Resources

```bash
# Check resource usage
docker stats

# Check specific service
docker compose exec web top
```

## Security Recommendations

### 1. Network Security
- Use reverse proxy (Nginx/Traefik) with SSL/TLS
- Restrict database and Valkey ports (don't expose publicly)
- Use Docker networks for service isolation

### 2. Secrets Management
- Never commit `.env.production` to git
- Use Docker secrets or external secret management
- Rotate keys regularly

### 3. Database Security
- Use strong passwords
- Regular backups
- Enable SSL for database connections
- Restrict database user permissions

### 4. Application Security
- Keep dependencies updated
- Enable CORS properly
- Use rate limiting
- Monitor logs for suspicious activity

## Reverse Proxy Configuration (Nginx Example)

```nginx
server {
    listen 80;
    server_name api.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;

    ssl_certificate /path/to/cert.pem;
    ssl_certificate_key /path/to/key.pem;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## Troubleshooting

### Services Won't Start

```bash
# Check logs
docker compose logs

# Check configuration
docker compose config

# Restart services
docker compose restart
```

### Database Connection Issues

```bash
# Check database is healthy
docker compose exec db pg_isready -U postgres

# Check DATABASE_URL in environment
docker compose exec web env | grep DATABASE_URL

# Check network connectivity
docker compose exec web nc -zv db 5432
```

### High Memory Usage

```bash
# Check current usage
docker stats

# Adjust resource limits in docker-compose.yml
# Restart services
docker compose up -d
```

### Worker Not Processing Tasks

```bash
# Check worker logs
docker compose logs worker

# Check Valkey connection
docker compose exec worker nc -zv valkey-worker 6379

# Restart worker
docker compose restart worker
```

## Monitoring

Consider setting up:
- **Prometheus + Grafana**: Metrics and dashboards
- **Sentry**: Error tracking
- **Uptime monitoring**: Service availability
- **Log aggregation**: ELK stack or similar

## Support

For issues and questions:
- Check logs: `docker compose logs`
- Review documentation
- Check Docker and database status
