"""Production-only settings: explicit secret, hosts, HTTPS and external inputs."""
import os
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from .settings import *  # noqa: F403 - retain the tested application configuration


def env_list(name):
    """Read a comma-separated environment list without accepting empty entries."""
    return [item.strip() for item in os.environ.get(name, '').split(',') if item.strip()]


SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or 'INSECURE' in SECRET_KEY:
    raise ImproperlyConfigured('Set DJANGO_SECRET_KEY to a newly generated secret of at least 50 characters.')
DEBUG = False
if os.environ.get('DJANGO_DEBUG', '0').lower() not in ('0', 'false', ''):
    raise ImproperlyConfigured('Production settings do not permit DJANGO_DEBUG=True.')
ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS')
if not ALLOWED_HOSTS or any('*' in host or '/' in host or ':' in host for host in ALLOWED_HOSTS):
    raise ImproperlyConfigured('Set DJANGO_ALLOWED_HOSTS to explicit host names or IPv4 addresses, without schemes or ports.')
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_TRUSTED_ORIGINS')
if any(not origin.startswith('https://') or '*' in origin for origin in CSRF_TRUSTED_ORIGINS):
    raise ImproperlyConfigured('Production CSRF origins must be explicit HTTPS origins.')

RTCVARSIM_DATA_DIR = Path(os.environ.get('RTCVARSIM_DATA_DIR', BASE_DIR / 'data')).resolve()
RTCVARSIM_RUNS_DIR = Path(os.environ.get('RTCVARSIM_RUNS_DIR', BASE_DIR / 'runs')).resolve()
RTCVARSIM_ASSETS_DIR = Path(os.environ.get('RTCVARSIM_ASSETS_DIR', RTCVARSIM_DATA_DIR / '_assets')).resolve()
if RTCVARSIM_RUNS_DIR == RTCVARSIM_DATA_DIR or RTCVARSIM_DATA_DIR in RTCVARSIM_RUNS_DIR.parents:
    raise ImproperlyConfigured('Store writable runs outside the private research data directory.')

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_HSTS_SECONDS = 3600
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
# Enable only behind a trusted proxy which strips client-supplied forwarding
# headers and sets this one itself. Keep the backend bound to loopback/private.
if os.environ.get('RTCVARSIM_TRUST_PROXY') == '1':
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
ROOT_URLCONF = 'platform_app.urls_production'
WSGI_APPLICATION = 'platform_app.wsgi.application'
