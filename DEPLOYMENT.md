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

### 2. Setup External Database

This application requires an external PostgreSQL database. You can use:
- **AWS RDS**: Managed PostgreSQL service
- **Google Cloud SQL**: Managed PostgreSQL on GCP
- **DigitalOcean Managed Databases**: Simple managed PostgreSQL
- **Azure Database for PostgreSQL**: Microsoft's managed service
- **Supabase**: Open-source Firebase alternative with PostgreSQL
- **Neon**: Serverless PostgreSQL
- **Your own PostgreSQL server**: Self-hosted on separate infrastructure

Create a PostgreSQL database (version 15 or higher recommended) and note the connection details.

### 3. Update Configuration

Edit `.env.production` and update:
- `DATABASE_URL`: Your external PostgreSQL connection string
  - Example: `postgresql+asyncpg://user:password@host:5432/dbname`
  - Add `?sslmode=require` for SSL connections (recommended)
- `BASE_URL`: Your API domain (e.g., https://api.yourdomain.com)
- `FRONTEND_BASE_URL`: Your frontend domain
- `SECRET_KEY`: Generated secure key
- `SECRET_KEY_ENCRYPTION`: Generated secure base64 key
- `JWT_SECRET_KEY`: Generated secure JWT key
- R2 credentials for cloud storage

### 4. Build and Start Services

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

### 5. Run Database Migrations

```bash
# Run migrations
docker compose exec web alembic upgrade head
```

### 6. Verify Deployment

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
| Database | 🐳 Docker container | ☁️ External/Managed |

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
│  External   │     │   Worker     │
│  PostgreSQL │────▶│ (4 workers)  │
│  (Managed)  │     └──────────────┘
└─────────────┘
```

**Note**: Database is external/managed (AWS RDS, Google Cloud SQL, etc.), not running in Docker.

## Resource Allocation

### Web Service
- **CPU**: 1-2 cores
- **Memory**: 512MB-1GB
- **Workers**: 4 uvicorn workers

### Worker Service
- **CPU**: 1-2 cores
- **Memory**: 1GB-2GB
- **Workers**: 4 taskiq workers

### Database (External PostgreSQL)
- **Provider**: AWS RDS, Google Cloud SQL, DigitalOcean, etc.
- **Instance**: Choose based on your provider
  - AWS RDS: db.t3.micro or db.t3.small for small workloads
  - Google Cloud SQL: db-f1-micro or db-g1-small
  - DigitalOcean: Basic plan (1GB RAM minimum)
- **Storage**: Managed by provider
- **Backups**: Configured through provider (automated backups recommended)
- **SSL**: Enable SSL/TLS connections (recommended)

### Valkey (Redis)
- **CPU**: 0.25-0.5 core
- **Memory**: 128MB-256MB
- **Policy**: allkeys-lru

## Health Checks

Services include health checks:

- **Web**: HTTP check on `/health` endpoint
- **Valkey**: Redis `PING` command
- **Database**: Monitored by your database provider (AWS CloudWatch, Google Cloud Monitoring, etc.)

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

**For Managed Databases:**
- Enable automated backups through your provider's dashboard/console
- AWS RDS: Configure automated backups with retention period
- Google Cloud SQL: Enable automated backups in settings
- DigitalOcean: Enable daily backups

**Manual Backup:**
```bash
# Create backup using pg_dump (requires PostgreSQL client installed)
PGPASSWORD=your_password pg_dump -h your-db-host -U your-user -d genline > backup_$(date +%Y%m%d_%H%M%S).sql

# Or use your provider's backup tools:
# AWS RDS: Create snapshot via AWS Console or CLI
# Google Cloud SQL: Create backup via gcloud or Console
# DigitalOcean: Create backup via Control Panel or API
```

**Restore Backup:**
```bash
# Restore using psql (requires PostgreSQL client installed)
PGPASSWORD=your_password psql -h your-db-host -U your-user -d genline < backup_file.sql

# Or use your provider's restore functionality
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
- Enable automated backups through your provider
- **Always enable SSL/TLS** for database connections (add `?sslmode=require` to DATABASE_URL)
- Use IAM authentication if supported by your provider (AWS RDS, Google Cloud SQL)
- Restrict database access by IP whitelist (allow only your application server IPs)
- Use database firewall rules
- Regular security updates (automatic with managed databases)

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
# Check DATABASE_URL in environment
docker compose exec web env | grep DATABASE_URL

# Check network connectivity to external database
docker compose exec web nc -zv your-db-host 5432

# Test connection with psql (if available in container)
docker compose exec web python -c "from src.models.database import Database; import asyncio; asyncio.run(Database().get_connection())"

# Check provider's database status
# AWS RDS: Check RDS console or CloudWatch
# Google Cloud SQL: Check Cloud Console or logs
# DigitalOcean: Check Control Panel database status
```

**Common Issues:**
- **Connection timeout**: Check firewall rules and IP whitelist
- **SSL error**: Ensure `?sslmode=require` is in DATABASE_URL if SSL is enforced
- **Authentication failed**: Verify username/password in DATABASE_URL
- **Host not found**: Check DATABASE_URL hostname is correct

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
