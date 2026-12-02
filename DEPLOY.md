# RTC VarSim v1.1.0 deployment handoff

This candidate adds deployment support, without changing crop criteria or
research data. CIP IT will fork the CIP Rwanda code repository for hosting.
Keep the existing v1.0.0 tag unchanged. Review this candidate before publication.

## Access and confidentiality

**The server must remain private while the internal catalogue is used.**
Restrict access with the CIP network/VPN and/or authenticated reverse proxy.
ALLOWED_HOSTS is not authentication. Do not expose the backend or private data
directory to the Internet. HTTPS is required on the private front end.

**GitHub contains code only, no research data.** The data bundle is supplied
separately through OneDrive, by the project owner; no link belongs in this guide.
Never upload the bundle, extracted data or populated .env to GitHub or a release.
Public environmental data and internal catalogues have separate bundle sections.
The bundle excludes Jean-Claude's trial workbooks, variety-source inventories,
validation tables and research PDFs.

## 1. Prerequisites and code installation

- Python 3.12, a private host, TLS/authentication reverse proxy and process
  supervision managed by CIP IT. Linux and Windows commands follow.
- Authorized OneDrive copies of RTC-VarSim-runtime-data.zip and
  RTC-VarSim-runtime-data.sha256.
- Disk for the ZIP (about 1.61 GB), extracted entries (about 1.69 GB), environment,
  generated results, logs and backups. Do not allocate just the compressed size.
- Start with one worker/thread; each process caches arrays in RAM. Measure host
  memory before increasing concurrency. No database is required.

Clone the CIP fork and create a new environment; do not move an existing venv.

~~~bash
git clone <CIP-fork-url> rtc-varsim
cd rtc-varsim
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
~~~

Windows PowerShell:

~~~powershell
git clone <CIP-fork-url> rtc-varsim
cd rtc-varsim
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
~~~

Direct runtime versions are pinned, including the Django 5.2 security patch,
raster stack, static server and platform-specific WSGI server. The exact tested
Windows environment is recorded in the handoff. Validate Linux/Docker on the
actual CIP host before claiming that host is deployed.

## 2. Verify and install the separate OneDrive data

Keep the downloads outside the Git checkout. Verify the whole ZIP against the
SHA-256 sidecar supplied through the authorized handoff.

Linux, in the download directory:

~~~bash
sha256sum -c RTC-VarSim-runtime-data.sha256
~~~

PowerShell:

~~~powershell
$expected = ((Get-Content .\RTC-VarSim-runtime-data.sha256 -Raw).Trim() -split '\s+')[0]
$actual = (Get-FileHash .\RTC-VarSim-runtime-data.zip -Algorithm SHA256).Hash
if ($actual.ToLowerInvariant() -ne $expected.ToLowerInvariant()) { throw 'Checksum mismatch' }
~~~

Bundle layout:

~~~text
public/data/       CHELSA display grid, inventory/mask/plan, native monthly
                   normals and portable markers, composite pH, public guide JSON
public/assets/     generated geoBoundaries basemap
internal/data/     tolerance catalogue and internal RAB reference JSON
BUNDLE.json        per-file sizes, classification and SHA-256
SHA256SUMS         per-file SHA-256 including the inventory
~~~

Use the installer instead of flattening the ZIP manually. It checks each file,
rejects traversal/duplicate destinations, and refuses to overwrite different
installed inputs. Both data sections map into DATA_DIR; the basemap maps into
DATA_DIR/_assets. The original research files are unchanged. Copied job folder
strings are normalized to relative paths; raster/catalogue bytes are preserved.

~~~bash
.venv/bin/python scripts/install_runtime_bundle.py /private-download/RTC-VarSim-runtime-data.zip --data-dir /srv/rtc-varsim/data
mkdir -p /srv/rtc-varsim/runs
~~~

~~~powershell
.\.venv\Scripts\python.exe scripts/install_runtime_bundle.py D:\private-download\RTC-VarSim-runtime-data.zip --data-dir D:\RTC-VarSim-runtime\data
New-Item -ItemType Directory -Force D:\RTC-VarSim-runtime\runs | Out-Null
~~~

The installer flag --without-internal omits the internal section. Without an
independently authorized replacement tolerance catalogue the app cannot operate.
Omitting the RAB overlay also changes the effective Kabode cycle. Do not remove
references silently and claim that the scientific comparison is unchanged.

Grant the service read access to inputs and write access only to RUNS_DIR.
Keep source downloads, annual extracts, HTTP caches and trial data off the
runtime server. Use persistent, access-controlled results with a retention policy.

## 3. Environment

Copy .env.example to .env locally, or use the CIP secret manager/process variables.
Existing process variables win. Populated .env is ignored by Git and Docker.
Generate a fresh secret locally; never send or commit the value:

~~~bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
~~~

| Variable | Configuration |
|---|---|
| DJANGO_SETTINGS_MODULE | platform_app.settings_production |
| DJANGO_SECRET_KEY | Newly generated private value, at least 50 characters |
| DJANGO_DEBUG | 0; production rejects enabled debug |
| DJANGO_ALLOWED_HOSTS | Explicit CIP hostname(s), comma-separated, no scheme/port |
| DJANGO_CSRF_TRUSTED_ORIGINS | Explicit HTTPS origin(s), port included if needed |
| RTCVARSIM_DATA_DIR | Absolute path to installed runtime inputs |
| RTCVARSIM_RUNS_DIR | Separate, writable output directory |
| RTCVARSIM_ASSETS_DIR | Optional; default DATA_DIR/_assets |
| RTCVARSIM_TRUST_PROXY | 1 only behind a trusted proxy replacing X-Forwarded-Proto |

Replace all example hosts and paths. Windows requires Windows absolute paths.
HTTPS redirect, secure cookies, no-sniff and frame denial are active. HSTS uses
one hour without automatic subdomain coverage/preload; domain-wide policy is
for CIP IT to decide rather than silently applying it to other services.

## 4. Preflight and production launch

~~~bash
.venv/bin/python scripts/check_runtime.py --data-dir /srv/rtc-varsim/data --runs-dir /srv/rtc-varsim/runs
.venv/bin/python manage.py check --deploy
.venv/bin/gunicorn platform_app.wsgi:application --bind 127.0.0.1:8765 --workers 1 --threads 1 --timeout 300 --access-logfile -
~~~

PowerShell, in a visible console:

~~~powershell
.\.venv\Scripts\python.exe scripts/check_runtime.py --data-dir D:\RTC-VarSim-runtime\data --runs-dir D:\RTC-VarSim-runtime\runs
.\.venv\Scripts\python.exe manage.py check --deploy
.\.venv\Scripts\waitress-serve.exe --listen=127.0.0.1:8765 --threads=1 --trusted-proxy=127.0.0.1 --trusted-proxy-headers=x-forwarded-proto platform_app.wsgi:application
~~~

After foreground acceptance testing, use systemd or the approved Windows service
manager for restart/log supervision. Do not use Django runserver in production.
The private TLS/authentication proxy forwards to loopback, replaces forwarded
headers and retains Host. Align proxy/application timeouts. WhiteNoise serves
styles/scripts/basemap with DEBUG=False. Research data has no file-serving route.
The landing page redirects to /demo/. The legacy Rwanda pilot needs extra inputs
and is not included in this Africa-only runtime package.

The runtime check checks files, array shape, catalogue presence and every native
tile reference; it never invents missing data. Restart after deliberately replacing
inputs because a running process caches arrays. This is not agronomic validation.

## 5. Optional Docker

Build from the code-only checkout; .dockerignore excludes data and secrets.

~~~bash
docker build -t rtc-varsim:1.1.0 .
docker run --rm --name rtc-varsim --env-file /private-config/rtc-varsim.env -p 127.0.0.1:8765:8765 -v /srv/rtc-varsim/data:/runtime/data:ro -v /srv/rtc-varsim/runs:/runtime/runs rtc-varsim:1.1.0
~~~

Use container paths in the environment file. The container runs as UID/GID 10001;
grant it write access to the host runs directory. Keep the data mount read-only.
The image has no catalogue, archive or secret. Docker must be validated on the
target host; providing a Dockerfile is not a claim of an executed container test.

## 6. Acceptance check

1. From the permitted private network, open the real HTTPS address. Verify the
   certificate and access restrictions before loading any internal catalogue.
2. Open /demo/ and confirm styles, scripts and offline Africa basemap load.
3. Choose Sweetpotato, Kabode, November; press Check variety criteria.
4. With the supplied inputs and reference overlay, expected Summary counts:
   0/3 = 33,726; 1/3 = 52,126; 2/3 = 21,610; 3/3 = 34,778;
   not evaluable = 1,710. The 150-day cycle includes November through March.
5. Inspect all four tabs, click a land cell and test reference-site climate.
   Native reference sampling needs the separate native monthly rasters/markers.
6. Confirm new result files appear only in RUNS_DIR, restart, and check inputs
   remain available. Do not compare cycle scenarios with unknown historical
   planting dates as though they were statistical validation.

Run software tests from a code-only checkout:

~~~bash
python -m unittest discover -s tests -q
~~~

Four legacy private-data integration skips remain explicit. Deployment tests use
fabricated fixtures to check configuration, paths and ZIP integrity.

## Sources

- Django: https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
- Gunicorn: https://docs.gunicorn.org/
- Waitress: https://docs.pylonsproject.org/projects/waitress/en/stable/
- WhiteNoise: https://whitenoise.readthedocs.io/en/stable/base.html
- Environmental-data sources, rights and regeneration: README.md and the private
  bundle inventory. Internal catalogue rights remain separate from software.
