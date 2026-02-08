# Production Setup Summary

## What's Changed

Your backend is now configured for production deployment with **external database support**. The database has been removed from Docker Compose and must be provided as a managed/external service.

## 🎯 Key Changes

### 1. **Database Externalized**
- ❌ Removed PostgreSQL container from docker-compose.yml
- ✅ Application now connects to external/managed PostgreSQL database
- ✅ Supports all major providers (AWS RDS, Google Cloud SQL, DigitalOcean, Supabase, Neon, etc.)

### 2. **Production-Ready Docker Compose**
- Removed debug tools (debugpy, debug ports)
- Removed volume mounts (code is in image)
- Increased workers (4 uvicorn + 4 taskiq workers)
- Added restart policies (`unless-stopped`)
- Added health checks for services
- Optimized resource limits
- Added log rotation

### 3. **New Files Created**

#### [docker-compose.yml](docker-compose.yml)
Production-ready configuration without database container

#### [.env.production.example](.env.production.example)
Template for production environment variables with:
- Examples for major database providers
- Security key placeholders
- Configuration options

#### [DEPLOYMENT.md](DEPLOYMENT.md)
Comprehensive deployment guide covering:
- External database setup instructions
- Step-by-step deployment process
- Security recommendations
- Troubleshooting guide
- Backup/restore procedures

#### [Makefile](Makefile)
Convenient commands for:
- Development and production environments
- Database migrations
- External database backup/restore
- Container management
- Security key generation

## 🚀 Quick Start

### 1. Setup External Database

Choose a database provider:
- **AWS RDS**: Managed PostgreSQL
- **Google Cloud SQL**: PostgreSQL on GCP
- **DigitalOcean**: Managed Databases
- **Supabase**: Free tier available
- **Neon**: Serverless PostgreSQL
- **Self-hosted**: Your own PostgreSQL server

Create a PostgreSQL database (v15+ recommended) and note the connection string.

### 2. Configure Environment

```bash
# Copy the production environment template
cp .env.production.example .env.production

# Edit with your values
nano .env.production
```

**Required changes:**
```env
# Your external database connection string
DATABASE_URL=postgresql+asyncpg://user:password@your-db-host:5432/genline?sslmode=require

# Generate secure keys
SECRET_KEY=<use: make generate-keys>
SECRET_KEY_ENCRYPTION=<use: make generate-keys>
JWT_SECRET_KEY=<use: make generate-keys>

# Your domains
BASE_URL=https://api.yourdomain.com
FRONTEND_BASE_URL=https://yourdomain.com

# Cloudflare R2 credentials
R2_ACCESS_KEY_ID=your_key
R2_SECRET_ACCESS_KEY=your_secret
R2_ACCOUNT_ID=your_account
R2_BUCKET_NAME=your_bucket
```

### 3. Generate Secure Keys

```bash
make generate-keys
```

Copy the output to your `.env.production` file.

### 4. Deploy

```bash
# Build production images
make prod-build

# Start production services
make prod-up

# Run database migrations
make migrate

# Check health
make health
```

## 📊 Architecture

```
Internet
   │
   ▼
[Nginx/Traefik]
   │
   ▼
[Docker Host]
   ├─ Web Service (4 workers)
   ├─ Worker Service (4 workers)
   └─ Valkey (Redis)
         │
         ▼
   [External Database]
   (AWS RDS, etc.)
```

## 🔐 Security Checklist

- [ ] External database created with strong password
- [ ] SSL/TLS enabled for database connections (`?sslmode=require`)
- [ ] Database firewall configured (whitelist application IPs only)
- [ ] Generated unique SECRET_KEY, SECRET_KEY_ENCRYPTION, JWT_SECRET_KEY
- [ ] `.env.production` added to .gitignore (already done)
- [ ] DEVELOPMENT set to `false`
- [ ] Automated database backups enabled via provider
- [ ] Reverse proxy (Nginx/Traefik) configured with SSL
- [ ] CORS origins restricted to your domains
- [ ] Monitoring setup (logs, errors, uptime)

## 📝 Common Commands

### Development
```bash
make dev-build       # Build development images
make dev-up          # Start development
make dev-logs        # View logs
make dev-down        # Stop development
```

### Production
```bash
make prod-build      # Build production images
make prod-up         # Start production
make prod-logs       # View logs
make prod-restart    # Restart services
make prod-down       # Stop production
```

### Database
```bash
# Run migrations
make migrate

# Backup (requires pg_dump installed)
make backup DB_HOST=your-host DB_USER=user DB_NAME=genline DB_PASSWORD=pass

# Restore
make restore FILE=backup.sql DB_HOST=your-host DB_USER=user DB_NAME=genline DB_PASSWORD=pass
```

### Utilities
```bash
make ps              # Show running containers
make shell-web       # Open shell in web container
make shell-worker    # Open shell in worker container
make health          # Check API health
make stats           # View resource usage
make generate-keys   # Generate secure keys
```

## 🔍 Verification

After deployment, verify everything is working:

```bash
# 1. Check all services are running
make ps

# 2. Check logs for errors
make prod-logs

# 3. Test API health endpoint
curl http://localhost:8000/health
# Expected: {"message": "healthy"}

# 4. Check database connectivity
docker compose exec web python -c "from src.models.database import Database; import asyncio; asyncio.run(Database().get_connection())"

# 5. View resource usage
make stats
```

## 🌐 Exposing to Internet

### Option 1: Reverse Proxy (Recommended)

Use Nginx or Traefik with SSL:

```nginx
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

### Option 2: Cloud Load Balancer

- AWS: Application Load Balancer → EC2/ECS
- Google Cloud: Cloud Load Balancing → Compute Engine/GKE
- DigitalOcean: Load Balancer → Droplets

## 📈 Scaling

### Horizontal Scaling
```bash
# Scale worker service
docker compose up -d --scale worker=4
```

### Vertical Scaling
Edit resource limits in [docker-compose.yml](docker-compose.yml):
```yaml
deploy:
  resources:
    limits:
      cpus: "4.0"
      memory: 4G
```

### Database Scaling
- Increase database instance size via provider
- Enable read replicas for read-heavy workloads
- Use connection pooling (PgBouncer)

## 🆘 Troubleshooting

### Database Connection Failed
```bash
# Check connection string
docker compose exec web env | grep DATABASE_URL

# Test connectivity
docker compose exec web nc -zv your-db-host 5432

# Check database provider status
# AWS RDS: Check RDS console
# Google Cloud SQL: Check Cloud Console
```

### Service Won't Start
```bash
# View detailed logs
make prod-logs

# Check configuration
docker compose config

# Restart specific service
docker compose restart web
```

### High Memory Usage
```bash
# Check current usage
make stats

# Adjust limits in docker-compose.yml
# Restart services
make prod-restart
```

## 📚 Additional Resources

- [DEPLOYMENT.md](DEPLOYMENT.md) - Full deployment guide
- [.env.production.example](.env.production.example) - Configuration template
- [Makefile](Makefile) - All available commands

## 🎉 Next Steps

1. ✅ Setup external database
2. ✅ Configure `.env.production`
3. ✅ Generate secure keys
4. ✅ Deploy services
5. ✅ Run migrations
6. ⬜ Setup reverse proxy with SSL
7. ⬜ Configure domain DNS
8. ⬜ Setup monitoring (Sentry, Prometheus, etc.)
9. ⬜ Enable automated backups
10. ⬜ Test in production

---

**Need help?** Check [DEPLOYMENT.md](DEPLOYMENT.md) for detailed instructions.
