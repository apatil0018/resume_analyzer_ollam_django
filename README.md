# ResumeIQ — AI-Powered Resume Analyzer

A full-stack Django project that uses the **Ollama phi model** to analyze resumes locally — no cloud API needed.

---

## ✨ Features

- **Upload** PDF, DOCX, or TXT resumes (up to 10MB)
- **phi Model Analysis** via Ollama running locally
- **Scoring** — Overall, Skills Match, Experience, Education (0–100)
- **AI Hiring Recommendation** — Strong Yes / Yes / Maybe / No / Strong No
- **Skill Extraction & Gap Analysis** — See present and missing skills
- **Strengths & Weaknesses** — Detailed AI-generated feedback
- **Actionable Recommendations** — Specific improvement suggestions
- **Job Description Matching** — Paste a JD for targeted analysis
- **Interview Questions** — AI-generated questions for the candidate
- **Analysis History** — Search, filter, and sort all past analyses
- **Admin Panel** — Full Django admin for all models
- **Real-time Ollama Status** — Live connection indicator in the navbar
- **Dark UI** — Glassmorphism design with Syne + Space Mono fonts

---

## 🏗 Project Structure

```
resume_analyzer/
├── manage.py
├── requirements.txt
├── db.sqlite3                    # Created after migrate
├── media/resumes/                # Uploaded resume files
├── resume_analyzer/
│   ├── settings.py               # Django settings + Ollama config
│   ├── urls.py                   # Root URL conf
│   └── wsgi.py
└── analyzer/
    ├── models.py                 # ResumeUpload, JobDescription, AnalysisResult
    ├── views.py                  # All views (dashboard, upload, detail, list)
    ├── services.py               # OllamaService — LLM integration
    ├── utils.py                  # PDF/DOCX/TXT text extraction
    ├── forms.py                  # ResumeUploadForm, JobDescriptionForm
    ├── urls.py                   # App URL patterns
    ├── admin.py                  # Admin registrations
    ├── apps.py
    └── templates/analyzer/
        ├── base.html             # Base layout with nav + loading overlay
        ├── dashboard.html        # Home dashboard with stats
        ├── upload.html           # Resume upload + job context form
        ├── analysis_detail.html  # Full analysis result view
        └── analysis_list.html    # Filterable history table
```

---

## ⚙️ Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) installed and running
- phi model pulled in Ollama

---

## 🚀 Setup & Run

### 1. Install Ollama & pull phi

```bash
# Install Ollama: https://ollama.com/download
ollama serve          # Start Ollama server
ollama pull phi       # Download phi model (~1.6 GB)
```

### 2. Clone / extract project

```bash
cd resume_analyzer
```

### 3. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 4. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 5. Run migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Create a superuser (for Admin panel)

```bash
python manage.py createsuperuser
```

### 7. Start the Django server

```bash
python manage.py runserver
```

Open **http://127.0.0.1:8000** in your browser.

---

## 🔧 Configuration

Edit `resume_analyzer/settings.py`:

```python
# Ollama Configuration
OLLAMA_BASE_URL = 'http://localhost:11434'   # Change if Ollama is remote
OLLAMA_MODEL    = 'phi3:latest'                       # Or 'phi3', 'llama3', etc.
```

Or use environment variables:

```bash
export OLLAMA_BASE_URL=http://localhost:11434
export OLLAMA_MODEL=phi3:latest
```

---

## 🌐 Pages

| URL | Description |
|-----|-------------|
| `/` | Dashboard with stats and recent analyses |
| `/upload/` | Upload resume + job description form |
| `/analysis/<id>/` | Full analysis detail with scores |
| `/analyses/` | Filterable history of all analyses |
| `/api/ollama-status/` | JSON API: Ollama connection check |
| `/admin/` | Django admin panel |

---

## 🤖 How the LLM Integration Works

1. **Text Extraction** — `utils.py` reads PDF (pypdf), DOCX (python-docx), or TXT
2. **Info Extraction** — `OllamaService.extract_resume_info()` sends resume text to phi, gets structured JSON back (name, email, skills, etc.)
3. **Full Analysis** — `OllamaService.analyze_resume()` sends resume + optional JD to phi, gets scores, strengths, weaknesses, recommendation
4. **Persistence** — All results saved to SQLite via Django ORM
5. **Display** — Rich dark-UI templates render the parsed JSON

---

## 📦 Dependencies

```
Django>=4.2
requests>=2.31       # HTTP calls to Ollama API
pypdf>=3.17          # PDF text extraction
python-docx>=1.1     # DOCX text extraction
Pillow>=10.0         # Image handling
```

---

## 💡 Tips

- **First analysis is slower** — Ollama loads phi into memory (~10–30s)
- **Subsequent runs are faster** — Model stays warm in memory
- **Add a JD** — Job description gives a much more targeted analysis
- **Try phi3** — Better quality, set `OLLAMA_MODEL = 'phi3'` in settings
- **Longer resumes** — Only first ~2500 chars sent to model due to phi's context window

---

## 🛠 Extending

- **Add more models** — Change `OLLAMA_MODEL` in settings, or add a model selector UI
- **Celery** — Move analysis to background task for production
- **PostgreSQL** — Replace SQLite in `DATABASES` settings for production
- **Authentication** — Django auth is wired in; add login views for user isolation
- **Export** — Add PDF export of analysis results using reportlab or weasyprint
