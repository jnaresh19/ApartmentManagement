# AWS deployment runbook

This stack targets one AWS region (`ap-south-2`). API Gateway, Lambda, Cognito, and DynamoDB are regional managed services; AWS controls their availability zones. CloudFront is global and supplies the site hostname. No EC2, VPC, NAT gateway, custom domain, multi-region replication, sample import, or public apartment signup is configured.

## 1. Bootstrap Terraform state and GitHub OIDC

Use an AWS CLI profile with permission to create the bootstrap S3 bucket, IAM OIDC provider, and deployment role. Run these commands from the repository root, replacing the GitHub owner and repository:

```bash
cd infra/bootstrap
terraform init
terraform apply \
  -var='aws_region=ap-south-2' \
  -var='github_owner=YOUR_GITHUB_OWNER' \
  -var='github_repository=YOUR_REPOSITORY' \
  -var='github_owner_id=YOUR_GITHUB_OWNER_ID' \
  -var='github_repository_id=YOUR_GITHUB_REPOSITORY_ID'
```

Record the `state_bucket` and `github_deploy_role_arn` outputs. The bucket name includes the AWS account ID and region; if that globally unique name is already taken, set a different `state_bucket_prefix`. The bucket is encrypted, versioned, private, and rejects non-TLS requests. Terraform uses S3 native state locking (`use_lockfile`), requiring Terraform 1.10 or newer.

If the account already has the GitHub Actions OIDC provider, Terraform cannot create a duplicate. Import that provider into this bootstrap state before applying:

```bash
terraform import aws_iam_openid_connect_provider.github \
  arn:aws:iam::YOUR_ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com
```

## 2. Configure GitHub

Create a GitHub Actions environment named `aws-deploy`, restricted to the `main` branch. Add required reviewers if you want a person to approve each AWS deployment. Add these **repository variables** (not long-lived AWS keys):

| Variable | Value |
| --- | --- |
| `AWS_REGION` | `ap-south-2` |
| `TF_STATE_BUCKET` | Bootstrap output `state_bucket` |
| `AWS_DEPLOY_ROLE_ARN` | Bootstrap output `github_deploy_role_arn` |

The IAM trust policy allows the immutable GitHub OIDC subject for this repository's `aws-deploy` environment. Supply the owner and repository IDs shown in the OIDC token claims (`repository_owner_id` and `repository_id`; the observed values here are `9656018` and `1483819249`). The deploy job runs only after the `Verify` workflow succeeds for `main`; it packages Lambda, applies Terraform, builds the frontend with the created Cognito/API settings, uploads the site, and invalidates CloudFront. The deploy role is limited to the app's AWS service families and region, plus IAM roles/policies needed by Terraform. Review that policy against your account's own security requirements before bootstrap.

## 3. Deploy

Push or merge a change to `main`. After verification passes (and any configured environment review is approved), the deployment workflow creates or updates the stack. The workflow summary displays the CloudFront URL and Cognito pool details. The app database starts empty; the ODS sample data is never uploaded.

The API checks Cognito JWTs at API Gateway, then checks `Members` for the JWT `sub` and requested apartment. Only active `ADMIN` members may write. Owner invitations made from the app create Cognito users and email a temporary password; administrators can promote owners to admin.

## 4. Provision the first apartment

Apartment onboarding is operator-run. After the first deployment, use the CloudFront URL and Cognito pool ID from the workflow summary. From the repository root, activate the project virtual environment and set AWS credentials with permission to create Cognito users and write the app's DynamoDB tables:

```bash
export AWS_PROFILE=YOUR_AWS_PROFILE
export AWS_REGION=ap-south-2
export APP_ENV=aws
export DYNAMODB_TABLE_PREFIX=apm
export COGNITO_USER_POOL_ID=POOL_ID_FROM_DEPLOYMENT_SUMMARY
python -m scripts.provision_apartment \
  --name 'Cedar Court' \
  --flat-number 'A-01' \
  --owner-name 'Initial Admin' \
  --email 'admin@example.com' \
  --phone '9876543210'
```

This creates the apartment, its first flat, and an ADMIN member linked to Cognito; Cognito sends the first admin an invitation. Do not set `DYNAMODB_ENDPOINT_URL` for this command. The script requires `APP_ENV=aws` to prevent accidental use of the local database defaults. Additional flats and owners are managed from the app.

## Free-tier and cost expectations

The five base tables and two GSIs are provisioned at one read and one write unit each (seven total read/write units), below the commonly listed 25-unit DynamoDB free allowance. This intentionally limits bursts and may throttle. Lambda has no provisioned concurrency; logs retain seven days; DynamoDB point-in-time recovery is off by default; CloudFront uses its default hostname and `PriceClass_100`.

This is a low-cost target, not a zero-cost guarantee. Free-tier offers depend on account age and eligibility; storage, data transfer, email delivery, CloudFront usage, logs, and other account activity can incur charges. API Gateway and Lambda free usage differs by account and offer. Set AWS Budgets or billing alerts in the account; these alert on spending but do not impose a hard spending cap. Review current [AWS pricing](https://aws.amazon.com/pricing/) and [Free Tier terms](https://aws.amazon.com/free/) before applying.

## Change and teardown notes

Review `terraform plan` and the GitHub workflow diff before merging infrastructure changes. Do not manually edit Terraform-managed resources. Deleting the stack is not automated; first preserve required records and state, then plan resource deletion deliberately. The bootstrap state bucket is separate and should be retained until the application stack is fully removed.
