# Verification — Tiffin 4.2 Render preparation

Checks executed in the workspace on 22 December 2026:

- `python manage.py check`: passed; no issues.
- `python manage.py makemigrations --check --dry-run`: passed; no changes detected.
- `python -m pytest -q`: **44 passed**, on SQLite (including five deployment tests; warnings about missing collected statics during tests and a third-party pytest deprecation).
- `npm test`: **4 passed**.
- `VITE_PUBLIC_DEMO=1 npm run build`: passed; built real React assets with Vite.
- Local same-origin smoke check: passed using production-like Django/WhiteNoise settings with a temporary SQLite configuration. Root HTML, all built Vite assets, HTTPS redirect, health, owner redirect, removed owner-admin 404, Django admin login redirect and admin CSS all verified.
- Parsed render.yaml with PyYAML; checked startup shell syntax with sh -n.

No Docker daemon or mysqlclient system development headers were installed in this workspace. The initial complete pip installation failed at mysqlclient compilation; SQLite test dependencies were installed separately. The Render Dockerfile installs the required native libraries and requirements-render.txt, including django-tidb; a Docker image build job is included in GitHub CI but has not yet run. No native MySQL, TiDB migrations/connection, payment gateway transaction, cloud deployment, public live URL, or browser-based end-to-end customer journey has been verified here. Follow DEPLOY_RENDER.md and validate on the actual cloud database before sharing any live link. The previous version and its sample data are preserved in the cloud seed and local Docker Compose.

All tests use temporary/local data, not a live database. No credentials or populated databases are included.
