# AI-Powered Media Analysis Platform - Specification

## 1. Project Overview

- **Project Name**: AI Media Analyzer
- **Type**: Full-stack Django Web Application
- **Core Functionality**: Upload images, analyze using AI model (fruit freshness detection), view results and history
- **Target Users**: General users for image analysis, admins for management

## 2. Technical Stack

- **Backend**: Django 5.x with Django REST Framework
- **AI Model**: Keras model for fruit freshness classification (fresh/rotten)
- **Database**: SQLite (development), PostgreSQL (production-ready)
- **Frontend**: HTML/CSS/JavaScript with Bootstrap 5

## 3. Model Information

- **Model File**: `weights/fruit_fresh_rotten_model.keras`
- **Input**: Image (likely 224x224 or similar)
- **Output**: Classification (fresh/rotten categories)

## 4. UI/UX Specification

### 4.1 Color Palette
- **Primary**: #2E7D32 (Green - representing freshness)
- **Secondary**: #FF5722 (Orange - representing ripeness/rotten)
- **Background**: #F5F5F5
- **Surface**: #FFFFFF
- **Text Primary**: #212121
- **Text Secondary**: #757575

### 4.2 Typography
- **Font Family**: "Segoe UI", "Roboto", sans-serif
- **Headings**: Bold, 24-32px
- **Body**: Regular, 14-16px

### 4.3 Layout Structure
- **Header**: Fixed navbar with logo, navigation, user menu
- **Main Content**: Centered container, max-width 1200px
- **Pages**:
  - Home (upload form)
  - Gallery (history list)
  - Detail (result view)

### 4.4 Components
- **Upload Form**: Drag-drop zone, file input, preview thumbnail, progress bar
- **Gallery Cards**: Thumbnail, filename, date, status badge, result summary
- **Result Display**: Full image, classification result, confidence score

## 5. Functionality Specification

### 5.1 Media Upload Module
- Django Model: MediaUpload (file, title, timestamp, status, result)
- Django Form: File type validation (.jpg, .jpeg, .png)
- View: GET (render form), POST (process upload)
- Admin users: all file types; Normal users: .jpg, .jpeg only

### 5.2 AI Model Integration
- Module: `ai_engine/` with model loading, preprocessing, inference
- Model path: `weights/fruit_fresh_rotten_model.keras` (mounted volume)

### 5.3 Upload History
- List view: Paginated (20 items/page), reverse chronological
- Display: thumbnail, filename, date, status badge, result summary
- Detail view: full image, complete results, metadata

### 5.4 REST API Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/uploads/ | Upload media file |
| GET | /api/v1/uploads/ | List uploads (paginated) |
| GET | /api/v1/uploads/{id}/ | Get upload details |
| GET | /api/v1/uploads/{id}/result/ | Get AI result |
| DELETE | /api/v1/uploads/{id}/ | Delete upload |
| POST | /api/v1/analyze/ | Upload + immediate analysis |

## 6. Project Structure

```
E:\AI\
├── ai_media_platform/      # Django project
│   ├── settings.py
│   ├── urls.py
│   └── ...
├── media_app/              # Main Django app
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   └── templates/
├── ai_engine/              # AI processing module
│   ├── model_loader.py
│   ├── predictor.py
│   └── __init__.py
├── media/                  # Uploaded files
├── weights/                # Model weights
│   └── fruit_fresh_rotten_model.keras
├── requirements.txt
└── manage.py
```