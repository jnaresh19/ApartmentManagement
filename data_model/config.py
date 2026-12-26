import os

import boto3


def dynamodb_resource():
    """Return a DynamoDB resource configured for local development by default."""
    return boto3.resource(
        "dynamodb",
        region_name=os.getenv("AWS_REGION", "ap-south-1"),
        endpoint_url="http://localhost:8000",
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "local"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "local"),
    )


def table_name(entity: str) -> str:
    prefix = os.getenv("DYNAMODB_TABLE_PREFIX", "apm-local")
    return f"{prefix}-{entity}"
