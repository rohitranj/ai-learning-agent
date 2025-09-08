# AI Learning Notes - Intelligent Learning Management System

> **🚀 Complete MVP Implementation - Ready for Testing**

An AI-powered learning and notes management system with comprehensive features including admin-controlled access, AI-powered learning assistance using OpenAI GPT-4o-mini, rich note management, and intelligent search capabilities.

## 🌟 Features

### 🔐 **Authentication & Access Control**
- **Admin-controlled user creation** - No self-registration, administrators create all user accounts
- **JWT-based authentication** - Secure token-based authentication with refresh token support
- **Role-based access control** - Admin and user roles with appropriate permissions
- **Comprehensive password security** - Strong password requirements and validation

### 🤖 **AI-Powered Learning Assistant**
- **OpenAI GPT-4o-mini integration** - Context-aware AI responses for learning assistance
- **Chat interface** - Dedicated AI chat with conversation history and context preservation
- **Note-specific assistance** - AI can analyze and help with specific notes and content
- **Content enhancement** - AI-powered note summarization, tag suggestions, and content improvement

### 📝 **Advanced Notes Management**
- **Rich text editing** - Full-featured note editor with formatting support
- **Smart organization** - Categories, tags, and AI-suggested organization
- **Search & discovery** - Basic text search with filtering and result highlighting
- **Note analytics** - Word count, reading time, and content analysis

### 💻 **Modern Frontend**
- **React 18 with TypeScript** - Type-safe, modern React development
- **Tailwind CSS** - Utility-first CSS framework for rapid UI development
- **Responsive design** - Mobile-first design that works on all devices
- **Real-time validation** - Comprehensive form validation with immediate feedback

### 🛡️ **Security & Reliability**
- **Input sanitization** - Protection against XSS and injection attacks
- **Rate limiting** - API protection against abuse
- **Error handling** - Comprehensive error handling with user-friendly messages
- **Health monitoring** - Application health checks and monitoring endpoints

## 🏗️ Architecture

### **Backend Stack**
- **FastAPI** - Modern, fast Python web framework
- **PostgreSQL** - Robust relational database
- **SQLAlchemy** - Python SQL toolkit and ORM
- **JWT Authentication** - Secure token-based authentication
- **OpenAI API** - GPT-4o-mini integration for AI features

### **Frontend Stack**
- **React 18** - Modern React with hooks and concurrent features
- **TypeScript** - Type safety and enhanced developer experience
- **Tailwind CSS** - Utility-first CSS framework
- **React Query** - Data fetching and state management
- **React Router** - Client-side routing

### **Infrastructure**
- **Docker & Docker Compose** - Containerized development and deployment
- **PostgreSQL Database** - Persistent data storage
- **Nginx** - Production web server and reverse proxy
- **Redis** - Caching and session storage (optional)

## 🚀 Quick Start

### Prerequisites
- Docker and Docker Compose
- OpenAI API Key (for AI features)
- Git
- AWS CLI (for staging/production deployments)

### 🏠 Local Development
```bash
# Clone and setup
git clone git@github.com:rohitranj/ai-learning-agent.git
cd ai-learning-notes
cp .env.local .env

# Deploy locally (uses .env file)
./deploy-local.sh
```

### 🔧 Staging/Development Environment
```bash
# Configure AWS credentials
aws configure

# Deploy to staging (uses AWS Secrets Manager)
./deploy-staging.sh
```

### 🚀 Production Environment
```bash
# Deploy to production (uses AWS Secrets Manager)
./deploy-production.sh
```

## 🔐 Configuration Management

The application supports three configuration methods:

- **Local Development**: Uses `.env` file for easy development
- **Staging**: Uses AWS Secrets Manager (`ai-learning-agent/dev/config`)
- **Production**: Uses AWS Secrets Manager (`ai-learning-agent/prod/config`)

See [AWS_SECRETS_MANAGER_SETUP.md](AWS_SECRETS_MANAGER_SETUP.md) for detailed configuration management.

### 3. Configure Environment Variables
Update your `.env` file with the following required variables:

```env
# OpenAI Configuration
OPENAI_API_KEY=your-openai-api-key-here
OPENAI_MODEL=gpt-4o-mini
OPENAI_MAX_TOKENS=4096
OPENAI_TEMPERATURE=0.7

# JWT Configuration
JWT_SECRET=your-secure-jwt-secret-key-here

# Database Configuration (Docker handles this automatically)
DATABASE_URL=postgresql://postgres:postgres@database:5432/ai_learning_notes

# Application Configuration
DEBUG=false
LOG_LEVEL=INFO
ENVIRONMENT=production
CORS_ORIGINS=http://localhost:3000,http://localhost:80
```

### 4. Start the Application
```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### 5. Initialize the Database
```bash
# Run database migrations
docker-compose exec backend alembic upgrade head
```

### 6. Create Admin User
```bash
# Access the backend container
docker-compose exec backend python -c "
from app.database import SessionLocal
from app.models.user import User, UserRole, UserStatus
from app.auth.security import hash_password
import uuid

db = SessionLocal()
admin_user = User(
    email='admin@ailearning.dev',
    username='Admin',
    first_name='System',
    last_name='Administrator',
    hashed_password=hash_password('Admin123!@#'),
    role=UserRole.ADMIN,
    status=UserStatus.ACTIVE
)
db.add(admin_user)
db.commit()
print(f'Admin user created: admin@ailearning.dev / Admin123!@#')
"
```

### 7. Access the Application
- **Frontend**: http://localhost (or http://localhost:80)
- **API Documentation**: http://localhost:8000/docs
- **API Health Check**: http://localhost:8000/health

## 🔧 Development Setup

### Development Environment
```bash
# Use development Docker Compose configuration
docker-compose -f docker-compose.dev.yml up -d

# Access development services
# Frontend: http://localhost:3000
# Backend: http://localhost:8000
# pgAdmin: http://localhost:5050 (admin@ailearning.dev / admin)
```

### Local Development (No Docker)

#### Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/ai_learning_notes"
export OPENAI_API_KEY="your-openai-api-key-here"
export JWT_SECRET="your-jwt-secret-key-here"

# Run database migrations
alembic upgrade head

# Start development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Set environment variables
echo "VITE_API_BASE_URL=http://localhost:8000/api/v1" > .env

# Start development server
npm run dev
```

## 📖 User Guide

### First Login
1. Navigate to http://localhost
2. Use the admin credentials created during setup
3. Login as admin to access the admin portal

### Creating Users (Admin Only)
1. Navigate to Admin > User Management
2. Click "Create User"
3. Fill in user details (email, name, role)
4. System generates a temporary password
5. Share credentials with the new user

### Using the AI Assistant
1. Click "AI Chat" in the navigation
2. Type questions or requests for learning assistance
3. AI can help explain concepts, summarize content, and provide study guidance
4. Use "📎" button to attach specific notes for context

### Managing Notes
1. Navigate to "Notes" section
2. Click "Create Note" to add new content
3. Use categories and tags for organization
4. AI can suggest tags and provide content improvements

### AI-Enhanced Features
- **Ask AI about notes**: Select text and get explanations
- **Auto-summarization**: Generate summaries of long notes
- **Smart tagging**: AI suggests relevant tags
- **Content improvement**: Get suggestions for better clarity

## 🧪 Testing

### Run Backend Tests
```bash
cd backend
python -m pytest tests/ -v --cov=app
```

### Run Frontend Tests
```bash
cd frontend
npm test
```

### API Testing
Access the interactive API documentation at http://localhost:8000/docs to test endpoints.

## 🔐 Security Considerations

### Authentication Security
- JWT tokens with short expiration (24 hours)
- Refresh token rotation for enhanced security
- Strong password requirements enforced
- Rate limiting to prevent brute force attacks

### Data Protection
- Input sanitization and validation on all endpoints
- SQL injection prevention through parameterized queries
- XSS protection with proper content encoding
- CORS configured for allowed origins only

### API Security
- All sensitive endpoints require authentication
- Admin endpoints restricted to admin role
- Request size limits to prevent DoS attacks
- Comprehensive error handling without information disclosure

## 🚨 Production Deployment

### Environment Variables
Ensure all production environment variables are properly configured:

```env
# Use strong, unique secrets
JWT_SECRET=your-very-secure-production-jwt-secret

# Production database URL
DATABASE_URL=postgresql://user:password@host:port/database

# Production CORS origins
CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# Production settings
DEBUG=false
ENVIRONMENT=production
LOG_LEVEL=INFO
```

### SSL/HTTPS Setup
Configure SSL certificates and HTTPS redirect in your reverse proxy (nginx/Apache).

### Database Backup
Implement regular PostgreSQL backups:
```bash
# Example backup script
docker-compose exec database pg_dump -U postgres ai_learning_notes > backup.sql
```

### Monitoring
- Set up health check monitoring for all services
- Configure log aggregation and monitoring
- Monitor OpenAI API usage and costs

## 🔍 API Documentation

### Authentication Endpoints
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/logout` - User logout  
- `POST /api/v1/auth/refresh` - Refresh access token
- `GET /api/v1/auth/me` - Get current user info

### User Management (Admin)
- `POST /api/v1/users` - Create new user (admin only)
- `GET /api/v1/users` - List all users (admin only)
- `GET /api/v1/users/{id}` - Get user details
- `PUT /api/v1/users/{id}` - Update user profile

### Notes Management
- `POST /api/v1/notes` - Create new note
- `GET /api/v1/notes` - List user notes
- `GET /api/v1/notes/{id}` - Get specific note
- `PUT /api/v1/notes/{id}` - Update note
- `DELETE /api/v1/notes/{id}` - Archive/delete note

### AI Features
- `POST /api/v1/ai/chat` - Chat with AI assistant
- `POST /api/v1/ai/summarize` - Generate note summary
- `POST /api/v1/ai/suggest-tags` - Get tag suggestions
- `POST /api/v1/ai/explain` - Explain selected text

### Search
- `GET /api/v1/search` - Search notes
- `GET /api/v1/search/suggestions` - Get search suggestions

Complete API documentation available at: http://localhost:8000/docs

## 🐛 Troubleshooting

### Common Issues

#### Database Connection Issues
```bash
# Check database status
docker-compose ps database

# View database logs
docker-compose logs database

# Reset database
docker-compose down
docker volume rm ai-learning-notes_postgres_data
docker-compose up -d
```

#### OpenAI API Issues
- Verify API key is correct and has sufficient credits
- Check OpenAI API status at https://status.openai.com/
- Review API usage in OpenAI dashboard

#### Frontend Build Issues
```bash
# Clear node modules and reinstall
cd frontend
rm -rf node_modules package-lock.json
npm install
```

#### Backend Import Issues
```bash
# Check Python path and dependencies
cd backend
pip install -r requirements.txt
python -c "import app; print('OK')"
```

### Logs and Debugging
```bash
# View all service logs
docker-compose logs -f

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f database
```

## 🤝 Contributing

This is a complete MVP implementation ready for review and testing. For modifications:

1. Create feature branches from `feature/mvp-implementation`
2. Follow the established code structure and patterns
3. Add tests for new features
4. Update documentation as needed
5. Ensure Docker builds pass

## 📄 License

MIT License - See LICENSE file for details.

## 🆘 Support

For technical support or questions about the implementation:
- Review the troubleshooting section
- Check API documentation at `/docs`
- Review application logs for error details
- Ensure all environment variables are properly configured

---

**🎉 The complete MVP implementation is now ready for testing and review!**

This system provides a solid foundation for an AI-powered learning management platform with room for future enhancements and scalability.