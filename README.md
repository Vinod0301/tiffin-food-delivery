# Tiffin 4.2 — Portfolio Edition — Full-stack food ordering platform

An upgraded version of the supplied Tiffin project for a Python developer portfolio. Customers browse restaurants and dishes, keep an account cart, place COD or test-mode online orders, and track order status. Owners manage their own menus and orders. Admins manage restaurants, owners and users. No delivery-partner module, real-time GPS, AI recommendations, microservices, Kubernetes or mobile apps are included. Razorpay test-mode payments are optional.

## Stack and architecture

React 18 + Vite → same-origin JSON API (Django REST Framework + Simple JWT) → MySQL 8.4. Nginx serves the production React bundle and proxies API/admin requests; Gunicorn runs Django. SQLite is an optional lightweight local/test fallback, not the Docker production database.

```
foodapp/
  config/                Django settings, URLs and WSGI
  food/                  models, serializers, views, permissions, admin, tests
    migrations/          checked-in schema
    management/commands/seed.py
  frontend/
    src/components/      menu, search, order list, photos, reusable forms
    src/services/        request client, JWT and local storage
    src/App.jsx          role-aware navigation and cart
  deploy/                reverse-proxy example
  compose.yaml           MySQL, backend, frontend
  .env.example           environment settings
```

## Quick start (Windows, recommended: Docker Desktop)

1. Extract the ZIP. Install/start Docker Desktop with the WSL 2 engine.
2. Open PowerShell in the extracted `foodapp` directory.
3. Run:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose exec backend python manage.py seed
docker compose ps
```

Open http://localhost:8080. The DB is internal to Docker and does not bind host port 3306 (avoiding conflicts with an existing MySQL installation). Change `PORT` in .env if 8080 is occupied.

Local seeded admin: `admin`; owners: `owner1` through `owner15`; default development password: `TiffinDemo!2026` (or your configured DEMO_PASSWORD). Register your own customer account using the frontend. Django internal admin (active staff superusers only): http://localhost:8080/admin/; React restaurant panel: http://localhost:8080/owner/ (or log in as an owner from the home page). The obsolete /owner-admin/ route has been removed and returns HTTP 404. Do not use demo passwords on public deployments.

```powershell
docker compose logs -f backend
docker compose down
```

The named MySQL volume persists across container restarts. Do not use `docker compose down -v` unless you want to delete its database.

## Native Windows development (without Docker)

Install Python 3.12, Node 22+, and optionally MySQL 8.4. In PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed
.\.venv\Scripts\python.exe manage.py runserver 8000
```

Calling python.exe directly avoids PowerShell execution-policy problems with Activate.ps1. If mysqlclient cannot install on your local Windows version, use Docker (recommended) or install the appropriate MySQL client build dependencies. Without MYSQL_DB the local server uses SQLite. To use your own MySQL server, create a database and dedicated user, then set environment variables before running migrate:

```powershell
$env:MYSQL_DB="tiffin"
$env:MYSQL_USER="tiffin"
$env:MYSQL_PASSWORD="your-password"
$env:MYSQL_HOST="127.0.0.1"
$env:MYSQL_PORT="3306"
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Vite proxies /api to Django port 8000. The backend URL alone is not the React page. Docker Compose automatically reads .env; native Django reads shell environment variables.

## Tests and build

```powershell
.\.venv\Scripts\python.exe -m pytest -q
cd frontend
npm ci
npm run build
```

Or use `docker compose exec backend python -m pytest -q` after granting the MySQL application user permission to create/drop a dedicated test database (never point tests at a production database). The automated suite covers login, token rotation/revocation, registration, role permissions, owner isolation, order visibility, server-calculated totals, invalid/foreign/sold-out dishes, search and the original seed count.

## API endpoints

All paths below are under /api and use JSON. Send Authorization: Bearer ACCESS_TOKEN for authenticated actions.

| Method | Path | Permission |
|---|---|---|
| POST | /auth/register, /auth/login | Public |
| POST | /auth/refresh, /auth/logout | Refresh token |
| GET | /auth/me | Authenticated |
| GET | /restaurants | Public |
| POST | /restaurants | Admin |
| PATCH/DELETE | /restaurants/{id} | Owner/admin; deletion admin only |
| GET | /restaurants/{id}/dishes | Public (available dishes); manager sees all |
| POST | /restaurants/{id}/dishes | Restaurant owner/admin |
| GET | /restaurants/{id}/revenue?date=YYYY-MM-DD | Restaurant owner/admin |
| GET | /dishes | Global search, public, paginated (24/page) |
| PATCH/DELETE | /dishes/{id} | Restaurant owner/admin |
| GET/POST | /orders | Role-scoped list; customer-only creation |
| PATCH | /orders/{id} | Restaurant owner/admin |
| GET/DELETE | /users, /users/{id} | Admin only |

Example search: `/api/dishes?q=tikka&veg=veg&min_price=100&max_price=250&min_rating=4&page=1`. Food type veg/nonveg/unknown is a sample classification, not an allergen guarantee; owners can change it. A customer order uses `{"restaurant":1,"delivery_address":{"recipient_name":"Example Customer","house_number":"12","street_address":"Market Road","landmark":"","city":"Lucknow","state":"Uttar Pradesh","pincode":"226001","mobile":"9876543210"},"items":[{"id":1,"qty":2}]}`. The backend computes prices from current menu records, ignores client prices/total, snapshots line prices and rolls back invalid orders.

## Persistence & security decisions

JWT access tokens expire after 15 minutes; refresh tokens after 7 days, with rotation and blacklist on logout. Session and cart are browser-local, persist across refresh and guest-to-customer login, and clear on explicit logout (cart is intentionally single-restaurant). Local storage is convenient for this portfolio project but exposed to XSS; for a production-hardened app move refresh tokens to HttpOnly Secure cookies with CSRF protection. Cart quantities are not synchronized across devices and cached menu prices are estimates until checkout. The app does not accept payment or collect card data.

All 15 original restaurants and 600 dishes are seeded, with original names, categories, sample pricing algorithm, addresses and ratings. Ambiguous dish ingredients are marked unverified. The original pre-v2 ZIP did not include a database or existing migrations. The v4 ZIP includes migrations from v2 and subsequent additive migrations. Existing v2 orders retain their original address text, and the new address fields default to blank for legacy records. See the upgrade instructions below.

## Deploy on a Linux VPS (Docker + HTTPS)

This is an actual Django/MySQL app, not a static site. Use a Linux VPS/account that supports persistent containers and volumes. No hosting account or public domain was supplied, so a live URL is not included.

1. Copy the source to a VPS, install Docker Engine with Compose and Caddy. Point a domain's DNS record at the VPS.
2. Copy .env.example to .env. Set DEBUG=0, a random 50+ character SECRET_KEY, unique MySQL passwords, ALLOWED_HOSTS=localhost,127.0.0.1,your-domain, CSRF_TRUSTED_ORIGINS=https://your-domain and BIND_IP=127.0.0.1. Remove DEMO_PASSWORD to seed owners with unusable passwords; set individual passwords later using changepassword. Never commit .env.
3. Run `docker compose up --build -d`, `docker compose exec backend python manage.py seed`, and `docker compose exec backend python manage.py createsuperuser`. Use a unique strong password.
4. Adapt deploy/Caddyfile.example to your domain and install it as the host Caddy configuration. Permit ports 80/443 in the firewall, not 3306/8000/8080. Caddy terminates TLS and forwards to the local Nginx container; HTTPS cookies and trusted origin configuration protect Django admin.
5. Verify `https://your-domain/api/health`, register and order as a customer, then verify owner/admin permissions. Back up the MySQL volume/database; monitor logs and update dependencies.

This deployment configuration needs validation on the actual VPS. The included app uses sample photos from Wikipedia when no image URL is provided; network failures show a fallback. For a production catalogue, upload licensed dish photos and curate dietary labels.

## Upgrade an existing Tiffin v2 installation

If you already ran the previous Docker version, use your existing project directory and keep your existing .env and MySQL named volume. Back up the database first; do not run docker compose down -v. Replace the source files with this release, then run:

```powershell
docker compose up --build -d
docker compose ps
```

The backend applies migrations automatically at startup. If required, manually run `docker compose exec backend python manage.py migrate`. Do not reseed an existing populated database. Existing users, orders and catalogue data remain in the existing volume. If you change the Compose project name or directory, you may inadvertently create a different database volume; retain the former project identity.

For a native installation, run `python manage.py migrate` in the existing virtual environment, then restart Django and run `npm ci` and `npm run dev` in frontend.

## New in v3

- Restaurant owners land on a React dashboard with the same header, card styling, themes and menu layout as customers. Dashboard includes opening/closing the restaurant, editing details, menu management and order management. Administrators can select Revenue for any restaurant in their restaurant list.
- Revenue has today's gross order value, all-time gross order value, and a date selector with the last seven daily totals. Only orders currently marked Delivered count; pending/cancelled orders are excluded. Daily periods use Asia/Kolkata (IST). Delivery timestamps are saved on status changes, and repeated Delivered saves do not double-count. If a delivered order is later changed to another status, it no longer contributes to revenue. This is gross delivered order value, not profit or independent payment settlement.
- Legacy delivered records had no separate delivery timestamp, so the migration uses their order creation date as an estimate for historical revenue. Existing legacy addresses remain intact. As in v2, admin deletion of a restaurant or customer can remove related order records; totals reflect retained orders.
- Light and dark modes share the same design tokens across the React website and persist in browser local storage.
- Checkout collects full recipient name, house/flat number, street/area, optional landmark, city/district, state/UT, Indian 6-digit PIN code and 10-digit mobile. Required fields, PIN and mobile are validated on the server. The API now requires a structured delivery_address object when placing new orders; older API clients must be updated. Customers and authorized managers can view the order's delivery details.

## Earlier v3 verification (historical)

- Django system check: passed.
- Migration consistency check: no changes detected.
- Upgrade migration applied successfully to the existing SQLite test/development database.
- pytest: 29 passed using SQLite, Django 5.2 and DRF 3.16.1, including revenue calculations, IST date boundaries, status changes, owner isolation and checkout validation.
- React/Vite build: succeeded (Vite 6.4.6).
- Node regression tests: 4 passed (session/cart persistence, JWT refresh and theme persistence). Run `npm test` from frontend.
- MySQL/Docker integration not executed here (Docker and native MySQL development libraries unavailable). GitHub Actions workflow is included for MySQL + frontend verification after pushing the repository; the workflow has not been run.
- Browser end-to-end validation was attempted but Chromium could not start because its executable was missing. No live deployment has been performed.


## Tiffin 4.0 — Upgrade and demonstration

Back up your existing database and source. Keep your existing `.env` and Docker Compose project name so the same MySQL volume is reused. Replace source files, then:

```powershell
docker compose up --build -d
docker compose ps
```

The backend runs migrations automatically; alternatively run `docker compose exec backend python manage.py migrate`. **Never run down -v** unless you intend to delete the database. For a new database only, run `docker compose exec backend python manage.py seed`. Existing data retains its primary keys and order summaries. Migration 0005 snapshots the legacy total as subtotal and marks previously delivered COD records as paid. Existing restaurants remain approved; newly created owner restaurants await approval.

### Customer workflow
- Log in; an authenticated cart is stored in the database (one restaurant at a time). Guest cart lives locally and is imported only when the account cart is empty; existing account cart takes precedence. Changing quantities uses server validation. Checkout clears the database cart. Cart is not shared between different accounts.
- Profile: first and last name, email, mobile, password change, multiple labelled addresses and a default address. New order addresses are immutable snapshots independent of later address edits.
- Checkout: server quote uses current dish prices, coupon rules, delivery fee and demo tax. Default fees are INR 30 delivery and 5% demo tax on the discounted subtotal, calculated in integer INR (tax rounded half-up, percent discount rounded down, capped by coupon maximum). Set TIFFIN_DELIVERY_FEE and TIFFIN_TAX_PERCENT in .env for local testing. These are demonstration pricing rules, not tax advice.
- COD order workflow: Placed → Confirmed → Preparing → Ready for pickup → Out for delivery → Delivered. Customers may cancel COD before preparation; paid online orders cannot be cancelled through this demo, because refunds are not implemented. A pending online order can be cancelled before gateway order creation. Delivered and cancelled are terminal. Status changes are recorded in OrderEvent; legacy orders show their current recorded status.
- Order history supports reorder (current availability/prices, replaces cart), PDF order invoice/receipt, and exactly one restaurant review per delivered order.

### Razorpay test-mode payment
Create **test-mode** API keys in your own Razorpay dashboard. Set these in your existing .env (never commit your secret):
```dotenv
RAZORPAY_KEY_ID=rzp_test_your_key
RAZORPAY_KEY_SECRET=your_test_secret
```
Rebuild/restart with `docker compose up --build -d`. Without test credentials, COD remains functional and online payment is unavailable. Native development: set the two environment variables in the terminal before starting Django. Only rzp_test_ keys are accepted.
At checkout choose online payment. An order is created in Pending payment. The backend creates the provider order in paise; the browser opens Razorpay Checkout. The backend verifies HMAC using its stored gateway order ID, verifies a captured payment from the provider API including amount, currency and order ID, and only then moves the order to Placed. If payment is dismissed, use Pay / retry from Orders; a previously captured transaction can be reconciled. Configure automatic capture in Razorpay test settings. Real webhooks, refund management and live-payment settlement are intentionally not implemented; do not enable real money. The gateway test was mocked; no genuine Razorpay transaction was attempted.

### Owners and administrators
Owner: dashboard shows today's, calendar-week, calendar-month and all-time gross delivered order totals (IST), daily chart, menu availability, reviews, hours. Hours use one daily schedule, including overnight; both blank or equal means all day. Actual checkout and global search enforce opening hours and approval. Manual Open/Close remains independent. Admin: Analytics counts customers, restaurants, active/inactive (approved + manually enabled, not current hours), pending approvals, orders, gross delivered revenue; compare restaurants and export CSV. Approve/revoke restaurants, deactivate/reactivate user accounts, create/edit/disable/delete coupons with percentage, minimum subtotal, cap and expiry. Disabling accounts/restaurants preserves orders through React APIs. The internal Django admin is restricted to active staff superusers; business workflows and state changes use the React APIs.

### Additional endpoints
All paths relative to /api, authenticated except public restaurant reviews.
- GET/PATCH /profile; POST /profile/password
- GET/POST /addresses; PATCH/DELETE /addresses/{id}
- GET/PUT /cart; POST /checkout/quote
- POST /orders/{id}/cancel, /reorder, /pay, /verify-payment, /review
- GET /orders/{id}/invoice (PDF)
- GET /restaurants/{id}/reviews
- PATCH /restaurants/{id}/approval; PATCH /users/{id}/account
- GET/POST /coupons; PATCH/DELETE /coupons/{id}
- GET /admin/analytics; GET /admin/sales.csv (CSV)

### Verification and limitations
- Backend tests run on SQLite; frontend Node tests and Vite production build are included in verification. MySQL Docker integration, public deployment and real Razorpay test transaction require your environment. No browser end-to-end visual verification in this environment.
- Existing JWT session tokens still use browser local storage; refresh tokens are revoked when a password changes, but already-issued access tokens have their normal short expiry. This release does not implement HttpOnly cookie auth, email verification, or password reset.
- The PDF invoice is a demonstration receipt, not a statutory tax invoice. Revenue is gross delivered order value including the demo charges and discounts, not restaurant profit or bank-confirmed settlement.

## Tiffin 4.1 — Panel consolidation

- React customer, owner and platform admin panels remain unchanged. Use the main website and the appropriate account role; the React admin remains the primary business management interface, including Coupons.
- Django /admin/ is for internal technical work only: login and every protected admin view require an active user with both staff and superuser flags. Existing registered models and Django user/group administration remain available to authorized superusers. A staff flag alone is not sufficient.
- Removed the old owner-only Django AdminSite and URL routes; /owner-admin/ and descendants return HTTP 404 in Django, Nginx and via the Vite development proxy. /owner/ still leads into the React owner panel.
- No database schema changes required. Keep existing .env and Compose volume, replace source and rebuild with docker compose up --build -d.

## Tiffin 4.2 — Free cloud portfolio deployment

Follow [DEPLOY_RENDER.md](DEPLOY_RENDER.md) for the complete Windows/GitHub, TiDB Cloud and Render instructions. The new `render.yaml` creates **one free Render Docker web service**, not separate frontend/backend services. Vite is built inside `Dockerfile.render`; Django serves the compiled application and API at the same HTTPS origin. The application uses the external MySQL-compatible TiDB Cloud Starter database through `django-tidb` with certificate and hostname verification. No database is stored on Render's temporary filesystem.

Local Docker Compose and native MySQL remain unchanged. A fresh cloud database is seeded with the original 15 restaurants and 600 dishes automatically; the first admin (`admin`) and owner (`owner1`) use private, different environment-provided passwords. Other seeded owners have unusable passwords until configured. First-run secrets can be removed from Render after the first successful deployment; subsequent starts do not reset accounts or recreate removed menus. All cloud data is separate from your local MySQL database. Razorpay remains optional and test-mode only. The cloud build displays a portfolio-demo notice and asks users to use fictional checkout details.

Do not use this free-tier demo for real payments, genuine delivery, customer personal information, or production workloads. No hosting account or live URL is included.

See [VERIFICATION.md](VERIFICATION.md) for exact checks and limitations for this release. Earlier verification sections describe past versions, not current cloud test results.
