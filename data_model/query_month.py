import argparse

from boto3.dynamodb.conditions import Key

from data_model.config import dynamodb_resource, table_name


def query_month(apartment_id: str, month: str):
    dynamodb = dynamodb_resource()
    charges = dynamodb.Table(table_name("MaintenanceCharges")).query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
        & Key("chargeKey").begins_with(f"{month}#")
    )["Items"]
    expenses = dynamodb.Table(table_name("Expenses")).query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
        & Key("expenseKey").begins_with(f"{month}#")
    )["Items"]
    print(f"Apartment {apartment_id}, {month}")
    print(f"Expenses ({len(expenses)}):")
    for item in expenses:
        print(f"  {item['category']}: ₹{item['amount']}")
    print(f"Maintenance charges ({len(charges)}):")
    for item in sorted(charges, key=lambda charge: charge["flatNumber"]):
        print(
            f"  Flat {item['flatNumber']} ({item['ownerName']}): "
            f"charge ₹{item['maintenanceCharge']}, received ₹{item['amountReceived']}, "
            f"due ₹{item['due']}, {item['paymentStatus']}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apartment-id", required=True)
    parser.add_argument("--month", required=True, help="YYYY-MM")
    args = parser.parse_args()
    query_month(args.apartment_id, args.month)
