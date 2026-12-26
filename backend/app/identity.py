"""Cognito operations used for administrator-managed owner invitations."""

import os

import boto3
from botocore.exceptions import ClientError


def ensure_cognito_user(email: str) -> str:
    pool_id = os.environ.get("COGNITO_USER_POOL_ID")
    if not pool_id:
        raise RuntimeError("COGNITO_USER_POOL_ID is required to invite an owner")
    client = boto3.client("cognito-idp", region_name=os.getenv("AWS_REGION", "ap-south-1"))
    try:
        response = client.admin_create_user(
            UserPoolId=pool_id,
            Username=email,
            DesiredDeliveryMediums=["EMAIL"],
            UserAttributes=[{"Name": "email", "Value": email}, {"Name": "email_verified", "Value": "true"}],
        )
        attributes = response["User"].get("Attributes", [])
    except ClientError as error:
        if error.response.get("Error", {}).get("Code") != "UsernameExistsException":
            raise
        user = client.admin_get_user(UserPoolId=pool_id, Username=email)
        attributes = user.get("UserAttributes", [])
    subject = next((item["Value"] for item in attributes if item["Name"] == "sub"), None)
    if not subject:
        raise RuntimeError("Cognito user has no sub claim")
    return subject


