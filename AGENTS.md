# Repository Guidelines

## Project Structure & Module Organization

The repository is being built in phases. Planning documents and `SampleDataModel.ods` are in the root. The local data-model prototype is in `data_model/`, its schema notes and dependencies are in `data-model/`, the API is in `backend/`, the React app is in `frontend/`, local DynamoDB Compose configuration is in `infra/local/`, and checks are in `tests/` and `backend/tests/`.

## Build, Test, and Development Commands

Start DynamoDB Local with `docker compose -f infra/local/docker-compose.yml up -d`. Install data-model and API dependencies from `data-model/requirements.txt` and `backend/requirements.txt`. Create tables and load sample data with `python -m data_model.create_tables` and `python -m data_model.load_sample`; start the API with `python -m backend.app`. In `frontend/`, run `npm install` and `npm run dev`. Run checks with `python -m pytest -q` and build the web app with `cd frontend && npm run build`. Data-model scripts use the local endpoint only.

## Coding Style & Naming Conventions

Use JavaScript (not TypeScript) for the planned React UI and Python for the API and data tooling. Use descriptive names, keep modules focused, and apply consistent formatting. Use stable apartment, flat, and user IDs; never use display names as database keys. Money in the prototype is stored as integer rupees, not floating-point values.

## Testing Guidelines

Use pytest for Python checks (`python -m pytest -q`) and `npm run build` for the web app. Cover payment-state rules, partial-payment remarks, spreadsheet import, API behavior, permissions, and apartment data isolation as relevant features are added. Use Testcontainers where practical; DynamoDB Local currently runs through Docker Compose. Document new test commands when adding a suite.

## Commit & Pull Request Guidelines

There is no Git commit history yet, so no repository-specific commit convention can be inferred. Use short, imperative commit subjects (for example, `Add flat ownership model`) and keep each change focused. Pull requests should explain the behavior changed, list verification performed, link related planning or issue notes, and include screenshots for UI changes.

## Security & Configuration

Keep credentials and environment-specific settings out of source control; provide safe example configuration when needed. Enforce apartment-level authorization in the API, not only in the UI. Treat financial records and owner information as sensitive, and avoid logging secrets or unnecessary personal data.

##AWS Guidelines

No operation on AWS should be performed without informing user. This is to avoid costly mistakes like creating ec2 instances , dynamodb etc and leaving it running .
