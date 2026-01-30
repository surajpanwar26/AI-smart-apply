#!/usr/bin/env python3
"""
AI Smart Apply - One-Click Runner with Hot Reload
Run this file to start the app. Changes to code are automatically reloaded.
"""
import os
import sys
import subprocess
import time
import threading
import webbrowser
from pathlib import Path

# Colors for terminal
class C:
    G = '\033[92m'  # Green
    B = '\033[94m'  # Blue
    Y = '\033[93m'  # Yellow
    R = '\033[91m'  # Red
    W = '\033[0m'   # Reset
    BOLD = '\033[1m'

def banner():
    # Use ASCII-safe characters for Windows compatibility
    print(f"""{C.B}{C.BOLD}
    ========================================================
    |        AI SMART APPLY - Job Automation               |
    |           Hot Reload Enabled - Dev Mode              |
    ========================================================{C.W}
    """)

def get_root():
    return Path(__file__).parent.absolute()

def install_deps():
    """Install Python dependencies if needed"""
    root = get_root()
    req_file = root / 'backend' / 'requirements.txt'
    if not req_file.exists():
        req_file = root / 'requirements.txt'
    
    if req_file.exists():
        print(f"{C.Y}Checking dependencies...{C.W}")
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', str(req_file), '-q'], 
                      capture_output=True)
        print(f"{C.G}[OK] Dependencies ready{C.W}")

def run_backend_hot():
    """Run Django backend with hot reload"""
    root = get_root()
    backend_dir = root / 'backend'
    manage_py = backend_dir / 'manage.py'
    
    if manage_py.exists():
        print(f"{C.G}Starting Backend (Django) with hot reload on port 8000...{C.W}")
        env = os.environ.copy()
        env['PYTHONDONTWRITEBYTECODE'] = '1'
        subprocess.Popen(
            [sys.executable, str(manage_py), 'runserver', '0.0.0.0:8000'],
            cwd=str(backend_dir),
            env=env
        )
    else:
        # Fallback: run main.py with watchdog for hot reload
        print(f"{C.G}Starting Backend with hot reload...{C.W}")
        try:
            import watchdog  # noqa: F401 - Check if watchdog is available
            run_with_watchdog(root)
        except ImportError:
            print(f"{C.Y}Installing watchdog for hot reload...{C.W}")
            subprocess.run([sys.executable, '-m', 'pip', 'install', 'watchdog', '-q'])
            run_with_watchdog(root)

def run_with_watchdog(root):
    """Run main.py with file watching for hot reload"""
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    from typing import Any, Dict
    
    process: Dict[str, Any] = {'instance': None}
    
    def start_app():
        if process['instance']:
            process['instance'].terminate()
            process['instance'].wait()
        print(f"{C.B}(Re)starting app...{C.W}")
        process['instance'] = subprocess.Popen([sys.executable, str(root / 'main.py')])
    
    class ReloadHandler(FileSystemEventHandler):
        def __init__(self):
            self.last_reload = 0
        
        def on_modified(self, event):
            if str(event.src_path).endswith('.py'):
                now = time.time()
                if now - self.last_reload > 1:  # Debounce
                    self.last_reload = now
                    print(f"{C.Y}Change detected: {event.src_path}{C.W}")
                    start_app()
    
    observer = Observer()
    observer.schedule(ReloadHandler(), str(root / 'backend'), recursive=True)
    observer.schedule(ReloadHandler(), str(root), recursive=False)
    observer.start()
    
    start_app()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        if process['instance']:
            process['instance'].terminate()
    observer.join()

def run_frontend_hot():
    """Run frontend with hot reload (Vite)"""
    root = get_root()
    frontend_dir = root / 'frontend'
    package_json = frontend_dir / 'package.json'
    
    if package_json.exists():
        print(f"{C.G}Starting Frontend (Vite) with hot reload on port 5173...{C.W}")
        # Install node modules if needed
        if not (frontend_dir / 'node_modules').exists():
            print(f"{C.Y}Installing frontend dependencies...{C.W}")
            subprocess.run(['npm', 'install'], cwd=str(frontend_dir), shell=True, capture_output=True)
        
        subprocess.Popen(
            ['npm', 'run', 'dev'],
            cwd=str(frontend_dir),
            shell=True
        )
    else:
        print(f"{C.Y}[!] No frontend found, running backend only{C.W}")

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--backend-only', action='store_true', help='Run backend only (for Electron)')
    args = parser.parse_args()

    banner()
    root = get_root()
    
    print(f"{C.B}Project: {root}{C.W}\n")
    
    # Install dependencies
    install_deps()
    
    if args.backend_only:
        # Backend only mode (for Electron)
        print(f"{C.G}Running in backend-only mode (Electron){C.W}")
        run_backend_hot()
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print(f"\n{C.Y}Shutting down...{C.W}")
            sys.exit(0)
        return
    
    # Start backend with hot reload
    backend_thread = threading.Thread(target=run_backend_hot, daemon=True)
    backend_thread.start()
    
    time.sleep(2)
    
    # Start frontend with hot reload
    frontend_thread = threading.Thread(target=run_frontend_hot, daemon=True)
    frontend_thread.start()
    
    time.sleep(3)
    
    print(f"""
{C.G}{C.BOLD}========================================================{C.W}
{C.G}AI Smart Apply is running with HOT RELOAD!{C.W}

   Frontend: {C.B}http://localhost:5173{C.W}
   Backend:  {C.B}http://localhost:8000{C.W}
   API Docs: {C.B}http://localhost:8000/api/docs{C.W}

{C.Y}Any changes you make to .py or frontend files
   will automatically reload - no restart needed!{C.W}

{C.R}Press Ctrl+C to stop{C.W}
{C.G}========================================================{C.W}
    """)
    
    # Open browser (only in standalone mode)
    if not os.environ.get('ELECTRON_APP'):
        try:
            webbrowser.open('http://localhost:5173')
        except Exception:
            pass
    
    # Keep running
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print(f"\n{C.Y}Shutting down...{C.W}")
        sys.exit(0)

if __name__ == '__main__':
    main()
