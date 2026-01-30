# AI Smart Apply - E2E Test Suite

Comprehensive Selenium-based end-to-end testing for the AI Smart Apply application.

## Overview

This test suite covers:
- **Job Posting Tests** - Verify job discovery, scraping, and posting functionality
- **Automation Workflow Tests** - Test the full job application automation process
- **Extension Tests** - Browser extension functionality, form detection, and filling

## Structure

```
tests/e2e/
├── conftest.py              # Test configuration, fixtures, and page objects
├── pytest.ini               # Pytest configuration
├── requirements.txt         # Test dependencies
├── run_tests.bat           # Windows test runner
├── run_tests.py            # Python test runner (cross-platform)
├── test_job_posting.py     # Job posting E2E tests
├── test_automation_workflow.py  # Automation workflow tests
├── test_extension.py       # Browser extension tests
├── reports/                # HTML test reports
└── screenshots/            # Test screenshots
```

## Prerequisites

1. **Python 3.11+** installed
2. **Chrome browser** installed
3. **Backend server** running at `localhost:8000`
4. **Frontend server** running at `localhost:5173`

## Quick Start

### Windows (Batch Script)
```batch
cd tests/e2e
run_tests.bat
```

### Cross-Platform (Python Script)
```bash
cd tests/e2e
python run_tests.py --suite all --report
```

### Direct pytest
```bash
cd tests/e2e
pip install -r requirements.txt
pytest -v
```

## Running Specific Test Suites

### Job Posting Tests
```bash
python run_tests.py --suite jobs
# or
pytest test_job_posting.py -v
```

### Automation Workflow Tests
```bash
python run_tests.py --suite automation
# or
pytest test_automation_workflow.py -v
```

### Extension Tests
```bash
python run_tests.py --suite extension
# or
pytest test_extension.py -v -m extension
```

### Quick Smoke Test
```bash
python run_tests.py --suite smoke
# or
pytest -m "not slow" --maxfail=3
```

## Test Runner Options

```
python run_tests.py [options]

Options:
  --suite, -s     Test suite: all, jobs, automation, extension, smoke
  --report, -r    Generate HTML report
  --verbose, -v   Increase verbosity
  --parallel, -p  Run tests in parallel
  --headless      Run in headless mode
  --markers, -m   Run tests matching markers
  --file, -f      Run specific test file
  --test, -t      Run specific test function
  --maxfail       Stop after N failures
```

## Test Markers

- `@pytest.mark.e2e` - End-to-end tests
- `@pytest.mark.extension` - Browser extension tests
- `@pytest.mark.slow` - Long-running tests
- `@pytest.mark.api` - API-only tests (no browser)
- `@pytest.mark.smoke` - Quick smoke tests

### Running by marker:
```bash
pytest -m "e2e and not slow"
pytest -m extension
pytest -m api
```

## Configuration

Edit `conftest.py` to change configuration:

```python
@dataclass
class TestConfig:
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_URL: str = "http://localhost:8000"
    API_BASE_URL: str = f"{BACKEND_URL}/api/v1"
    IMPLICIT_WAIT: int = 10
    EXPLICIT_WAIT: int = 30
    PAGE_LOAD_TIMEOUT: int = 60
```

### Environment Variables

- `HEADLESS=true` - Run tests in headless mode
- `CHROME_DRIVER_PATH` - Custom ChromeDriver path

## Test Reports

HTML reports are saved to `reports/` directory:

```bash
python run_tests.py --suite all --report
```

Reports include:
- Test results summary
- Detailed error messages
- Screenshots on failure
- Test duration metrics

## Screenshots

Screenshots are saved to `screenshots/` directory:
- Automatically on test failure
- Can be manually captured using `page.take_screenshot("name")`

## Writing New Tests

### Page Object Pattern

```python
from conftest import BasePage, config

class MyPage(BasePage):
    MY_ELEMENT = (By.CSS_SELECTOR, ".my-element")
    
    def do_something(self):
        element = self.wait_for_element(self.MY_ELEMENT)
        element.click()
```

### Test Class

```python
import pytest
from conftest import config

@pytest.mark.e2e
class TestMyFeature:
    def test_feature_works(self, driver, test_config):
        driver.get(test_config.FRONTEND_URL)
        # ... test logic
```

### API Test

```python
@pytest.mark.api
class TestMyAPI:
    def test_api_endpoint(self, api_client, test_config):
        response = api_client.get(f"{test_config.API_BASE_URL}/endpoint/")
        assert response.status_code == 200
```

## Troubleshooting

### Chrome driver issues
```bash
# Clear cached drivers
pip uninstall webdriver-manager
pip install webdriver-manager
```

### Tests timing out
- Increase `EXPLICIT_WAIT` in config
- Check if servers are running

### Extension not loading
- Verify extension path in `conftest.py`
- Check `EXTENSION_PATH` variable

## CI/CD Integration

For CI pipelines, use headless mode:

```bash
python run_tests.py --suite all --headless --report
```

GitHub Actions example:
```yaml
- name: Run E2E Tests
  run: |
    cd tests/e2e
    pip install -r requirements.txt
    python run_tests.py --suite smoke --headless --report
  env:
    HEADLESS: true
```
