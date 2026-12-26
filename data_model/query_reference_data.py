import argparse

from boto3.dynamodb.conditions import Key

from data_model.config import dynamodb_resource, table_name


def list_apartments():
    # The global apartment directory is intentionally small in this prototype.
    items = dynamodb_resource().Table(table_name("Apartments")).scan()["Items"]
    for item in sorted(items, key=lambda apartment: apartment["name"]):
        print(f"{item['apartmentId']}: {item['name']} ({item['status']})")


def list_flats(apartment_id: str):
    table = dynamodb_resource().Table(table_name("Flats"))
    flats = table.query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
    )["Items"]
    members = dynamodb_resource().Table(table_name("Members")).query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
    )["Items"]
    member_by_flat = {member["flatId"]: member for member in members}
    for flat in sorted(flats, key=lambda item: item["flatNumber"]):
        member = member_by_flat.get(flat["flatId"], {})
        print(
            f"Flat {flat['flatNumber']}: {flat['ownerName']} "
            f"({member.get('role', 'OWNER')}) — {flat['status']}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--apartments", action="store_true")
    group.add_argument("--apartment-id")
    args = parser.parse_args()
    if args.apartments:
        list_apartments()
    else:
        list_flats(args.apartment_id)
