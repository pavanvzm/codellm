# Hermes-Mimo Integration Agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](https://www.docker.com/)

A robust integration agent that seamlessly connects the **Hermes** messaging/communication system with the **Mimo** code management platform, enabling bidirectional data flow, real-time synchronization, and automated workflows between both systems.

## 📋 Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Deployment](#deployment)
- [Monitoring](#monitoring)
- [Security](#security)
- [Testing](#testing)
- [Contributing](#contributing)
- [License](#license)

## ✨ Features

### Core Capabilities
- **Bidirectional Sync**: Real-time data flow between Hermes and Mimo
- **Event-Driven Architecture**: Webhook-based real-time updates
- **Natural Language Commands**: Convert Hermes messages to Mimo actions
- **Fault Tolerance**: Retry mechanisms with exponential backoff
- **Horizontal Scaling**: Containerized deployment with Kubernetes support

### Integration Features
- **Hermes → Mimo**: 
  - Convert messages to code tasks, PRs, or commits
  - Natural language command parsing ("deploy branch X", "create PR from feature-Y")
  - Configurable routing rules
  
- **Mimo → Hermes**:
  - Code status updates and deployment notifications
  - Merge confirmations and alerts
  - Real-time webhook listeners

### Security & Performance
- OAuth 2.0 / Token-based authentication
- TLS 1.3 encryption for data in transit
- Role-based access control (RBAC)
- Rate limiting and throttling
- Sub-second response time
- 99.9% uptime SLA support

## 🏗️ Architecture

```
┌─────────────────┐     ┌──────────────────────┐     ┌─────────────────┐
│                 │     │                      │     │                 │
│    Hermes       │◄───►│  Integration Agent   │◄───►│      Mimo       │
│  Messaging      │     │   (Middleware)       │     │  Code Platform  │
│    System       │     │                      │     │                 │
└─────────────────┘     └──────────────────────┘     └─────────────────┘
        │                        │                          │
        │                        ▼                          │
        │              ┌──────────────────┐                 │
        │              │  Event Queue     │                 │
        │              │  (Redis/RabbitMQ)│                 │
        │              └──────────────────┘                 │
        │                        │                          │
        ▼                        ▼                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                         Monitoring & Logging                     │
│                    (Prometheus + Grafana + ELK)                  │
└─────────────────────────────────────────────────────────────────┘
```

## 📦 Prerequisites

- Python 3.9+
- Docker 20.10+
- Docker Compose 2.0+
- Redis (for event queue)
- Hermes API credentials
- Mimo API credentials

## 🚀 Installation

### Quick Start with Docker

```bash
# Clone the repository
git clone <repository-url>
cd hermes-mimo-integration

# Copy environment template
cp .env.example .env

# Configure your credentials in .env

# Start all services
docker-compose up -d
```

### Manual Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python src/main.py migrate

# Start the service
python src/main.py start
```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file based on `.env.example`:

```bash
# Application
APP_NAME=hermes-mimo-integration
APP_ENV=production
LOG_LEVEL=INFO

# Server
HOST=0.0.0.0
PORT=8000
WORKERS=4

# Hermes Configuration
HERMES_API_URL=https://api.hermes.example.com
HERMES_API_KEY=your_hermes_api_key
HERMES_WEBHOOK_SECRET=your_hermes_webhook_secret

# Mimo Configuration
MIMO_API_URL=https://api.mimo.example.com
MIMO_API_KEY=your_mimo_api_key
MIMO_WEBHOOK_SECRET=your_mimo_webhook_secret

# Authentication
OAUTH_CLIENT_ID=your_oauth_client_id
OAUTH_CLIENT_SECRET=your_oauth_client_secret
JWT_SECRET_KEY=your_jwt_secret_key

# Redis (Event Queue)
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_PASSWORD=your_redis_password

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/integration_db

# Security
ENCRYPTION_KEY=your_encryption_key
TLS_CERT_PATH=/path/to/cert.pem
TLS_KEY_PATH=/path/to/key.pem

# Rate Limiting
RATE_LIMIT_REQUESTS=1000
RATE_LIMIT_WINDOW=60

# Retry Configuration
MAX_RETRIES=3
RETRY_BACKOFF=2
```

## 💻 Usage

### Starting the Service

```bash
# Development mode
python src/main.py dev

# Production mode
python src/main.py start

# With specific configuration
python src/main.py start --config config/production.yaml
```

### Natural Language Commands

Send messages via Hermes to trigger Mimo actions:

```
# Create a pull request
"create PR from feature-login to main"

# Deploy a branch
"deploy branch feature-auth to staging"

# Get status
"status of PR-123"

# Create a task
"create task: fix login bug in auth module"
```

### API Endpoints

#### Health Check
```bash
curl http://localhost:8000/api/v1/health
```

#### Webhook Receivers
```bash
# Hermes webhook
POST http://localhost:8000/api/v1/webhooks/hermes

# Mimo webhook
POST http://localhost:8000/api/v1/webhooks/mimo
```

#### Trigger Actions
```bash
# Create PR via API
curl -X POST http://localhost:8000/api/v1/actions/create-pr \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "source_branch": "feature-new",
    "target_branch": "main",
    "title": "New Feature",
    "description": "Description here"
  }'
```

## 📚 API Documentation

Full API documentation is available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI Spec: `http://localhost:8000/openapi.json`

### Key Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/health` | Health check |
| POST | `/api/v1/webhooks/hermes` | Hermes webhook receiver |
| POST | `/api/v1/webhooks/mimo` | Mimo webhook receiver |
| POST | `/api/v1/actions/create-pr` | Create pull request |
| POST | `/api/v1/actions/deploy` | Trigger deployment |
| GET | `/api/v1/status/{id}` | Get action status |
| GET | `/api/v1/metrics` | Prometheus metrics |

## 🚢 Deployment

### Docker Compose

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Kubernetes

```bash
# Apply configurations
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/secrets.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/ingress.yaml

# Scale horizontally
kubectl scale deployment hermes-mimo-agent --replicas=5
```

### Helm Chart

```bash
# Install using Helm
helm install hermes-mimo ./charts/hermes-mimo \
  --namespace integration \
  --values values-production.yaml
```

## 📊 Monitoring

### Metrics Dashboard

The agent exposes Prometheus-compatible metrics:

```bash
# Access metrics endpoint
curl http://localhost:8000/api/v1/metrics
```

### Key Metrics

- `hermes_messages_received_total`: Total messages from Hermes
- `mimo_actions_executed_total`: Total actions executed on Mimo
- `processing_duration_seconds`: Message processing time
- `error_rate`: Error rate percentage
- `active_connections`: Current active connections

### Grafana Setup

1. Import the dashboard from `monitoring/grafana-dashboard.json`
2. Configure Prometheus datasource
3. Set up alerts for critical metrics

### Log Aggregation

```bash
# ELK Stack configuration in docker-compose
docker-compose up elk

# Access Kibana at http://localhost:5601
```

## 🔒 Security

### Authentication

- OAuth 2.0 for user authentication
- JWT tokens for API access
- API key validation for webhooks

### Encryption

- TLS 1.3 for data in transit
- AES-256 for sensitive data at rest
- Secure credential storage via Vault integration

### RBAC

Define roles in `config/rbac.yaml`:

```yaml
roles:
  admin:
    permissions: ["read", "write", "delete", "configure"]
  developer:
    permissions: ["read", "write"]
  viewer:
    permissions: ["read"]
```

### Security Best Practices

- Regular security audits
- Input sanitization against injection attacks
- Rate limiting to prevent abuse
- Audit logging for all actions

## 🧪 Testing

### Run Tests

```bash
# Unit tests
pytest tests/unit -v --cov=src --cov-report=html

# Integration tests
pytest tests/integration -v --cov=src --cov-report=html

# All tests with coverage
pytest tests/ -v --cov=src --cov-report=term-missing --cov-fail-under=90
```

### Test Coverage

The project maintains 90%+ code coverage:

```bash
# Generate coverage report
coverage html
open htmlcov/index.html
```

### Load Testing

```bash
# Run load tests with locust
locust -f tests/load/locustfile.py --host=http://localhost:8000
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines

- Follow PEP 8 style guidelines
- Write tests for new features
- Update documentation
- Ensure 90%+ test coverage

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 📞 Support

- Documentation: [docs/](docs/)
- Issues: [GitHub Issues](../../issues)
- Email: support@example.com

## 🎯 Success Metrics

- ✅ Seamless bidirectional sync between Hermes and Mimo
- ✅ <1% error rate in production
- ✅ Sub-second response times
- ✅ 99.9% uptime SLA
- ✅ 80% reduction in manual intervention

---

Built with ❤️ by the Integration Team
