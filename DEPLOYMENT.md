# Deployment Guide - AI Learning Notes

This guide covers production deployment of the AI Learning Notes system.

## 🚀 Production Deployment Options

### Option 1: Docker Compose Production (Recommended)

#### 1. Server Setup
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker and Docker Compose
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/download/v2.20.0/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

#### 2. Application Deployment
```bash
# Clone repository
git clone <repository-url>
cd ai-learning-notes
git checkout feature/mvp-implementation

# Copy and configure environment
cp .env.example .env
nano .env  # Configure production values

# Create production environment file
cat << EOF > .env.prod
# OpenAI Configuration
OPENAI_API_KEY=your-production-openai-api-key
OPENAI_MODEL=gpt-4o-mini
OPENAI_MAX_TOKENS=4096
OPENAI_TEMPERATURE=0.7

# Security
JWT_SECRET=your-very-secure-production-jwt-secret-key
JWT_ALGORITHM=HS256
JWT_EXPIRATION=24

# Database
DATABASE_URL=postgresql://postgres:your-secure-db-password@database:5432/ai_learning_notes

# Application
DEBUG=false
LOG_LEVEL=INFO
ENVIRONMENT=production
PORT=8000

# CORS (adjust for your domain)
CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Rate Limiting
RATE_LIMIT_REQUESTS=100
RATE_LIMIT_WINDOW=60

# Content Filtering
ENABLE_PII_FILTERING=true
ENABLE_CONTENT_MODERATION=true
MAX_INPUT_LENGTH=10000
EOF

# Deploy with production configuration
docker-compose --env-file .env.prod up -d

# Run database migrations
docker-compose exec backend alembic upgrade head

# Create initial admin user
docker-compose exec backend python -c "
from app.database import SessionLocal
from app.models.user import User, UserRole, UserStatus
from app.auth.security import hash_password

db = SessionLocal()
admin_user = User(
    email='admin@yourdomain.com',
    username='Administrator',
    first_name='System',
    last_name='Admin',
    hashed_password=hash_password('YourSecureAdminPassword123!'),
    role=UserRole.ADMIN,
    status=UserStatus.ACTIVE
)
db.add(admin_user)
db.commit()
print('Production admin user created')
"
```

#### 3. SSL/HTTPS Setup with Let's Encrypt
```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx -y

# Obtain SSL certificate
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# Test automatic renewal
sudo certbot renew --dry-run

# Update nginx configuration for SSL
sudo nano /etc/nginx/sites-available/ai-learning-notes
```

Example nginx configuration:
```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com www.yourdomain.com;

    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    
    # SSL configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    
    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    
    location / {
        proxy_pass http://localhost:80;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    location /api/ {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Option 2: Cloud Deployment (AWS/GCP/Azure)

#### AWS Deployment with ECS

1. **Create ECR Repositories**
```bash
# Create repositories for images
aws ecr create-repository --repository-name ai-learning-notes/backend
aws ecr create-repository --repository-name ai-learning-notes/frontend

# Build and push images
docker build -t ai-learning-notes-backend ./backend
docker build -t ai-learning-notes-frontend ./frontend

# Tag and push to ECR
docker tag ai-learning-notes-backend:latest 123456789012.dkr.ecr.us-east-1.amazonaws.com/ai-learning-notes/backend:latest
docker push 123456789012.dkr.ecr.us-east-1.amazonaws.com/ai-learning-notes/backend:latest
```

2. **Create RDS Database**
```bash
# Create PostgreSQL RDS instance
aws rds create-db-instance \
    --db-instance-identifier ai-learning-notes-db \
    --db-instance-class db.t3.micro \
    --engine postgres \
    --engine-version 15.3 \
    --master-username postgres \
    --master-user-password YourSecurePassword123 \
    --allocated-storage 20 \
    --vpc-security-group-ids sg-xxxxxxxxx
```

3. **Create ECS Cluster and Services**
```yaml
# ecs-task-definition.json
{
  "family": "ai-learning-notes",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "executionRoleArn": "arn:aws:iam::123456789012:role/ecsTaskExecutionRole",
  "containerDefinitions": [
    {
      "name": "backend",
      "image": "123456789012.dkr.ecr.us-east-1.amazonaws.com/ai-learning-notes/backend:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "DATABASE_URL",
          "value": "postgresql://postgres:password@ai-learning-notes-db.xyz.us-east-1.rds.amazonaws.com:5432/ai_learning_notes"
        },
        {
          "name": "OPENAI_API_KEY",
          "value": "your-openai-api-key"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/ai-learning-notes",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ]
}
```

## 🔐 Security Checklist

### Environment Variables
- [ ] Strong JWT secret (32+ characters, random)
- [ ] Secure database passwords
- [ ] Valid OpenAI API key
- [ ] Proper CORS origins configured
- [ ] Debug mode disabled (`DEBUG=false`)

### Database Security
- [ ] Database user with limited privileges
- [ ] Database firewall rules configured
- [ ] SSL/TLS encryption enabled
- [ ] Regular backup schedule implemented
- [ ] Database access logging enabled

### Application Security
- [ ] HTTPS/SSL certificates configured
- [ ] Security headers implemented
- [ ] Rate limiting configured
- [ ] Input validation enabled
- [ ] Error handling doesn't expose sensitive info

### Infrastructure Security
- [ ] Server firewall configured (only 80, 443, 22)
- [ ] SSH key-based authentication
- [ ] Regular security updates scheduled
- [ ] Log monitoring and alerting setup
- [ ] Backup and disaster recovery plan

## 📊 Monitoring Setup

### Application Monitoring
```bash
# Install monitoring stack
docker-compose -f docker-compose.monitoring.yml up -d
```

Example monitoring configuration:
```yaml
# docker-compose.monitoring.yml
version: '3.8'
services:
  prometheus:
    image: prom/prometheus
    ports:
      - "9090:9090"
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml

  grafana:
    image: grafana/grafana
    ports:
      - "3001:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin123
    volumes:
      - grafana_data:/var/lib/grafana

  node-exporter:
    image: prom/node-exporter
    ports:
      - "9100:9100"

volumes:
  grafana_data:
```

### Log Management
```bash
# Configure log rotation
sudo nano /etc/logrotate.d/docker-containers

# Content:
/var/lib/docker/containers/*/*.log {
    rotate 7
    daily
    compress
    size=1M
    missingok
    delaycompress
    copytruncate
}
```

### Health Checks
Create automated health checking:
```bash
#!/bin/bash
# health-check.sh

# Check application health
BACKEND_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health)
FRONTEND_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost/health)

if [ "$BACKEND_STATUS" -ne 200 ] || [ "$FRONTEND_STATUS" -ne 200 ]; then
    echo "Health check failed - Backend: $BACKEND_STATUS, Frontend: $FRONTEND_STATUS"
    # Send alert (email, Slack, etc.)
    exit 1
fi

echo "Health check passed"
```

## 🔄 Backup and Recovery

### Database Backup
```bash
#!/bin/bash
# backup.sh

DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backups"

# Create backup
docker-compose exec -T database pg_dump -U postgres ai_learning_notes > "$BACKUP_DIR/backup_$DATE.sql"

# Compress backup
gzip "$BACKUP_DIR/backup_$DATE.sql"

# Remove backups older than 30 days
find "$BACKUP_DIR" -name "backup_*.sql.gz" -mtime +30 -delete

echo "Backup completed: backup_$DATE.sql.gz"
```

### Automated Backup with Cron
```bash
# Add to crontab
0 2 * * * /path/to/backup.sh >> /var/log/backup.log 2>&1
```

### Recovery Procedure
```bash
# Stop application
docker-compose down

# Restore database
gunzip -c backup_20231207_020000.sql.gz | docker-compose exec -T database psql -U postgres -d ai_learning_notes

# Start application
docker-compose up -d

# Verify restoration
docker-compose logs -f backend
```

## 📈 Performance Optimization

### Database Optimization
```sql
-- Optimize database performance
ANALYZE;
REINDEX DATABASE ai_learning_notes;

-- Update statistics
UPDATE pg_stat_user_tables SET n_tup_ins=0, n_tup_upd=0, n_tup_del=0;
```

### Application Optimization
- Enable Redis caching for session storage
- Configure CDN for static assets
- Implement database connection pooling
- Enable gzip compression for API responses

### Resource Monitoring
```bash
# Monitor resource usage
docker stats

# Check disk usage
df -h

# Monitor database performance
docker-compose exec database psql -U postgres -c "SELECT * FROM pg_stat_activity;"
```

## 🚨 Troubleshooting

### Common Production Issues

#### High Memory Usage
```bash
# Check memory usage
free -h
docker stats

# Restart services if needed
docker-compose restart backend
```

#### Database Connection Issues
```bash
# Check database logs
docker-compose logs database

# Test database connection
docker-compose exec backend python -c "
from app.database import check_database_connection
print('Database OK' if check_database_connection() else 'Database Error')
"
```

#### SSL Certificate Issues
```bash
# Check certificate expiration
sudo certbot certificates

# Renew certificates
sudo certbot renew

# Reload nginx
sudo systemctl reload nginx
```

### Performance Issues
```bash
# Check API response times
curl -w "@curl-format.txt" -o /dev/null -s http://yourdomain.com/api/v1/health

# Monitor database queries
docker-compose exec database psql -U postgres -c "
SELECT query, calls, total_time, mean_time 
FROM pg_stat_statements 
ORDER BY total_time DESC LIMIT 10;
"
```

## 📞 Support and Maintenance

### Regular Maintenance Tasks
- [ ] Weekly security updates
- [ ] Monthly backup verification
- [ ] Quarterly dependency updates
- [ ] SSL certificate renewal (automated)
- [ ] Database maintenance and optimization

### Emergency Procedures
1. **Application Down**: Check logs, restart services
2. **Database Issues**: Check connections, disk space
3. **High Load**: Scale services, check for attacks
4. **Security Breach**: Isolate system, change credentials

### Contact Information
- **System Administrator**: [admin-email]
- **Emergency Contact**: [emergency-contact]
- **Monitoring Dashboard**: https://yourdomain.com:3001

---

This deployment guide ensures a secure, scalable, and maintainable production environment for the AI Learning Notes system.