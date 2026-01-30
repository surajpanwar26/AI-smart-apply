#!/usr/bin/env python
"""
E2E Test Runner for AI Smart Apply
Provides various options for running Selenium E2E tests
"""

import subprocess
import sys
import os
from pathlib import Path
from datetime import datetime
import argparse


def check_dependencies():
    """Check if required packages are installed"""
    required = ['pytest', 'selenium', 'requests', 'faker']
    missing = []
    
    for package in required:
        try:
            __import__(package)
        except ImportError:
            missing.append(package)
    
    if missing:
        print(f"Missing packages: {', '.join(missing)}")
        print("Installing from requirements.txt...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])


def run_tests(test_args: list, report: bool = False):
    """Run pytest with given arguments"""
    base_cmd = [sys.executable, '-m', 'pytest']
    
    if report:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        reports_dir = Path('reports')
        reports_dir.mkdir(exist_ok=True)
        report_file = reports_dir / f'e2e_report_{timestamp}.html'
        test_args.extend(['--html', str(report_file), '--self-contained-html'])
        print(f"Report will be saved to: {report_file}")
    
    cmd = base_cmd + test_args
    print(f"Running: {' '.join(cmd)}")
    print("-" * 50)
    
    result = subprocess.run(cmd)
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description='E2E Test Runner for AI Smart Apply')
    
    parser.add_argument('--suite', '-s', choices=['all', 'jobs', 'automation', 'extension', 'smoke'],
                       default='all', help='Test suite to run')
    parser.add_argument('--report', '-r', action='store_true', help='Generate HTML report')
    parser.add_argument('--verbose', '-v', action='count', default=1, help='Verbosity level')
    parser.add_argument('--parallel', '-p', action='store_true', help='Run tests in parallel')
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    parser.add_argument('--markers', '-m', help='Run tests matching markers')
    parser.add_argument('--file', '-f', help='Run specific test file')
    parser.add_argument('--test', '-t', help='Run specific test function')
    parser.add_argument('--maxfail', type=int, default=0, help='Stop after N failures')
    
    args = parser.parse_args()
    
    # Change to tests/e2e directory
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    
    # Check dependencies
    check_dependencies()
    
    # Build pytest arguments
    pytest_args = []
    
    # Verbosity
    pytest_args.append('-' + 'v' * args.verbose)
    
    # Traceback style
    pytest_args.extend(['--tb', 'short'])
    
    # Suite selection
    if args.file:
        pytest_args.append(args.file)
    elif args.suite == 'jobs':
        pytest_args.append('test_job_posting.py')
    elif args.suite == 'automation':
        pytest_args.append('test_automation_workflow.py')
    elif args.suite == 'extension':
        pytest_args.append('test_extension.py')
        pytest_args.extend(['-m', 'extension'])
    elif args.suite == 'smoke':
        pytest_args.extend(['-m', 'not slow', '--maxfail', '3'])
    else:
        pytest_args.append('.')
    
    # Specific test
    if args.test:
        pytest_args.extend(['-k', args.test])
    
    # Markers
    if args.markers:
        pytest_args.extend(['-m', args.markers])
    
    # Parallel execution
    if args.parallel:
        pytest_args.extend(['-n', 'auto'])
    
    # Max failures
    if args.maxfail > 0:
        pytest_args.extend(['--maxfail', str(args.maxfail)])
    
    # Set headless mode via environment variable
    if args.headless:
        os.environ['HEADLESS'] = 'true'
    
    # Run tests
    print("=" * 60)
    print("    AI Smart Apply - E2E Test Runner")
    print("=" * 60)
    print(f"\nSuite: {args.suite}")
    print(f"Report: {'Yes' if args.report else 'No'}")
    print(f"Headless: {'Yes' if args.headless else 'No'}")
    print()
    
    return run_tests(pytest_args, report=args.report)


if __name__ == '__main__':
    sys.exit(main())
