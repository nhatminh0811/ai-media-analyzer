# AI-Powered Media Analysis Platform

A full-stack Django application with Docker deployment for AI-powered image analysis.

## Project Overview

This application allows users to upload images and receive AI-powered analysis results using a pre-trained Keras model for fruit freshness classification (fresh/rotten).

## Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   Nginx     │────▶│  Django     │────▶│ PostgreSQL  │
│ Load Balancer│    │  (Gunicorn) │     │   Database  │
└─────────────┘     └──────┬──────┘     └─────────────┘
                           │
                    ┌──────▼──────┐
                    │    Redis    │
                    │   Cache     │
                    └─────────────┘
```

- **Nginx**: Reverse proxy and load balancer
- **Django**: Web application (2 replicas for scaling)
- **PostgreSQL**: Primary database
- **Redis**: Cache and session storage

## Prerequisites

- Docker (20.10+)
- Docker Compose (1.29+)
- 2GB RAM minimum
- Model file: `weights/fruit_fresh_rotten_model.keras`

## Setup Instructions

### 1. Clone and Prepare

```bash
git clone <repository-url>
cd ai-media-platform
```

### 2. Place Model Weights

Place your trained model in the `weights/` directory:

```
weights/
└── fruit_fresh_rotten_model.keras
```

### 3. Build and Run

```bash
docker-compose up --build
```

The application will be available at:
- **Web UI**: http://localhost
- **API**: http://localhost/api/v1/

### 4. Stop the Application

```bash
docker-compose down
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/uploads/` | Upload a media file |
| GET | `/api/v1/uploads/` | List all uploads (paginated) |
| GET | `/api/v1/uploads/{id}/` | Get upload details |
| GET | `/api/v1/uploads/{id}/result/` | Get AI analysis result |
| DELETE | `/api/v1/uploads/{id}/` | Delete upload |
| POST | `/api/v1/analyze/` | Upload + immediate analysis |

### Example Commands

```bash
# Upload file
curl -X POST http://localhost/api/v1/uploads/ \
  -F "file=@image.jpg"

# List uploads
curl http://localhost/api/v1/uploads/

# Get result
curl http://localhost/api/v1/uploads/1/result/

# Upload and analyze immediately
curl -X POST http://localhost/api/v1/analyze/ \
  -F "file=@image.jpg"
```

## Development (Local)

### Setup Virtual Environment

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

pip install -r requirements.txt
```

### Run Migrations

```bash
python manage.py migrate
python manage.py createsuperuser  # Optional
```

### Run Development Server

```bash
python manage.py runserver
```

Access at http://127.0.0.1:8000

## Horizontal Scaling

Scale the application to N replicas:

```bash
docker-compose up --scale web=4
```

The load balancer (Nginx) will distribute requests across all replicas using least connections strategy.

### Scaling Demo

```bash
# Scale up to 4 instances
docker-compose up --scale web=4

# Scale down to 2 instances
docker-compose up --scale web=2

# View running containers
docker ps
```

## Health Checks

The application includes health check endpoints:

- **Django Health**: http://localhost/health/
- **Docker Health**: Configured in docker-compose.yml

### Manual Health Check

```bash
curl http://localhost/health/
```

Response:
```json
{
  "status": "ok",
  "model_loaded": true,
  "database": "connected"
}
```

## Bonus Features Implemented

### 1. Load Balancer (Nginx)
- Strategy: Least Connections
- Multiple backend replicas supported
- Request logging shows which instance handles each request

### 2. Horizontal Scaling
- Docker Compose scaling: `--scale web=N`
- Redis-backed sessions for consistency
- Shared media volume for file access across replicas

### 3. Health Checks & Auto-Healing
- Docker HEALTHCHECK in docker-compose.yml
- Django /health/ endpoint
- Auto-restart: `restart: unless-stopped`

## Known Limitations

- Model uses fallback predictor when TensorFlow not available
- File upload limited to 10MB
- Only JPG, JPEG, PNG supported

## Future Improvements

- Add video upload support
- Implement async processing with Celery
- Add user authentication
- Deploy to Kubernetes
- Add more AI models (object detection, segmentation)

## License

MIT License