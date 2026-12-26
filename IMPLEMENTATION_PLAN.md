# Implementation Plan

The first release focuses on apartment admins managing apartment expenses, monthly maintenance charges, and payment status. Expense details stay at apartment level; generated charge records store one aggregate monthly amount per flat.

## Phase 1 — Local data foundation (complete)

- Use the `DataModel` sheet in `SampleDataModel.ods` as the sample input. The file has no `DataSheet` tab; it contains `DataModel` and `FutureEnhancements`.
- Create the initial multi-table DynamoDB schema and a local DynamoDB setup.
- Load the sample records and verify the essential apartment/month and flat-history queries.
- Review the schema and sample query results before proceeding.

**Acceptance:** tables can be created locally; apartments, flats/members, expenses, and monthly charges load; queries are tenant-scoped and return expected rows; a partial payment requires a reason and produces the right due/status.

## Phase 2 — Local dashboard and API foundation (complete)

Create a Python API and JavaScript React app using Tailwind and shadcn-style components. Show a selected month's expense totals, maintenance charges, collections, dues, and flat-wise payment status. Keep the API read-only and authentication out of this phase.

**Acceptance:** the dashboard loads data from DynamoDB Local on desktop/mobile layouts; health and dashboard APIs respond; invalid month values are rejected; frontend production build and Python checks pass.

## Phase 3 — Maintenance charge and payment editing (complete)

Allow a local admin to create and update one total charge per flat/month and record the cumulative amount received. Derive `PENDING`, `PARTIAL`, or `DONE`; require remarks for a partial payment; show monthly dues and past unpaid months. Preserve update metadata. Do not create per-expense/per-flat breakdown rows.

**Acceptance:** an admin can add a charge for an active flat/month, update the amount received, see the due and derived status refresh, and cannot save a partial payment without a reason or receive more than the charge amount.

## Phase 4 — Local apartment onboarding, switching, and flat/owner management (complete)

Create apartments with an initial flat/admin owner, list and switch among apartments, and add/edit flat records and current owner contact details, promote owners to admin, and deactivate flats. Keep authentication out of this local preview. User access controls and ownership transfers with balance reset remain future work.

**Acceptance:** admins can add/search/edit flats and current owner details; flat numbers are unique per apartment; roles are Owner or Admin; the last active admin cannot be removed; cancelled apartments stay read-only. API role authorization is deferred until Cognito is implemented.

## Phase 5 — Expense entry and automatic monthly charge assessment (complete)

Add apartment expenses with owner-funded or corpus funding. Owner-funded expenses recalculate one aggregate charge for each active flat in that month, preserve received payments, and round each flat's share independently to the nearest rupee with halves rounded up. Show any rounding difference. Corpus-funded expenses are excluded from owner charges.

**Acceptance:** creating an owner-funded expense refreshes monthly charges for all active flats; later expenses recompute the month total without counting previous expense shares twice; paid amounts remain intact; corpus-funded expenses do not change flat charges.

## Phase 6 — AWS authentication and deployment foundation (implemented; awaiting user deployment)

Use Cognito email/password sign-in with admin-provisioned users. Require API Gateway JWT validation and enforce apartment membership plus ADMIN-only writes in the API. Add single-region Terraform for API Gateway, Lambda, DynamoDB, Cognito, private S3, and CloudFront; bootstrap the S3 state bucket and GitHub OIDC deployment role separately. GitHub Actions verifies changes and deploys successful `main` builds. No AWS resources are created by local implementation work.

**Acceptance:** local development still works without sign-in; Lambda rejects requests without verified JWT claims; non-members and non-admin members are denied; authorized owners can see only their apartments; deployment package and static site deploy through GitHub OIDC after verification.

## Phase 7 — Reports and exports

Add month/year reports across expenses, charges, payment status, outstanding dues, and Excel export.

## Phase 8 — Corpus and lifecycle workflows

Add corpus opening balance and transactions, ownership changes with preserved history and an admin-entered balance reset, and cancelled/read-only apartment behavior.

## Phase 9 — Operational improvements

Add backups and recovery, deployment rollback guidance, monitoring, and a validated cost alert strategy based on actual account eligibility and usage. Keep operator-run apartment onboarding documented and restricted to authorized AWS credentials.
