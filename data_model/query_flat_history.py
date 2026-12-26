import argparse

from boto3.dynamodb.conditions import Key

from data_model.config import dynamodb_resource, table_name


def query_flat_history(apartment_id: str, flat_id: str):
    response = dynamodb_resource().Table(table_name("MaintenanceCharges")).query(
        IndexName="GSI1",
        KeyConditionExpression=Key("apartmentFlatKey").eq(f"{apartment_id}#{flat_id}"),
        ScanIndexForward=True,
    )
    for item in response["Items"]:
        print(
            f"{item['chargePeriod']} Flat {item['flatNumber']} ({item['ownerName']}): "
            f"charge ₹{item['maintenanceCharge']}, received ₹{item['amountReceived']}, "
            f"due ₹{item['due']}, {item['paymentStatus']}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--apartment-id", required=True)
    parser.add_argument("--flat-id", required=True)
    args = parser.parse_args()
    query_flat_history(args.apartment_id, args.flat_id)
