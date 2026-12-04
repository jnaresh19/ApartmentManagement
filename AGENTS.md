# Repository Guidelines

## Project Structure & Module Organization

This repository is in the planning stage. The root currently contains `spec.txt` (product and technical requirements), `user flows.txt` (workflow notes), and `queries.txt` (open questions). There are no application source, test, or asset directories yet. As implementation begins, keep the React/TypeScript client, Python API, and tests in clearly named directories, and update this guide to match the chosen layout.

## Build, Test, and Development Commands

No build, run, or test commands are configured yet. Do not assume commands such as `npm test` or `pytest` work until their project configuration is added. When introducing a component, document its setup and common commands in its README or here. The planned stack is React/TypeScript and Python; confirm the package manager, API framework, and local database workflow before documenting exact commands.

## Coding Style & Naming Conventions

Follow the established formatter and linter for each language once selected; avoid adding competing tools. Use descriptive names, keep modules focused, and apply consistent formatting within each component. Prefer TypeScript types for UI data and explicit request/response models in the API. Use clear, stable identifiers for apartment and flat records; do not use display names as database keys.

## Testing Guidelines

The product specification calls for unit tests and API verification, using Testcontainers where appropriate. No testing framework or coverage threshold has been selected. Add tests alongside the behavior they verify, use descriptive names that state the scenario, and cover charge allocation, whole-rupee rounding, partial payments, outstanding balances, permissions, and apartment data isolation as those features are implemented. Document the command to run each test suite when it becomes available.

## Commit & Pull Request Guidelines

There is no Git commit history yet, so no repository-specific commit convention can be inferred. Use short, imperative commit subjects (for example, `Add flat ownership model`) and keep each change focused. Pull requests should explain the behavior changed, list verification performed, link related planning or issue notes, and include screenshots for UI changes.

## Security & Configuration

Keep credentials and environment-specific settings out of source control; provide safe example configuration when needed. Enforce apartment-level authorization in the API, not only in the UI. Treat financial records and owner information as sensitive, and avoid logging secrets or unnecessary personal data.
