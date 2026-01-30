# 🚀 AI Smart Apply - Automated Job Application System

## Overview

A production-grade, fully automated job application system that discovers jobs, generates tailored resumes & cover letters, and intelligently fills multi-page application forms with human-in-the-loop safety.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              AI SMART APPLY                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────┐  ┌─────────────────────┐  ┌─────────────────────┐ │
│  │  BROWSER EXTENSION  │  │   BACKEND CORE      │  │  FRONTEND DASHBOARD │ │
│  │  (Client Layer)     │  │   (Intelligence)    │  │  (Control Layer)    │ │
│  ├─────────────────────┤  ├─────────────────────┤  ├─────────────────────┤ │
│  │ • Form Detection    │  │ • Job Intelligence  │  │ • Job Pipeline      │ │
│  │ • Field Mapping     │◄─┤ • Resume Generator  │◄─┤ • Application Log   │ │
│  │ • Auto-Fill Logic   │  │ • Cover Letter Gen  │  │ • Confidence View   │ │
│  │ • Page Navigation   │  │ • Learning System   │  │ • Manual Override   │ │
│  │ • CAPTCHA Detection │  │ • Automation Engine │  │ • Template Editor   │ │
│  └─────────────────────┘  └─────────────────────┘  └─────────────────────┘ │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Key Features

### 🔍 Job Discovery & Intelligence
- Automatic job page detection
- Job description parsing & keyword extraction
- Relevance scoring against user profile
- Skills matching & gap analysis

### 📄 AI-Powered Document Generation
- Tailored resume generation (no hallucination)
- Multiple cover letter styles
- ATS-friendly formatting
- PDF & DOCX output

### 🤖 Smart Form Automation
- Dynamic form field detection
- Semantic field mapping
- Confidence-based auto-fill
- Multi-page flow handling
- CAPTCHA detection & pause

### 🧠 Learning & Memory
- Question similarity clustering
- Answer reuse across applications
- Human feedback integration
- Continuous improvement

### 🛡️ Safety & Control
- Human-in-the-loop for low confidence
- No silent submissions
- Full transparency & explainability
- Manual override capability

## Tech Stack

| Layer | Technology |
|-------|------------|
| Desktop App | Electron |
| Browser Extension | Chrome Manifest V3, JavaScript |
| Backend | Python, Django, Django REST Framework |
| Database | SQLite (default) / PostgreSQL |
| Frontend | React, TypeScript, TailwindCSS, Vite |
| AI/ML | OpenAI API |

## Project Structure

```
ai-smart-apply/
├── electron/                   # Electron Desktop App
│   ├── main.js                # Main process
│   ├── preload.js             # IPC bridge
│   └── package.json           # Electron config
├── backend/                    # Django Backend (Python)
│   ├── api/                   # REST API endpoints
│   ├── apps/                  # Django apps
│   ├── core/                  # Settings
│   └── manage.py              # Django CLI
├── frontend/                   # React Dashboard
│   ├── src/
│   │   ├── components/        # UI components
│   │   ├── pages/             # Page components
│   │   └── services/          # API services
│   └── package.json           # Frontend config
├── extension/                  # Chrome Extension
│   ├── manifest.json
│   ├── background/            # Service worker
│   ├── content/               # Content scripts
│   └── popup/                 # Extension popup
├── config/                     # App configuration
├── LAUNCH.bat                  # 🚀 EASY ONE-CLICK LAUNCHER
├── dev.bat                     # Full development launcher
├── START.bat                   # Quick Electron launcher
└── build_desktop_app.bat       # Production build script
```

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+
- Git

### 🚀 Easy Launch (Recommended)
```
Simply double-click:  LAUNCH.bat

That's it! The launcher will:
✅ Check and install all dependencies automatically
✅ Start the backend server
✅ Start the frontend development server  
✅ Open the Electron desktop application
```

### Alternative Launchers
| File | Description |
|------|-------------|
| **LAUNCH.bat** | 🚀 **Recommended** - Easy one-click launcher with visual feedback |
| dev.bat | Development mode with hot reload |
| START.bat | Quick Electron-only launcher |

### Manual Setup (Advanced)
```bash
# 1. Install backend dependencies
pip install -r backend/requirements.txt

# 2. Install frontend dependencies
cd frontend && npm install && cd ..

# 3. Install Electron dependencies
cd electron && npm install && cd ..

# 4. Start each service manually:
#    Terminal 1: python run.py --backend-only
#    Terminal 2: cd frontend && npm run dev
#    Terminal 3: cd electron && npm run dev
```

### Build Production Desktop App
```bash
build_desktop_app.bat
# Output: dist-electron/ folder with installer
```

## Safety & Ethics

- ✅ Respects website terms of service
- ✅ CAPTCHA always requires manual intervention
- ✅ No fake credentials or experiences
- ✅ No silent/hidden submissions
- ✅ All AI outputs are reviewable
- ✅ Designed for personal use & learning

## License

MIT License - Personal use only
