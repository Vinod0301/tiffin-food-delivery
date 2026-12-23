# Tiffin — Full-Stack Food Ordering Platform

Tiffin is a full-stack food ordering application built with **Python, Django REST Framework and React**. It connects customers, restaurant owners and platform administrators through role-based workflows, from dish discovery and checkout to order management, reviews and revenue analytics.

**[Live Demo](https://tiffin-portfolio.onrender.com/) · [Source Code](https://github.com/Vinod0301/tiffin-food-delivery) · [Deployment Guide](DEPLOY_RENDER.md) · [Verification Report](VERIFICATION.md)**

> Portfolio demonstration only. No real food delivery or charges. Please use fictional customer and address details. The free hosting instance may take time to wake up after inactivity.

| Demo catalogue | User roles | Local automated tests |
| :---: | :---: | :---: |
| 15 restaurants · 600 dishes | Customer · Owner · Admin | 44 backend + 4 frontend passed |

## Features

### Customer

- Register and sign in with JWT access and refresh authentication; retain the session across page refreshes.
- Browse restaurants and globally search dishes by name, cuisine, veg/non-veg/unverified classification, price range and minimum rating.
- Maintain a guest cart in browser storage or a signed-in cart in the database (one restaurant per cart).
- Manage a profile, change password and save multiple Home, Work or Other delivery addresses with a default address.
- Checkout with a server-calculated price breakdown, delivery fee, demo tax and validated coupon discount.
- Place cash-on-delivery orders or use optional Razorpay **test-mode** checkout.
- Track order history and status timeline, cancel eligible orders, reorder, download PDF demo receipts and review delivered orders.
- Switch between light and dark themes.

### Restaurant owner

- Manage the assigned restaurant, menu items, prices, availability, opening hours and open/closed status.
- View and update only the restaurant's own orders through controlled status transitions.
- Review customer ratings and comments.
- View today's, weekly, monthly, all-time and daily revenue summaries for delivered orders (Asia/Kolkata time zone).

### Platform admin

- Manage restaurants, owner accounts, restaurant approval, user activation and menu/order operations.
- View customer and restaurant totals, active/inactive restaurant counts, orders and restaurant-wise gross revenue.
- Create, update or delete coupons and download a CSV sales report.
- Use the React admin panel for business management; the separate Django technical admin is restricted to active staff superusers.

## Tech stack

| Layer | Technology |
| --- | --- |
| Frontend | React 18, Vite 6, JavaScript, CSS |
| Backend | Python 3.12, Django 5.2, Django REST Framework, Django ORM |
| Authentication | Simple JWT, refresh rotation and token blacklist, role/object permissions |
| Database | MySQL 8.4 locally; TiDB Cloud (MySQL-compatible) on Render; SQLite fallback for lightweight local development/tests |
| Payments | Razorpay test API, server-side signature and captured-payment verification |
| Documents | ReportLab PDF receipts, CSV sales exports |
| Infrastructure | Docker, Docker Compose, Nginx (local), Gunicorn, WhiteNoise (cloud), Render |
| Testing & CI | pytest, pytest-django, Node test runner, GitHub Actions |

## Architecture

The application is a modular monolith with a reusable React frontend and a REST API. Frontend and API requests use the same origin in both deployment modes.

```mermaid
flowchart LR
    U["Customer / Owner / Admin"] -->|HTTPS| R
    subgraph R["Render — one Docker web service"]
        UI["React + Vite static bundle"]
        W["Gunicorn + Django / WhiteNoise"]
        API["Django REST API"]
        AUTH["JWT + role permissions"]
        S["Cart, checkout, orders, analytics"]
        W --> UI
        W --> API
        API --> AUTH
        AUTH --> S
    end
    S -->|Verified TLS| DB[("TiDB Cloud")]
    S -->|Optional test API| PAY["Razorpay"]
    GH["GitHub"] -. deploy .-> R
```

**Local development:** Browser → Nginx (port 8080) → React bundle / Gunicorn + Django → MySQL 8.4. Docker Compose orchestrates all three services with a persistent database volume.

**Cloud deployment:** Render builds the Vite bundle and runs Gunicorn inside one web service. Django serves the SPA and WhiteNoise serves static assets. The external TiDB database is accessed through the TiDB-aware Django backend with certificate and hostname verification; application data is not stored on Render's temporary filesystem.

### Data model

Principal relationships (simplified; Django's built-in auth and JWT blacklist tables are omitted).

```mermaid
erDiagram
    USER ||--o| RESTAURANT : owns
    USER ||--o| CUSTOMER_PROFILE : has
    USER ||--o{ SAVED_ADDRESS : saves
    USER ||--o| CART : maintains
    RESTAURANT o|--o{ CART : selected_for
    RESTAURANT ||--o{ DISH : offers
    CART ||--o{ CART_ITEM : contains
    DISH ||--o{ CART_ITEM : selected
    USER ||--o{ ORDER : places
    RESTAURANT ||--o{ ORDER : fulfils
    ORDER ||--o{ ORDER_ITEM : contains
    DISH o|--o{ ORDER_ITEM : references
    ORDER ||--o{ ORDER_EVENT : records
    ORDER ||--o| PAYMENT : has
    ORDER ||--o| REVIEW : receives
    USER ||--o{ REVIEW : writes
    RESTAURANT ||--o{ REVIEW : receives
```

Coupons are stored separately. A placed order keeps its own coupon code, address, line-item names and prices, and billing totals, rather than relying on future catalogue values.

### Order lifecycle

```mermaid
flowchart LR
    A["Pending payment"] -->|Verified test payment| B["Placed"]
    COD["COD checkout"] --> B
    B --> C["Confirmed"]
    C --> D["Preparing"]
    D --> E["Ready for pickup"]
    E --> F["Out for delivery"]
    F --> G["Delivered"]
    B -->|Eligible COD| X["Cancelled"]
    C -->|Eligible COD| X
    A -->|No gateway order yet| X
```

Invalid status changes are rejected by the backend. Delivered COD orders are marked paid in the demonstration workflow. Online orders enter the placed state after successful payment verification. Delivery statuses are simulated by restaurant/admin users; there is no delivery-partner application or GPS tracking.

## Project structure

```text
tiffin-food-delivery/
├── config/                    # Django settings, URL routes, WSGI
├── food/
│   ├── management/commands/   # Sample data seeding and cloud bootstrap
│   ├── migrations/            # Database schema history
│   ├── models.py              # Database entities and relationships
│   ├── serializers.py         # Input validation and API representations
│   ├── views.py               # Authentication, catalogue and order APIs
│   ├── portfolio.py           # Cart, checkout, reviews, analytics, reports
│   ├── commerce.py            # Pricing and order-status rules
│   ├── payments.py            # Razorpay test-mode integration
│   ├── permissions.py         # Role and object authorization
│   ├── tests.py               # Backend regression tests
│   └── test_render.py         # Deployment configuration tests
├── frontend/
│   ├── src/components/        # Reusable React UI components
│   ├── src/services/          # API, JWT, cart and payment client
│   └── tests/                 # Frontend persistence and API tests
├── deploy/                    # Cloud startup and reverse-proxy example
├── .github/workflows/ci.yml    # Automated checks and Docker image build
├── compose.yaml               # Local multi-container stack
├── Dockerfile.render          # Cloud multi-stage image
├── render.yaml                # Render deployment Blueprint
├── .env.example               # Local environment template
├── .env.render.example        # Cloud environment reference (no secrets)
├── DEPLOY_RENDER.md            # Full deployment instructions
└── VERIFICATION.md             # Original local verification record
```

## Run locally

### Prerequisites

- [Git](https://git-scm.com/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) with Docker Compose (recommended on Windows)

Clone the repository and enter the project root:

```powershell
git clone https://github.com/Vinod0301/tiffin-food-delivery.git
cd tiffin-food-delivery
```

In Windows PowerShell:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose exec backend python manage.py seed
docker compose ps
```

If an existing local `.env` is already configured, keep it instead of copying the template over it. On macOS/Linux use `cp .env.example .env` for the first step. Seed a fresh database to load the sample catalogue.

Open [http://localhost:8080](http://localhost:8080).

| Interface | Local path | Live path |
| --- | --- | --- |
| Customer / React admin login | [`/`](http://localhost:8080/) | [`/`](https://tiffin-portfolio.onrender.com/) |
| Restaurant owner login | [`/owner/`](http://localhost:8080/owner/) | [`/owner/`](https://tiffin-portfolio.onrender.com/owner/) |
| Restricted Django admin | [`/admin/`](http://localhost:8080/admin/) | [`/admin/`](https://tiffin-portfolio.onrender.com/admin/) |
| Application health | [`/api/health`](http://localhost:8080/api/health) | [`/api/health`](https://tiffin-portfolio.onrender.com/api/health) |

For local development, the seed command creates `admin` and `owner1` through `owner15` accounts using the local `DEMO_PASSWORD` configuration. Customers register from the main site. Local development passwords must never be used for public hosting; live admin/owner passwords are private.

Useful commands:

```powershell
docker compose logs -f backend
docker compose down
docker compose up -d
```

MySQL is not exposed on the host's port 3306. The named database volume persists after ordinary shutdowns. Do not use `docker compose down -v` unless you intentionally want to erase the local database.

### Native development (without Docker)

Install Python 3.12 and Node.js 22+, then run in PowerShell from the repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed
.\.venv\Scripts\python.exe manage.py runserver 8000
```

Open a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). Vite proxies API requests to Django port 8000. Without MySQL environment variables, Django uses SQLite. If mysqlclient needs native build libraries, use Docker or install the compatible libraries. Native Django reads shell environment variables rather than automatically loading `.env`.

## API reference

API base paths:

- Local Docker: `http://localhost:8080/api`
- Live demo: `https://tiffin-portfolio.onrender.com/api`

Endpoints use JSON unless otherwise specified. Authenticated requests require the header `Authorization: Bearer <access_token>`. The API uses paths without trailing slashes; IDs in braces are placeholders.

### Authentication and customer data

| Method | Path (relative to /api) | Access |
| --- | --- | --- |
| POST | `/auth/register`, `/auth/login` | Public |
| POST | `/auth/refresh`, `/auth/logout` | Refresh token |
| GET | `/auth/me` | Authenticated |
| GET, PATCH | `/profile` | Customer |
| POST | `/profile/password` | Customer |
| GET, POST | `/addresses` | Customer |
| PATCH, DELETE | `/addresses/{id}` | Address owner |
| GET, PUT | `/cart` | Customer |

### Restaurants and dishes

| Method | Path | Access |
| --- | --- | --- |
| GET | `/restaurants` | Public (role-scoped visibility) |
| POST | `/restaurants` | Admin |
| PATCH | `/restaurants/{id}` | Assigned owner / admin |
| DELETE | `/restaurants/{id}` | Admin; marks closed and unapproved |
| GET | `/restaurants/{id}/dishes` | Public, approved/available items |
| POST | `/restaurants/{id}/dishes` | Assigned owner / admin |
| GET | `/dishes` | Public, 24 results per page |
| PATCH, DELETE | `/dishes/{id}` | Assigned owner / admin |
| GET | `/restaurants/{id}/reviews` | Public for approved restaurants; assigned owner/admin otherwise |

### Checkout and orders

| Method | Path | Access |
| --- | --- | --- |
| POST | `/checkout/quote` | Customer |
| GET | `/orders` | Authenticated; role-scoped |
| POST | `/orders` | Customer |
| PATCH | `/orders/{id}` | Assigned owner / admin |
| POST | `/orders/{id}/cancel` | Customer who placed the order; eligible statuses |
| POST | `/orders/{id}/reorder` | Customer who placed the order |
| POST | `/orders/{id}/pay` | Order customer; test mode |
| POST | `/orders/{id}/verify-payment` | Order customer |
| POST | `/orders/{id}/review` | Order customer; delivered orders only |
| GET | `/orders/{id}/invoice` | Order customer / assigned owner / admin; PDF |

### Administration and reporting

| Method | Path | Access |
| --- | --- | --- |
| GET | `/restaurants/{id}/revenue?date=YYYY-MM-DD` | Assigned owner / admin |
| GET, POST | `/coupons` | Admin |
| PATCH, DELETE | `/coupons/{id}` | Admin |
| PATCH | `/restaurants/{id}/approval` | Admin |
| GET | `/users` | Admin |
| DELETE | `/users/{id}` | Admin; deactivates non-admin account |
| PATCH | `/users/{id}/account` | Admin; activate/deactivate |
| GET | `/admin/analytics` | Admin |
| GET | `/admin/sales.csv` | Admin; CSV |
| GET | `/health` | Public; application liveness |

### Request examples

**Public dish search**

[Try the live search API](https://tiffin-portfolio.onrender.com/api/dishes?q=paneer&veg=veg&max_price=250&page=1)

```http
GET /api/dishes?q=paneer&veg=veg&max_price=250&min_rating=4&page=1
```

Supported parameters: `q`, `veg` (`veg`, `nonveg`, `unknown`), `min_price`, `max_price`, `min_rating`, `page`.

**Server-calculated checkout quote**

```http
POST /api/checkout/quote
Authorization: Bearer <access_token>
Content-Type: application/json
```

```json
{
  "restaurant": 1,
  "items": [
    {"id": 1, "qty": 2}
  ],
  "coupon_code": ""
}
```

IDs are illustrative: choose an available restaurant and its dish IDs via the catalogue API. The response contains subtotal, delivery fee, discount, demo tax, final payable amount and online-payment availability. Order creation additionally accepts `delivery_address`, `payment_method` (`COD` or `ONLINE`) and an optional UUID `checkout_key` for retry protection.

## Backend design and security

- **Authorization:** JWT access tokens last 15 minutes and refresh tokens last seven days. Refresh tokens rotate and can be blacklisted. Owner and customer object permissions are checked server-side.
- **Price integrity:** Checkout accepts dish IDs and quantities, not authoritative client prices. Current prices, availability, coupon eligibility, discount limits and total are recomputed before order creation.
- **Data consistency:** Transactions and row locks protect key account/cart/order writes on supported database backends. Order items and delivery addresses are snapshotted; checkout keys help prevent duplicate submissions.
- **Payment verification:** Test-mode Razorpay orders are created on the backend. The backend checks the signature, capture status, gateway order, currency and amount before marking an online order paid.
- **Deployment:** Debug mode is disabled in Render, HTTPS redirects and secure Django cookies are enabled, and database TLS identity is checked. Credentials are configured using environment variables, not committed source files.

## Deployment

The public demo is hosted at [tiffin-portfolio.onrender.com](https://tiffin-portfolio.onrender.com/) using one Render Docker web service and TiDB Cloud Starter.

1. Push the repository to GitHub.
2. Create a MySQL-compatible TiDB Cloud database with a zero spending limit for free-tier usage.
3. Connect the GitHub repository to Render as a Blueprint using `render.yaml` and confirm the Free service plan.
4. Provide the required database connection variables, a unique Django secret key and private bootstrap credentials in Render's environment settings.
5. Deploy. The startup script applies migrations, initializes the sample data and private accounts on a fresh database, collects static files and starts Gunicorn.

For all environment variable names, optional Razorpay test credentials, network allowlisting and troubleshooting, see the [deployment guide](DEPLOY_RENDER.md) and [cloud environment example](.env.render.example). Do not commit real credentials. The free service and database are subject to provider limits; live availability is not guaranteed.

## Tests and verification

The following are recorded results for Tiffin v4.2 from local checks on **22 December 2026**, and subsequent public browser smoke testing on **23 December 2026**.

| Check | Recorded result |
| --- | --- |
| Backend pytest suite | **44 passed** (SQLite, including deployment settings and bootstrap tests) |
| Frontend Node tests | **4 passed** |
| Django system checks | Passed |
| Migration consistency check | Passed; no outstanding schema changes detected |
| Vite production build | Passed |
| Local same-origin/HTTPS/static asset smoke checks | Passed |
| Live website and sample catalogue | Loaded: 15 restaurants, 600 dishes |
| Live public dish search and price filter | Passed: paneer returned 6 results; max ₹250 reduced results to 3 |
| Live guest cart persistence | Passed: a dish added to the cart remained after refresh |

Coverage includes login/refresh, role isolation, checkout totals, cart, status transitions, review restrictions, payment-validation logic, analytics and deployment initialization. The public smoke test did not create customer accounts or place orders.

The 48 automated tests were run locally, not against the live TiDB database. The live authenticated checkout, admin/owner workflow and actual Razorpay test transaction have not been independently end-to-end verified. The original local verification details and limitations are recorded in [VERIFICATION.md](VERIFICATION.md).

### Run tests yourself

From a configured local virtual environment, using only a local/test database:

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
.\.venv\Scripts\python.exe -m pytest -q
cd frontend
npm ci
npm test
npm run build
```

Alternatively, run backend pytest inside Docker with a MySQL user authorized to create/drop a dedicated test database. Never run tests against the live TiDB database.

The repository also includes [GitHub Actions CI](https://github.com/Vinod0301/tiffin-food-delivery/actions) with MySQL-backed backend tests, frontend tests/build and a Render image build. Consult the Actions page for actual CI run status; the local results above are not a claim that CI is passing.

## Scope and limitations

- This is a portfolio application, not a production food delivery business. Use fictional data and test payments only.
- JWTs are stored by the browser client; production hardening should include HttpOnly refresh cookies and an appropriate CSRF design, stronger abuse prevention, password recovery, email verification and further security testing.
- Razorpay is optional and test-mode only. No automated refunds or real financial settlements are implemented.
- Revenue reports show gross delivered order totals, including demo charges/discounts, not restaurant profit or verified bank settlements. The PDF is a demonstration receipt, not a statutory tax invoice.
- Sample dish photos depend on external Wikipedia image/summary responses when not explicitly supplied; images may fall back to placeholders. Verify image licensing and dietary labels before commercial use.
- No delivery partner module, realtime GPS, AI recommendations, microservices, Kubernetes or native mobile app.

## Author

**Vinod — Python/Django Developer Portfolio**

- GitHub: [@Vinod0301](https://github.com/Vinod0301)
- Project: [Tiffin Food Delivery](https://github.com/Vinod0301/tiffin-food-delivery)
- Live Demo: [tiffin-portfolio.onrender.com](https://tiffin-portfolio.onrender.com/)

