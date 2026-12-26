# Local DynamoDB Data Model — Phase 1

This is a deliberately small, multi-table model based on `SampleDataModel.ods` → `DataModel`. `FutureEnhancements` describes per-expense/per-flat charge detail and is excluded from the first release.

## Tables

| Table | Primary key | Purpose |
|---|---|---|
| `Apartments` | `apartmentId` | Apartment name and active/cancelled status |
| `Members` | `apartmentId` + `userId` | Apartment member, owner/flat link, and `ADMIN` or `OWNER` role; GSI1 by `userId` for sign-in membership lookup |
| `Flats` | `apartmentId` + `flatId` | Flat number, current owner, and active status |
| `Expenses` | `apartmentId` + `expenseKey` | Expense category, date, amount, funding source, and notes |
| `MaintenanceCharges` | `apartmentId` + `chargeKey` | One row per flat/month; GSI1 by apartment and flat for history |

`chargeKey` is `<YYYY-MM>#<flatId>`, enabling a month query with a sort-key prefix. Money is stored as integer rupees. Owner-funded expenses in a month are summed and split equally across active flats; each share is independently rounded to the nearest rupee, with halves rounded up. The aggregate rounding difference is exposed in the dashboard. Corpus-funded expenses are recorded but excluded from flat charges.

Each charge stores `maintenanceCharge`, cumulative `amountReceived`, `due`, `paymentStatus`, `remarks`, `ownerId`/`ownerName` snapshots, and `lastUpdated`/`lastUpdatedBy`. Expense-generated charges also store `chargeSource`, `expenseAssessment`, and `manualBaseCharge` so additional expenses can recalculate the monthly assessment without counting prior expense shares twice. Status is derived: received is zero → `PENDING`; received is between zero and charge → `PARTIAL`; received equals charge → `DONE`. Amounts below zero or above the charge are rejected. `PARTIAL` requires non-blank remarks. A zero-payment pending row does not require remarks.

Owner name snapshots preserve who was responsible for old months when the flat's current owner changes. A monthly charge is the source of truth for that month; old dues are not silently carried into a new month's charge amount.

## Local setup and scripts

Run DynamoDB Local with `docker compose -f infra/local/docker-compose.yml up -d`. This prototype uses in-memory storage; recreate the tables and reload the sample after restarting the container. Install Python requirements from `data-model/requirements.txt`, then run:

```bash
python -m data_model.create_tables
python -m data_model.load_sample
python -m data_model.query_reference_data --apartments
python -m data_model.query_reference_data --apartment-id 1
python -m data_model.query_month --apartment-id 1 --month 2026-01
python -m data_model.query_flat_history --apartment-id 3 --flat-id 30
```

The loader reads the sample ODS locally. Scripts target the local endpoint by default and do not contact AWS.

The sample sheet has one expense row (`ExpenseId` 10, Watchman Salary, apartment 1) dated `1-1-2026`, although the surrounding rows appear to describe February 2026. The loader preserves the sheet value as supplied; review that row before treating the fixture as accounting data.

## Queries to validate

1. List apartments.
2. List flats and members for one apartment.
3. List expenses for an apartment/month.
4. List maintenance charges/status for an apartment/month.
5. Read a flat's charge history across months through GSI1.
6. Confirm an apartment query never returns another apartment's records.

Partial-payment update rules are covered by the Python domain tests. DynamoDB Local is for data/query development; deployment behavior and AWS permissions must be checked separately before release.
