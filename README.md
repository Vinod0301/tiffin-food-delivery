# Tiffin – Food Delivery Web Application

Tiffin is a full-stack food delivery project built with Python, Django REST Framework and React. Customers can order food, restaurant owners can manage their restaurants and orders, and admins can manage the platform.

**[Live Demo](https://tiffin-portfolio.onrender.com/) | [GitHub](https://github.com/Vinod0301/tiffin-food-delivery)**

> This is a portfolio demo. No real food deliveries or charges are made. Please use fictional customer details.

## Features

### Customer
- Register and log in with JWT authentication.
- Browse 15 restaurants and 600 sample dishes.
- Search dishes and filter by food type, price and rating.
- Save cart items and multiple delivery addresses.
- Apply coupons and order using COD or optional Razorpay test payments.
- Track orders, cancel eligible orders, reorder, download receipts and leave reviews.
- Switch between dark and light themes.

### Restaurant Owner
- Manage menu items, prices, availability and opening hours.
- Manage orders and update order status.
- View daily, weekly, monthly and all-time delivered-order revenue.
- View customer reviews.

### Admin
- Manage users, restaurants, restaurant approvals and coupons.
- View platform analytics and restaurant-wise revenue.
- Download CSV sales reports.

## Tech Stack

| Part | Technology |
| --- | --- |
| Frontend | React, Vite, JavaScript, CSS |
| Backend | Python, Django, Django REST Framework |
| Database | MySQL locally, TiDB Cloud online |
| Authentication | JWT |
| Payment | Razorpay (test mode) |
| Testing | Pytest, Node.js test runner |
| Deployment | Docker, Render, GitHub Actions configuration |

## Architecture

```mermaid
flowchart LR
    A[User] --> B[React Frontend]
    B --> C[Django REST API]
    C --> D[(MySQL / TiDB Cloud)]
    C --> E[Razorpay Test API]
```

React handles the user interface. Django validates requests, manages users and orders, and calculates order totals. MySQL stores data locally and TiDB Cloud stores the live deployment's data. The live website runs in one Docker web service on Render.

## Project Structure

```text
tiffin-food-delivery/
├── frontend/          # React frontend
├── config/            # Django configuration and API routes
├── food/              # Models, APIs, business logic and tests
├── deploy/            # Deployment scripts
├── compose.yaml       # Local Docker setup
├── Dockerfile.render  # Cloud Docker setup
├── render.yaml        # Render deployment configuration
├── README.md
├── DEPLOY_RENDER.md
└── VERIFICATION.md
```

## Run Locally

Install Git and Docker Desktop, start Docker, and run these commands in Windows PowerShell:

```powershell
git clone https://github.com/Vinod0301/tiffin-food-delivery.git
cd tiffin-food-delivery
Copy-Item .env.example .env
docker compose up --build -d
docker compose exec backend python manage.py seed
```

If you already have a local `.env`, keep it instead of overwriting it. The seed command loads demo data into a fresh local database.

Open **[http://localhost:8080](http://localhost:8080/)**.

| Panel | Path |
| --- | --- |
| Customer | `/` |
| Restaurant owner | `/owner/` |
| React admin | `/` (log in as admin) |
| Restricted Django admin | `/admin/` |

Local seeded accounts use the development password configured in `.env`. Never use these passwords on a public website.

To stop the project:

```powershell
docker compose down
```

## Main API Endpoints

All paths below start with `/api`. Protected endpoints require a JWT access token.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/auth/register` | Register a customer |
| POST | `/auth/login` | Log in |
| POST | `/auth/refresh` | Refresh the access token |
| GET | `/restaurants` | List restaurants |
| GET | `/dishes` | Search and filter dishes |
| GET, PUT | `/cart` | View and update cart |
| POST | `/checkout/quote` | Calculate order total |
| GET, POST | `/orders` | View or create orders |
| PATCH | `/orders/{id}` | Update order status (owner/admin) |
| GET | `/admin/analytics` | View admin analytics |

Example: [Search paneer dishes on the live API](https://tiffin-portfolio.onrender.com/api/dishes?q=paneer&max_price=250).

## Testing

| Check | Recorded result |
| --- | --- |
| Backend pytest tests (local SQLite) | 44 passed |
| Frontend tests | 4 passed |
| React production build | Passed |
| Django system and migration checks | Passed |
| Live catalogue, search and price filtering | Verified |
| Live guest cart after page refresh | Verified |

Backend and frontend suite results were recorded on 22 December 2026. Public website checks were performed on 23 December 2026. Live payments and authenticated end-to-end order, owner and admin workflows were not independently verified. See [VERIFICATION.md](VERIFICATION.md) for details.

## Deployment

The website is deployed on **Render** using Docker, with a **TiDB Cloud** MySQL-compatible database. The deployment runs database migrations and initializes sample data.

Read the [deployment guide](DEPLOY_RENDER.md) for setup and environment variables. Keep database credentials and secrets out of GitHub.

## Limitations

This project is designed for learning and portfolio demonstration, not a production delivery business. Payments are test-mode only, delivery tracking is simulated through order statuses, and real-time GPS and delivery partner modules are not included. Free hosting may take time to wake up.

## Author

**Vinod** – Python / Django Developer Portfolio

- [GitHub Profile](https://github.com/Vinod0301)
- [Live Project](https://tiffin-portfolio.onrender.com/)
