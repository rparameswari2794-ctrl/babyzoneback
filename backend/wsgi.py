# backend/wsgi.py
import os
import sys
from django.core.wsgi import get_wsgi_application

# Add your project directory to the sys.path
# IMPORTANT: Replace 'yourusername' with your actual PythonAnywhere username
path = '/home/yourusername/babyzone'
if path not in sys.path:
    sys.path.append(path)

# Add parent directory if needed
parent_path = '/home/yourusername'
if parent_path not in sys.path:
    sys.path.append(parent_path)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'backend.settings')

application = get_wsgi_application()