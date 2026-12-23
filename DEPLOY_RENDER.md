# Tiffin 4.2 — Free hosting on Render + TiDB Cloud

This guide starts with the Windows PowerShell commands, then shows how to publish your existing React/Django food ordering project on one Render web service. Local Docker Compose (MySQL 8.4, Nginx, React and Django) remains available. The cloud deployment uses a fresh, persistent **MySQL-compatible TiDB Cloud Starter database**, not the native MySQL server running on your laptop.

Architecture:

    GitHub -> Render (one free Docker web service)
                 HTTPS /            React + Vite bundle
                 HTTPS /api/...     Django REST API + JWT
                 HTTPS /owner/      React owner login
                 HTTPS /admin/      Restricted Django admin
                          |
                          | TLS, verified certificate/hostname
                          v
                    TiDB Cloud Starter (MySQL-compatible)

The React admin panel is accessed through the main site using your admin account. No delivery partner panel is added. The old /owner-admin/ returns 404.

## 1. Install Git and extract this package

Install Git for Windows from https://git-scm.com/download/win if needed. Extract the ZIP into a new directory, so your existing local project and database are not overwritten. Open PowerShell **inside the extracted foodapp folder**, which contains render.yaml, Dockerfile.render and manage.py.

    git --version
    Get-ChildItem -Force

Do not copy your existing .env or db.sqlite3 into this new directory. The ZIP includes environment examples, not actual credentials. The cloud build does not need Docker Desktop on your laptop; Render builds its own container. GitHub is just the source-code host.

## 2. Push the code to GitHub

1. Sign in to https://github.com and create a new repository named `tiffin-food-delivery`.
2. Choose Public for a portfolio (or Private if you prefer). Do not initialize a README, .gitignore or license when creating the repository.
3. In PowerShell:

    git init
    git branch -M main
    git add .
    git status --short

Inspect staged files: no real .env, database, password file, node_modules or compiled dist should appear. The .env.example and .env.render.example placeholder files are intentionally included.

    git commit -m "Prepare Tiffin for Render and TiDB Cloud"
    git remote add origin https://github.com/YOUR_USERNAME/tiffin-food-delivery.git
    git push -u origin main

Replace YOUR_USERNAME with your exact GitHub username. Git may open a browser for login. If it asks for commit identity, set it with your own name and GitHub-verified or GitHub no-reply email:

    git config --global user.name "Your Name"
    git config --global user.email "your-github-email@example.com"

Repeat the commit if it previously failed. Never use your GitHub account password as a Git command-line token. If you already have a repo, use its existing origin and branch instead; do not force-push over existing history. To update a cloned repo, copy the new source files into the clone, review the diff, then commit and push.

Verify GitHub displays **render.yaml at the repository root**, not nested inside another foodapp folder.

## 3. Create your free TiDB database

1. Open https://tidbcloud.com/ and sign in.
2. Create a **Starter** instance, MySQL-compatible (not PostgreSQL-compatible, Essential or Dedicated).
3. Select a free eligible region close to Singapore if available, and name it `tiffin-db`.
4. Leave the monthly spending limit at **0**; do not configure paid usage, upgrades or a payment method for extra capacity. Review the confirmation page before creating the instance.
5. When available, open the instance, click **Connect**, choose the public endpoint and generate a password for the MySQL user. Save the password privately (never in GitHub or chat).
6. Record the displayed host, port (normally 4000), full username (often a prefixed name such as `abcd123.root`), and password. No `https://` or port suffix in the host field.
7. For a fresh instance, select the built-in empty `test` database (or use SQL Editor to run `CREATE DATABASE tiffin CHARACTER SET utf8mb4;` and use `tiffin` instead). Do not import TiDB's demo dataset. Django creates its own tables.

Use TLS. The included configuration uses the Debian trusted CA bundle and `ssl_mode=VERIFY_IDENTITY` with PingCAP's Django backend. Do not disable verification. Use a dedicated database and, when supported, a database user with access only to that database and migration permissions; the generated prefixed root user is sufficient for initial setup but has broader privileges.

If TiDB requires an IP allowlist, the service must allow the selected Render region's outbound CIDR ranges. See https://render.com/docs/outbound-ip-addresses and, after the service exists, Render > service > Connect > Outbound. If the first build is blocked, update the database allowlist and retry deployment. Prefer restricting the allowlist after configuring the connection; Render's default ranges are shared. Don't pay for dedicated Render IPs for this demo.

Official TiDB guide: https://docs.pingcap.com/tidbcloud/tidb-cloud-quickstart/?plan=starter

## 4. Create private application secrets

On your Windows PC (if Python is installed), generate a secret key:

    py -c "import secrets; print(secrets.token_urlsafe(64))"

Or use a password manager to create a high-entropy random key of at least 50 characters. Generate **two different strong private passwords**, at least 12 characters, one for the application admin and one for owner1. Do not use the original local demo password. These accounts grant privileges; don't publish their passwords on GitHub or a public resume.

## 5. Deploy the Render Blueprint

1. Sign in to https://dashboard.render.com/ with GitHub.
2. Select New > Blueprint. Authorize the GitHub repository in Render's GitHub integration if required, then select the repo.
3. Choose branch `main`; Blueprint Path is `render.yaml`. Give the Blueprint a name (for example, Tiffin).
4. The included blueprint creates **exactly one Web Service on the Free plan** in Singapore. No Render database, persistent disk or paid resource. Review the plan and decline any paid upgrade; availability/card verification requirements may vary.
5. Enter the values requested by Render:

| Variable | Value |
| --- | --- |
| SECRET_KEY | The long random key from step 4 |
| MYSQL_DB | test (or your new database name) |
| MYSQL_HOST | Public TiDB gateway hostname |
| MYSQL_USER | Full TiDB user, including its prefix |
| MYSQL_PASSWORD | The database password from TiDB |
| BOOTSTRAP_ADMIN_PASSWORD | Unique private admin password |
| BOOTSTRAP_OWNER_PASSWORD | Different private owner1 password |

The Blueprint already sets MYSQL_PORT=4000, DEBUG=0 and TIFFIN_RENDER=1. If the TiDB connection dialog specifies a different port, update MYSQL_PORT. Render supplies the PORT and RENDER_EXTERNAL_HOSTNAME system variables; the app uses these automatically for its listener, allowed host and CSRF origin. Do not add localhost-only URLs, CORS wildcard, or set DEBUG=1.

6. Click Deploy Blueprint (the dashboard label may vary). Open the service's Events/Logs. The Docker build compiles React with Vite, installs Django + mysqlclient + django-tidb, and starts the app. At startup it runs migrations, seeds the 15 restaurants and 600 dishes, creates admin and enables owner1 with private credentials on a fresh database, collects admin static files and starts Gunicorn.
7. Wait for the service to report Live. The first deployment can take several minutes. If you see a deploy error, review the first actual error in the logs; see troubleshooting below.

Official Render instructions: https://render.com/docs/infrastructure-as-code#setup

### Manual Web Service alternative

If Blueprint creation is unavailable, choose New > Web Service (not Static Site), select the same repo and branch, Runtime Docker, Free instance, Singapore region (if available), Root Directory blank, Dockerfile Path `./Dockerfile.render`, Docker Build Context `.`, Health Check Path `/api/health`, no custom Docker Command. Enter all seven secrets above plus TIFFIN_RENDER=1, DEBUG=0 and MYSQL_PORT=4000. Deploy. Do not create a second service if you already created one via Blueprint.

## 6. Get your live URL and verify all panels

Render shows the **actual** assigned `https://...onrender.com` hostname in the service dashboard. Copy it. The anticipated service name is tiffin-portfolio but availability may change the hostname; don't put a guessed URL on your resume.

Open your actual URL in an incognito/private browser. Test:

- /api/health should return {"status": "ok"} once startup succeeded.
- / should load React styles and show the 15 sample restaurants. Search dishes, filter prices and toggle dark/light theme.
- Create a new customer with fictional details, add food to the cart, refresh, and confirm login and cart persist.
- Use fictional checkout details and COD to place a demonstration order. Never use a real address, phone number, payment or delivery instruction.
- Use /owner/ and login as owner1 with its private password; manage the first restaurant, update the test order through the state machine, check revenue and reviews. Make the customer order from owner1's restaurant (Punjabi Rasoi).
- Log out and login from / as admin with its private password. Check analytics, coupons, restaurant approval and account management. Create a coupon, then apply it at customer checkout.
- Open /admin/ as admin; verify it shows Django's technical admin with styles. Verify a non-admin cannot access it. /owner-admin/ must return 404.
- Refresh and reopen the site after a Render restart, verify the same database data exists and your new accounts and passwords still work.

To verify the seed independently, open TiDB SQL Editor, select the database, and run:

    SELECT COUNT(*) FROM food_restaurant;
    SELECT COUNT(*) FROM food_dish;

On the untouched fresh database, these counts should be 15 and 600.

Only after successful verification, remove BOOTSTRAP_ADMIN_PASSWORD and BOOTSTRAP_OWNER_PASSWORD from the Render environment if desired. Existing hashed database passwords are unchanged on restarts. If you delete the cloud DB and deploy from scratch, restore new private bootstrap passwords before starting again. Never expose admin credentials publicly; share a customer registration link and privately demonstrate privileged panels to interviewers.

### Optional Razorpay test mode

COD works without Razorpay keys. If you have a Razorpay test account, add RAZORPAY_KEY_ID (starts with rzp_test_) and RAZORPAY_KEY_SECRET in Render Environment and redeploy. No live keys, real cards or real charges. Verify test checkout end to end separately. Existing invoice PDFs and analytics are sample/demo functionality only.

## 7. Update the live site

From your local Git clone after changes:

    git add .
    git commit -m "Improve Tiffin"
    git push

Render normally auto-deploys the linked branch (check the auto-deploy setting). The database is external and remains independent of container rebuilds. Existing local data is NOT automatically uploaded. Export/import only if needed and only fictional data; back up the TiDB database before schema changes. Never point pytest at the live database.

## 8. Common errors

| Problem | What to check |
| --- | --- |
| No render.yaml found | Push the contents of foodapp so render.yaml is at repo root. |
| Missing TiDB environment variables | Fill the names exactly as above. |
| Access denied / authentication failed | Copy the full TiDB prefixed username and generated password. |
| Connection timed out | Public endpoint, correct region/port, IP allowlist, instance status and quota. |
| TLS certificate / hostname error | Use the exact official host and system CA; never turn verification off. |
| SECRET_KEY error | Generate a strong random string at least 50 characters. |
| Bootstrap password error | Both unique strong private passwords, at least 12 characters, not the old demo password. |
| DisallowedHost / Bad Request (400) | Check Render's provided RENDER_EXTERNAL_HOSTNAME and use the assigned HTTPS URL. For custom domains, set ALLOWED_HOSTS and CSRF_TRUSTED_ORIGINS to the exact host and HTTPS origin. |
| Build missing frontend | Use Dockerfile.render rather than the local Dockerfile; ensure correct repository root. |
| MySQL migration error | Save the earliest error from Render logs, not the entire log with any credentials. TiDB compatibility must be validated on the actual instance. |
| Service waking up | Give a free Render instance time to restart after idle. |
| Database quota limit | Wait for the quota reset; don't enable paid usage if you want zero cost. |
| App unavailable after new release | Check deploy events and use a corrected commit; don't delete data to troubleshoot. |

## 9. Keep it free and suitable for a resume

As checked in December 2026:
- Render Free has 750 instance hours per workspace/month, shared with any other free services. Free services sleep after about 15 minutes without traffic and can take about a minute to start. Free web-service storage is ephemeral; TiDB stores persistent data.
- Render also meters bandwidth and build minutes. Check Billing/Usage and remain within included allowances; do not enable paid overages or paid resources. Free services are not production-grade.
- TiDB Starter free MySQL-compatible instances have free usage quotas. Keep spending limit at zero and monitor usage. Over-quota connections may be denied until the next reset.
- The demo is public; do not store genuine customer data, credentials in source, or real payments. JWT local storage is a known portfolio-project limitation; production hardening (HttpOnly refresh cookies, email verification, observability, stronger abuse prevention) is outside this deployment.

Sources:
- https://render.com/docs/free
- https://render.com/docs/web-services
- https://render.com/docs/blueprint-spec
- https://docs.pingcap.com/tidbcloud/manage-serverless-spend-limit/
- https://docs.pingcap.com/tidbcloud/serverless-limitations/
- https://docs.pingcap.com/developer/dev-guide-sample-application-python-django/
- https://docs.pingcap.com/tidbcloud/secure-connections-to-serverless-clusters/

When your actual URL works, add it and your GitHub URL to the README and resume. A suitable description: "Built a full-stack food ordering platform with Django REST Framework, React, JWT role permissions, persistent shopping cart, server-calculated checkout, restaurant/admin analytics, test-mode payment integration, and Docker-based cloud deployment." Only add "deployed" after you have confirmed it is live.
