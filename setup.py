"""
AI Smart Apply - Production-Ready Job Application Automation System
One-click installer with hot reload support.
"""

from setuptools import setup, find_packages
import os

# Read README for long description
def read_readme():
    readme_path = os.path.join(os.path.dirname(__file__), 'README.md')
    if os.path.exists(readme_path):
        with open(readme_path, 'r', encoding='utf-8') as f:
            return f.read()
    return "AI Smart Apply - Job Application Automation System"

# Read requirements
def read_requirements():
    req_path = os.path.join(os.path.dirname(__file__), 'backend', 'requirements.txt')
    requirements = []
    if os.path.exists(req_path):
        with open(req_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#'):
                    requirements.append(line)
    return requirements

setup(
    name="ai-smart-apply",
    version="1.0.0",
    author="AI Smart Apply Team",
    author_email="support@aismartapply.local",
    description="Production-grade automated job application system with AI-powered resume tailoring",
    long_description=read_readme(),
    long_description_content_type="text/markdown",
    url="https://github.com/aismartapply/ai-smart-apply",
    packages=find_packages(where='backend'),
    package_dir={'': 'backend'},
    python_requires=">=3.10",
    install_requires=read_requirements(),
    extras_require={
        'dev': [
            'pytest>=7.4.0',
            'pytest-django>=4.7.0',
            'black>=24.0.0',
            'flake8>=7.0.0',
            'isort>=5.13.0',
        ],
    },
    entry_points={
        'console_scripts': [
            'aismartapply=launcher.cli:main',
            'asa=launcher.cli:main',
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Environment :: Console",
        "Environment :: Web Environment",
        "Framework :: Django :: 5.0",
        "Intended Audience :: End Users/Desktop",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Office/Business",
    ],
    include_package_data=True,
    zip_safe=False,
)
