# TODO

## Code organization

- [ ] Refactor backend logic into focused modules for API routes, request models, business rules, and data access.
- [ ] Break the frontend into focused components and feature modules; keep `App.jsx` responsible for page composition and shared state rather than every screen and form.
- [ ] Keep the refactor behavior-preserving and update tests alongside moved logic.

## Mobile experience

- [ ] Review every implemented screen and workflow at phone and tablet widths.
- [ ] Improve responsive navigation, forms, tables, spacing, and touch targets where needed.
- [ ] Verify key workflows on narrow screens, including apartment switching, adding expenses, updating charges, and managing flats and owners.

## AWS rollout

- [ ] Review the Terraform plan and bootstrap the state bucket and GitHub OIDC role in the chosen AWS account.
- [ ] Configure the `aws-deploy` GitHub environment and repository variables, then verify the first deployment from `main`.
- [ ] Provision the first apartment/admin and verify Cognito sign-in, membership isolation, and admin-only writes in AWS.
- [ ] Add billing alerts and review actual free-tier eligibility and usage after deployment.
