"""Operator-only provisioning of an apartment and its initial Cognito admin.

Run only with deliberate AWS credentials and after configuring the deployed table prefix.
"""

import argparse
import os

from backend.app.identity import ensure_cognito_user
from backend.app.repository import create_apartment


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True)
    parser.add_argument("--flat-number", required=True)
    parser.add_argument("--owner-name", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--phone", required=True)
    args = parser.parse_args()
    if os.getenv("APP_ENV") != "aws":
        raise SystemExit("Set APP_ENV=aws explicitly to provision an apartment in AWS.")
    if os.getenv("DYNAMODB_ENDPOINT_URL"):
        raise SystemExit("Refusing to provision with DYNAMODB_ENDPOINT_URL set; unset it to target AWS.")
    if os.getenv("DYNAMODB_TABLE_PREFIX", "apm") != "apm":
        raise SystemExit("Set DYNAMODB_TABLE_PREFIX=apm to target the Terraform-created tables.")
    user_id = ensure_cognito_user(args.email.strip().lower())
    result = create_apartment(
        args.name.strip(), args.flat_number.strip(), args.owner_name.strip(),
        args.email.strip().lower(), args.phone.strip(), created_by="operator",
        first_admin_user_id=user_id,
    )
    print(f"Created apartment {result['apartment']['apartmentId']} with first admin invitation for {args.email}.")


if __name__ == "__main__":
    main()
