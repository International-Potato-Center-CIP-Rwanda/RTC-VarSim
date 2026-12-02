"""Production WSGI entry with explicitly loaded environment and static assets."""
import os
from pathlib import Path
from dotenv import load_dotenv

# A .env file is optional. Existing process variables always win.
load_dotenv(Path(__file__).resolve().parents[1] / '.env', override=False)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'platform_app.settings_production')

from django.core.wsgi import get_wsgi_application
from django.conf import settings
from whitenoise import WhiteNoise

application = WhiteNoise(get_wsgi_application(), root=str(settings.BASE_DIR / 'assets'), prefix='assets/')
extra_assets = Path(getattr(settings, 'RTCVARSIM_ASSETS_DIR', settings.BASE_DIR / 'assets'))
if extra_assets != settings.BASE_DIR / 'assets' and extra_assets.is_dir():
    application.add_files(str(extra_assets), prefix='assets/')
