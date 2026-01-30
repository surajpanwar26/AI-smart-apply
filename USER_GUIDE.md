# AI Smart Apply - Complete User Guide

## 🚀 Quick Start

### Desktop App (Recommended)

1. **Launch the Desktop App:**
   ```bash
   cd "c:\Users\surpanwar\AI Smart apply\electron"
   npm start
   ```
   Or double-click the executable in `dist-electron\win-unpacked\AI Smart Apply.exe`

2. **The app will automatically:**
   - Start the backend server on port 8000
   - Launch the frontend dashboard
   - Connect to the configured SERP API

---

## 🔑 API Configuration

### SerpAPI (Google Jobs) - **Already Configured!**
Your SerpAPI key is already set up:
```
Key: ca1188296776a81845f5d377890d83c6073f398d07fb03f2ff804898f9c0eb33
```

This enables searching jobs from Google Jobs via SerpAPI.

---

## 🔍 Job Search Features

### 1. SerpAPI Job Search
Search jobs from Google Jobs:

**Via API:**
```bash
POST http://localhost:8000/api/v1/jobs/scrape_serpapi/
{
    "search_term": "software engineer",
    "location": "New York",
    "results_wanted": 25
}
```

**Via Desktop App:**
- Go to Dashboard → Job Search
- Enter your search terms and location
- Click "Search with SerpAPI"

### 2. Multi-Platform Scraping (JobSpy)
Search LinkedIn, Indeed, Glassdoor, ZipRecruiter simultaneously:

**Via API:**
```bash
POST http://localhost:8000/api/v1/jobs/scrape/
{
    "search_term": "python developer",
    "location": "San Francisco",
    "platforms": ["linkedin", "indeed", "glassdoor"],
    "results_wanted": 50
}
```

### 3. View Available Providers
```bash
GET http://localhost:8000/api/v1/jobs/scraper_providers/
```

Returns:
- **SerpAPI** (Google Jobs) - Requires API key ✅ Configured
- **JobSpy** (Multi-platform) - No API key needed ✅
- **RapidAPI** - Optional
- **Adzuna** - Optional

---

## ⚡ One-Click Apply

Queue multiple jobs for automated application:

**Via API:**
```bash
POST http://localhost:8000/api/v1/jobs/one_click_apply/
{
    "job_ids": ["uuid-1", "uuid-2", "uuid-3"],
    "auto_fill_form": true
}
```

**Options:**
- `job_ids`: List of job UUIDs to apply to
- `apply_all_discovered`: Set to `true` to apply to all discovered jobs (max 50)
- `auto_fill_form`: Enable smart form auto-fill

---

## 🤖 Pilot Mode (Automated Job Applications)

Enable fully automated job hunting:

**Enable Pilot Mode:**
```bash
POST http://localhost:8000/api/v1/jobs/pilot_mode/
{
    "enabled": true,
    "search_keywords": ["software engineer", "python developer"],
    "locations": ["New York", "Remote"],
    "max_daily_applications": 50,
    "auto_apply_threshold": 85,
    "filters": {
        "min_salary": 100000,
        "remote_only": false,
        "exclude_companies": ["Company X"]
    }
}
```

**Disable Pilot Mode:**
```bash
POST http://localhost:8000/api/v1/jobs/pilot_mode/
{
    "enabled": false
}
```

---

## 🧩 Chrome Extension Setup

### Installation Steps:

1. **Open Chrome Extensions:**
   - Navigate to `chrome://extensions/`
   - Enable "Developer mode" (toggle in top-right)

2. **Load the Extension:**
   - Click "Load unpacked"
   - Select the folder: `c:\Users\surpanwar\AI Smart apply\extension`

3. **Pin the Extension:**
   - Click the puzzle piece icon in Chrome toolbar
   - Pin "AI Smart Apply" for easy access

### Using the Extension:

1. **Open a Job Page:**
   - Go to any job application page (LinkedIn, Indeed, Greenhouse, Lever, etc.)

2. **Click the Extension Icon:**
   - The popup will show detected fields
   - Click "Auto-Fill" to populate the form

3. **Supported Platforms:**
   - LinkedIn Jobs
   - Indeed
   - Glassdoor
   - Greenhouse.io
   - Lever.co
   - Workday
   - iCIMS
   - Taleo
   - Jobvite
   - SmartRecruiters
   - Ashby

### Extension Features:
- 🔍 **Field Detection**: Automatically identifies form fields
- 📝 **Smart Auto-Fill**: Fills in your information
- 🧠 **Answer Learning**: Remembers your previous answers
- 📊 **Application Tracking**: Logs all applications

---

## 📊 Dashboard Features

Access at: http://localhost:5173 (or via Desktop App)

### Pages:
- **Dashboard**: Overview of applications, stats, and recent activity
- **Jobs**: Browse discovered jobs, filter, and apply
- **Resumes**: Manage resume templates and versions
- **Settings**: Configure preferences and API keys
- **Analytics**: Track application success rates

---

## 🔧 API Endpoints Reference

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/jobs/jobs/` | GET | List all jobs |
| `/api/v1/jobs/scrape/` | POST | Scrape jobs (JobSpy) |
| `/api/v1/jobs/scrape_serpapi/` | POST | Scrape jobs (SerpAPI) |
| `/api/v1/jobs/one_click_apply/` | POST | Queue jobs for apply |
| `/api/v1/jobs/pilot_mode/` | POST | Enable/disable pilot mode |
| `/api/v1/jobs/scraper_providers/` | GET | List available providers |
| `/api/v1/jobs/stats/` | GET | Get job statistics |

---

## 🧪 Testing

Run E2E tests:
```bash
cd "c:\Users\surpanwar\AI Smart apply"
python -m pytest tests/e2e/ -v
```

Run SerpAPI feature tests:
```bash
python -m pytest tests/e2e/test_serpapi_features.py -v
```

---

## 🛠️ Troubleshooting

### Backend Not Starting
1. Check Python is installed: `python --version`
2. Install dependencies: `pip install -r backend/requirements.txt`
3. Check port 8000 is free: `netstat -an | findstr 8000`

### Extension Not Working
1. Ensure extension is loaded in Developer mode
2. Check the extension has permissions for the site
3. Open DevTools (F12) → Console for errors

### SerpAPI Rate Limits
- Free tier: 100 searches/month
- If rate limited, try again after some time
- Consider using JobSpy as fallback (no limits)

### Desktop App White Screen
- Wait for backend to fully start (3-5 seconds)
- Check if backend is running: http://localhost:8000/api/v1/jobs/stats/

---

## 📈 Success Metrics

Track your job hunting success:
- **Jobs Discovered**: Total jobs found
- **Applications Sent**: Number of applications
- **Response Rate**: % of callbacks received
- **Interview Rate**: % converting to interviews

---

## 🔐 Security Notes

- API keys are stored in `backend/core/settings.py`
- Never commit secrets to git
- Use environment variables for production:
  ```bash
  export SERP_API_KEY=your_key_here
  ```

---

## 📞 Support

For issues or feature requests, check the logs:
- Backend logs: `backend/logs/django.log`
- Extension logs: Chrome DevTools → Console

---

**Happy Job Hunting! 🎯**
