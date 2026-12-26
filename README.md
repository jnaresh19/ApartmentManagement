# Apartment Management

This repository contains a local React dashboard and Python API backed by DynamoDB Local, plus a single-region AWS deployment stack. Local development intentionally skips sign-in; the AWS API requires Cognito JWTs and checks apartment membership and admin permissions server-side.

## Local development

### Start the full local app

On Linux/macOS or WSL/Git Bash, from the repository root run:

```bash
bash scripts/dev.sh
```

The script creates `.venv` if needed, installs missing Python/Node dependencies, starts DynamoDB Local, creates the tables, and loads the sample spreadsheet only when the apartment table is empty. It then starts the API and React app; open `http://127.0.0.1:5173`. Press `Ctrl+C` to stop the API and web app. DynamoDB Local stays running.

The current DynamoDB Local setup uses in-memory storage. After a machine restart, custom local database changes are lost; the startup script reloads the sample data when it finds an empty database. Use the manual setup sections below if you prefer to start each service separately.

### Create and activate a Python virtual environment

From the repository root, create the environment once:

```bash
python3 -m venv .venv
```

On Windows, use:

```powershell
py -m venv .venv
```

Activate it before running Python commands.

**Linux/macOS (bash or zsh):**

```bash
source .venv/bin/activate
```

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

With the environment active, install the data-model and API dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -r data-model/requirements.txt -r backend/requirements.txt
```

Use `deactivate` to leave the environment. Activate it again in each new terminal before running Python commands.

### Start the local database

```bash
docker compose -f infra/local/docker-compose.yml up -d
python -m data_model.create_tables
python -m data_model.load_sample
```

DynamoDB Local uses in-memory storage in this phase; recreate and reload the tables after restarting its container.

### Start the API

```bash
python -m backend.app
```

The API listens on `http://127.0.0.1:8001`. Health check: `/api/health`.
The apartment directory is `GET /api/apartments`; the UI uses it to switch between apartments. Create an apartment with `POST /api/apartments`, providing its name and first flat’s owner contact details. The first flat’s owner becomes an admin. Dashboard requests use `GET /api/apartments/{apartmentId}/dashboard?month=2026-01`. Local charge updates use `PUT /api/apartments/{apartmentId}/charges/{YYYY-MM}/{flatId}` with `maintenanceCharge`, `amountReceived`, and optional `remarks` in the JSON body. All write routes are unauthenticated for local development only.

Flat/owner records are listed at `GET /api/apartments/{apartmentId}/flats`, created with `POST` to the same route, and updated with `PUT /api/apartments/{apartmentId}/flats/{flatId}`. Flat numbers and owner emails must be unique within the apartment; role values are `OWNER` or `ADMIN`. The last active admin cannot be demoted or deactivated. Flat and owner writes are also unauthenticated local-only routes.

Create an expense with `POST /api/apartments/{apartmentId}/expenses`, providing `category`, `expenseDate` (`YYYY-MM-DD`), integer `amount`, `fundingSource` (`OWNER_FUNDED` or `CORPUS`), and optional `notes`. Owner-funded expenses recalculate the existing monthly charge row for each active flat; they replace the assessment rather than adding to the previous amount. Each equal share rounds independently to whole rupees, with halves rounded up. Received amounts are preserved. Corpus-funded expenses do not change owner charges. To repair/rebuild a month's charges from its expense register, use `POST /api/apartments/{apartmentId}/expenses/recalculate/{YYYY-MM}` or the Expenses screen's **Recalculate charges** action. The UI shows the rounding difference.

### Start the web app

```bash
cd frontend
npm install
npm run dev
```

Open the URL printed by Vite (normally `http://127.0.0.1:5173`). The app selects apartment `1` when present, otherwise the first apartment returned by the API. Use the apartment picker to change apartment; the selected month is preserved.

## AWS deployment

The AWS deployment is a single `ap-south-1` stack: Cognito username/password sign-in, an API Gateway HTTP API and Lambda, five DynamoDB tables, and a private S3 frontend served by CloudFront. There is no public self-signup or sample-data import in AWS. Terraform state and GitHub OIDC setup are bootstrapped once, then successful `main` builds run the deployment workflow. Read [the deployment runbook](infra/README.md) before creating AWS resources; no AWS environment has been deployed from this repository yet.

The intended low-traffic configuration avoids EC2, NAT gateways, provisioned Lambda concurrency, SMS, and DynamoDB on-demand mode. Free-tier eligibility and service charges vary by account and usage, so this configuration cannot guarantee a zero bill. DynamoDB is provisioned at one read and one write capacity unit per table and index; bursts can throttle. Enable cost alerts in the AWS account before deploying.

### Checks

```bash
python -m pytest -q
cd frontend && npm run build
```

The GitHub Actions verification workflow also validates Terraform and builds the web application. Local app and data-model development commands continue to use DynamoDB Local only.
