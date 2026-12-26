from botocore.exceptions import ClientError

from data_model.config import dynamodb_resource, table_name


TABLES = [
    {
        "name": "Apartments",
        "key_schema": [{"AttributeName": "apartmentId", "KeyType": "HASH"}],
        "attributes": [{"AttributeName": "apartmentId", "AttributeType": "S"}],
    },
    {
        "name": "Members",
        "key_schema": [
            {"AttributeName": "apartmentId", "KeyType": "HASH"},
            {"AttributeName": "userId", "KeyType": "RANGE"},
        ],
        "attributes": [
            {"AttributeName": "apartmentId", "AttributeType": "S"},
            {"AttributeName": "userId", "AttributeType": "S"},
            {"AttributeName": "GSI1PK", "AttributeType": "S"},
            {"AttributeName": "GSI1SK", "AttributeType": "S"},
        ],
        "indexes": [
            {
                "IndexName": "GSI1",
                "KeySchema": [
                    {"AttributeName": "GSI1PK", "KeyType": "HASH"},
                    {"AttributeName": "GSI1SK", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
    },
    {
        "name": "Flats",
        "key_schema": [
            {"AttributeName": "apartmentId", "KeyType": "HASH"},
            {"AttributeName": "flatId", "KeyType": "RANGE"},
        ],
        "attributes": [
            {"AttributeName": "apartmentId", "AttributeType": "S"},
            {"AttributeName": "flatId", "AttributeType": "S"},
        ],
    },
    {
        "name": "Expenses",
        "key_schema": [
            {"AttributeName": "apartmentId", "KeyType": "HASH"},
            {"AttributeName": "expenseKey", "KeyType": "RANGE"},
        ],
        "attributes": [
            {"AttributeName": "apartmentId", "AttributeType": "S"},
            {"AttributeName": "expenseKey", "AttributeType": "S"},
        ],
    },
    {
        "name": "MaintenanceCharges",
        "key_schema": [
            {"AttributeName": "apartmentId", "KeyType": "HASH"},
            {"AttributeName": "chargeKey", "KeyType": "RANGE"},
        ],
        "attributes": [
            {"AttributeName": "apartmentId", "AttributeType": "S"},
            {"AttributeName": "chargeKey", "AttributeType": "S"},
            {"AttributeName": "apartmentFlatKey", "AttributeType": "S"},
            {"AttributeName": "chargePeriod", "AttributeType": "S"},
        ],
        "indexes": [
            {
                "IndexName": "GSI1",
                "KeySchema": [
                    {"AttributeName": "apartmentFlatKey", "KeyType": "HASH"},
                    {"AttributeName": "chargePeriod", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
    },
]


def create_tables():
    dynamodb = dynamodb_resource()
    for definition in TABLES:
        name = table_name(definition["name"])
        try:
            dynamodb.meta.client.describe_table(TableName=name)
            print(f"Exists: {name}")
            continue
        except ClientError as error:
            if error.response["Error"]["Code"] != "ResourceNotFoundException":
                raise

        request = {
            "TableName": name,
            "KeySchema": definition["key_schema"],
            "AttributeDefinitions": definition["attributes"],
            "BillingMode": "PAY_PER_REQUEST",
        }
        if definition.get("indexes"):
            request["GlobalSecondaryIndexes"] = definition["indexes"]
        dynamodb.create_table(**request)
        dynamodb.Table(name).wait_until_exists()
        print(f"Created: {name}")


if __name__ == "__main__":
    create_tables()
