from datetime import datetime, timezone
import re

from data_model.config import dynamodb_resource, table_name
from data_model.domain import calculate_payment_state
from data_model.ods_reader import read_model_sections


def parse_month(value: str) -> str:
    return datetime.strptime(value, "%d-%m-%Y").strftime("%Y-%m")


def parse_date(value: str) -> str:
    return datetime.strptime(value, "%d-%m-%Y").date().isoformat()


def safe_id(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.strip().lower()).strip("-")


def load_sample(path: str = "SampleDataModel.ods"):
    sections = read_model_sections(path)
    dynamodb = dynamodb_resource()
    now = datetime.now(timezone.utc).isoformat()
    apartments = sections["Apartments"][1]
    flats = sections["Flats"][1]
    expenses = sections["Expenses"][1]
    charges = sections["Maintenaces Charges"][1]

    for row in apartments:
        dynamodb.Table(table_name("Apartments")).put_item(
            Item={"apartmentId": row["ApartmentId"], "name": row["Name"], "status": "ACTIVE"}
        )

    for row in flats:
        apartment_id = row["ApartmentId"]
        flat_id = row["FlatId"]
        owner_id = f"owner-{apartment_id}-{flat_id}"
        user_id = f"sample-{apartment_id}-{flat_id}-{safe_id(row['Owner'])}"
        role = row["Role"].upper()
        dynamodb.Table(table_name("Flats")).put_item(
            Item={
                "apartmentId": apartment_id,
                "flatId": flat_id,
                "flatNumber": row["Flat Number"],
                "ownerId": owner_id,
                "ownerName": row["Owner"],
                "status": row["Status"].upper(),
            }
        )
        dynamodb.Table(table_name("Members")).put_item(
            Item={
                "apartmentId": apartment_id,
                "userId": user_id,
                "GSI1PK": user_id,
                "GSI1SK": apartment_id,
                "ownerId": owner_id,
                "flatId": flat_id,
                "name": row["Owner"],
                "role": "ADMIN" if role == "ADMIN" else "OWNER",
                "status": "ACTIVE",
            }
        )

    for row in expenses:
        month = parse_month(row["Date"])
        dynamodb.Table(table_name("Expenses")).put_item(
            Item={
                "apartmentId": row["ApartmentId"],
                "expenseKey": f"{month}#{row['ExpenseId']}",
                "expenseId": row["ExpenseId"],
                "category": row["Type"],
                "date": parse_date(row["Date"]),
                "amount": int(row["Value"]),
                "fundingSource": "OWNER_FUNDED",
                "lastUpdated": now,
                "lastUpdatedBy": "sample-loader",
            }
        )

    for row in charges:
        apartment_id = row["ApartmentId"]
        flat_id = row["FlatId"]
        month = parse_month(row["Date"])
        flat = next(
            item for item in flats
            if item["ApartmentId"] == apartment_id and item["FlatId"] == flat_id
        )
        maintenance_charge = int(row["MaintenanceCharge"])
        amount_received = int(row["Payment Recieved"] or "0")
        state = calculate_payment_state(
            maintenance_charge, amount_received, row.get("Remarks")
        )
        dynamodb.Table(table_name("MaintenanceCharges")).put_item(
            Item={
                "apartmentId": apartment_id,
                "chargeKey": f"{month}#{flat_id}",
                "apartmentFlatKey": f"{apartment_id}#{flat_id}",
                "chargePeriod": month,
                "flatId": flat_id,
                "flatNumber": row["FlatNo"],
                "ownerId": f"owner-{apartment_id}-{flat_id}",
                "ownerName": flat["Owner"],
                "maintenanceCharge": maintenance_charge,
                "amountReceived": state.amount_received,
                "due": state.due,
                "paymentStatus": state.status,
                "remarks": state.remarks or "",
                "lastUpdated": now,
                "lastUpdatedBy": "sample-loader",
            }
        )

    print(
        f"Loaded {len(apartments)} apartments, {len(flats)} flats/members, "
        f"{len(expenses)} expenses, and {len(charges)} monthly charges."
    )


if __name__ == "__main__":
    load_sample()
