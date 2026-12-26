import os
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import uuid4

import boto3
from boto3.dynamodb.conditions import Key

from data_model.domain import calculate_payment_state, rounded_equal_share


def _resource():
    endpoint_url = os.getenv("DYNAMODB_ENDPOINT_URL")
    running_in_lambda = bool(os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
    if not endpoint_url and not running_in_lambda and os.getenv("APP_ENV", "local") != "aws":
        endpoint_url = "http://localhost:8000"

    options = {"region_name": os.getenv("AWS_REGION", "ap-south-1")}
    if endpoint_url:
        options.update(
            endpoint_url=endpoint_url,
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "local"),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "local"),
        )
    return boto3.resource("dynamodb", **options)


def _table_name(entity: str) -> str:
    return f"{os.getenv('DYNAMODB_TABLE_PREFIX', 'apm-local')}-{entity}"


def _plain_numbers(item: dict) -> dict:
    result = {}
    for key, value in item.items():
        if isinstance(value, Decimal):
            result[key] = int(value) if value == value.to_integral_value() else float(value)
        else:
            result[key] = value
    return result


def list_month_charges(apartment_id: str, month: str) -> list[dict]:
    response = _resource().Table(_table_name("MaintenanceCharges")).query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
        & Key("chargeKey").begins_with(f"{month}#")
    )
    return [_plain_numbers(item) for item in response.get("Items", [])]


def list_previous_due_charges(apartment_id: str, month: str) -> list[dict]:
    table = _resource().Table(_table_name("MaintenanceCharges"))
    query = {
        "KeyConditionExpression": Key("apartmentId").eq(apartment_id)
        & Key("chargeKey").lt(f"{month}#"),
        "ScanIndexForward": False,
    }
    items = []
    while True:
        response = table.query(**query)
        items.extend(response.get("Items", []))
        last_key = response.get("LastEvaluatedKey")
        if not last_key:
            break
        query["ExclusiveStartKey"] = last_key
    due_items = [_plain_numbers(item) for item in items if item.get("due", 0) > 0]
    return sorted(due_items, key=lambda item: (item["chargePeriod"], item["flatNumber"]))


def list_month_expenses(apartment_id: str, month: str) -> list[dict]:
    table = _resource().Table(_table_name("Expenses"))
    query = {
        "KeyConditionExpression": Key("apartmentId").eq(apartment_id)
        & Key("expenseKey").begins_with(f"{month}#")
    }
    items = []
    while True:
        response = table.query(**query)
        items.extend(response.get("Items", []))
        if "LastEvaluatedKey" not in response:
            break
        query["ExclusiveStartKey"] = response["LastEvaluatedKey"]
    normalized = [_plain_numbers(item) for item in items]
    for item in normalized:
        item.setdefault("fundingSource", "OWNER_FUNDED")
    return sorted(normalized, key=lambda item: (item.get("date", ""), item.get("expenseKey", "")))


def recalculate_month_charges(apartment_id: str, month: str, updated_by: str = "local-admin") -> dict:
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError as error:
        raise ValueError("Month must use YYYY-MM format") from error

    dynamodb = _resource()
    _active_apartment(dynamodb, apartment_id)
    owner_funded_total = sum(
        item["amount"] for item in list_month_expenses(apartment_id, month)
        if item.get("fundingSource", "OWNER_FUNDED") == "OWNER_FUNDED"
    )
    if owner_funded_total == 0:
        return {"ownerFundedExpenseTotal": 0, "perFlatShare": 0, "flatCount": 0, "totalAllocated": 0}

    flats_table = dynamodb.Table(_table_name("Flats"))
    query = {"KeyConditionExpression": Key("apartmentId").eq(apartment_id)}
    flats = []
    while True:
        response = flats_table.query(**query)
        flats.extend(response.get("Items", []))
        if "LastEvaluatedKey" not in response:
            break
        query["ExclusiveStartKey"] = response["LastEvaluatedKey"]
    active_flats = [flat for flat in flats if flat.get("status") == "ACTIVE"]
    per_flat_share = rounded_equal_share(owner_funded_total, len(active_flats)) if active_flats else 0
    if per_flat_share == 0:
        return {
            "ownerFundedExpenseTotal": owner_funded_total,
            "perFlatShare": 0,
            "flatCount": len(active_flats),
            "totalAllocated": 0,
        }

    charges_table = dynamodb.Table(_table_name("MaintenanceCharges"))
    now = datetime.now(timezone.utc).isoformat()
    charge_updates = []
    previous_charge_items = []
    for flat in active_flats:
        key = {"apartmentId": apartment_id, "chargeKey": f"{month}#{flat['flatId']}"}
        existing = charges_table.get_item(Key=key, ConsistentRead=True).get("Item")
        maintenance_charge = per_flat_share
        amount_received = int((existing or {}).get("amountReceived", 0))
        remarks = (existing or {}).get("remarks") or None
        if amount_received > maintenance_charge:
            raise ValueError(
                f"Flat {flat.get('flatNumber', flat['flatId'])} has received more than the recalculated charge; resolve the excess payment before recalculating"
            )
        if amount_received > 0 and amount_received < maintenance_charge and not remarks:
            remarks = "Charge recalculated from owner-funded expenses"
        state = calculate_payment_state(maintenance_charge, amount_received, remarks)
        charge_updates.append({
            **(existing or {}),
            "apartmentId": apartment_id,
            "chargeKey": key["chargeKey"],
            "apartmentFlatKey": f"{apartment_id}#{flat['flatId']}",
            "chargePeriod": month,
            "flatId": flat["flatId"],
            "flatNumber": flat["flatNumber"],
            "ownerId": (existing or {}).get("ownerId", flat.get("ownerId", "")),
            "ownerName": (existing or {}).get("ownerName", flat.get("ownerName", "")),
            "maintenanceCharge": maintenance_charge,
            "amountReceived": state.amount_received,
            "due": state.due,
            "paymentStatus": state.status,
            "remarks": state.remarks or "",
            "manualBaseCharge": 0,
            "expenseAssessment": per_flat_share,
            "chargeSource": "EXPENSES",
            "createdAt": (existing or {}).get("createdAt", now),
            "createdBy": (existing or {}).get("createdBy", updated_by),
            "lastUpdated": now,
            "lastUpdatedBy": updated_by,
        })
        previous_charge_items.append(existing)

    try:
        for charge in charge_updates:
            charges_table.put_item(Item=charge)
    except Exception:
        for charge, previous in zip(charge_updates, previous_charge_items):
            try:
                if previous:
                    charges_table.put_item(Item=previous)
                else:
                    charges_table.delete_item(Key={"apartmentId": apartment_id, "chargeKey": charge["chargeKey"]})
            except Exception:
                pass
        raise
    return {
        "ownerFundedExpenseTotal": owner_funded_total,
        "perFlatShare": per_flat_share,
        "flatCount": len(active_flats),
        "totalAllocated": per_flat_share * len(active_flats),
    }


def create_expense(
    apartment_id: str,
    category: str,
    expense_date: str,
    amount: int,
    funding_source: str,
    notes: str | None = None,
    created_by: str = "local-admin",
) -> dict:
    if amount <= 0:
        raise ValueError("Expense amount must be greater than zero")
    if funding_source not in {"OWNER_FUNDED", "CORPUS"}:
        raise ValueError("Funding source must be OWNER_FUNDED or CORPUS")
    try:
        parsed_date = date.fromisoformat(expense_date)
    except ValueError as error:
        raise ValueError("Expense date must use YYYY-MM-DD format") from error

    dynamodb = _resource()
    _active_apartment(dynamodb, apartment_id)
    month = parsed_date.strftime("%Y-%m")
    expenses_table = dynamodb.Table(_table_name("Expenses"))
    new_expense_id = str(uuid4())
    now = datetime.now(timezone.utc).isoformat()
    expense = {
        "apartmentId": apartment_id,
        "expenseKey": f"{month}#{new_expense_id}",
        "expenseId": new_expense_id,
        "category": category,
        "date": parsed_date.isoformat(),
        "amount": amount,
        "fundingSource": funding_source,
        "notes": (notes or "").strip(),
        "createdAt": now,
        "createdBy": created_by,
        "lastUpdated": now,
        "lastUpdatedBy": created_by,
    }

    expenses_table.put_item(Item=expense)
    try:
        allocation = (
            recalculate_month_charges(apartment_id, month, created_by)
            if funding_source == "OWNER_FUNDED"
            else {"ownerFundedExpenseTotal": 0, "perFlatShare": 0, "flatCount": 0, "totalAllocated": 0}
        )
    except Exception:
        expenses_table.delete_item(Key={"apartmentId": apartment_id, "expenseKey": expense["expenseKey"]})
        raise
    return {"expense": expense, "allocation": allocation}


def list_apartments() -> list[dict]:
    table = _resource().Table(_table_name("Apartments"))
    scan_args = {}
    items = []
    while True:
        response = table.scan(**scan_args)
        items.extend(response.get("Items", []))
        if "LastEvaluatedKey" not in response:
            break
        scan_args["ExclusiveStartKey"] = response["LastEvaluatedKey"]
    return sorted((_plain_numbers(item) for item in items), key=lambda item: item.get("name", "").casefold())


def get_member_for_user(apartment_id: str, user_id: str) -> dict | None:
    response = _resource().Table(_table_name("Members")).get_item(
        Key={"apartmentId": apartment_id, "userId": user_id}, ConsistentRead=True
    )
    item = response.get("Item")
    return _plain_numbers(item) if item else None


def list_user_apartments(user_id: str) -> list[dict]:
    table = _resource().Table(_table_name("Members"))
    query = {"IndexName": "GSI1", "KeyConditionExpression": Key("GSI1PK").eq(user_id)}
    members = []
    while True:
        response = table.query(**query)
        members.extend(response.get("Items", []))
        if "LastEvaluatedKey" not in response:
            break
        query["ExclusiveStartKey"] = response["LastEvaluatedKey"]
    dynamodb = _resource()
    apartments = []
    for member in members:
        if member.get("status") != "ACTIVE":
            continue
        apartment = dynamodb.Table(_table_name("Apartments")).get_item(
            Key={"apartmentId": member["apartmentId"]}
        ).get("Item")
        if apartment:
            apartments.append({**_plain_numbers(apartment), "currentUserRole": member.get("role", "OWNER")})
    return sorted(apartments, key=lambda item: item.get("name", "").casefold())


def create_apartment(
    name: str,
    flat_number: str,
    owner_name: str,
    email: str,
    phone: str,
    created_by: str = "local-admin",
    first_admin_user_id: str | None = None,
) -> dict:
    dynamodb = _resource()
    if any(item.get("name", "").casefold() == name.casefold() for item in list_apartments()):
        raise ValueError("An apartment with this name already exists")

    now = datetime.now(timezone.utc).isoformat()
    apartment = {
        "apartmentId": str(uuid4()),
        "name": name,
        "status": "ACTIVE",
        "createdAt": now,
        "createdBy": created_by,
        "lastUpdated": now,
        "lastUpdatedBy": created_by,
    }
    apartment_table = dynamodb.Table(_table_name("Apartments"))
    apartment_table.put_item(Item=apartment)
    try:
        values = (apartment["apartmentId"], flat_number, owner_name, email, phone, "ADMIN")
        first_flat = (
            create_flat(*values, created_by, first_admin_user_id)
            if first_admin_user_id
            else create_flat(*values, created_by)
        )
    except Exception:
        apartment_table.delete_item(Key={"apartmentId": apartment["apartmentId"]})
        raise
    return {"apartment": apartment, "firstFlat": first_flat}


def list_apartment_flats(apartment_id: str) -> list[dict]:
    dynamodb = _resource()
    response = dynamodb.Table(_table_name("Flats")).query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
    )
    members = dynamodb.Table(_table_name("Members")).query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
    ).get("Items", [])
    members_by_owner = {member.get("ownerId"): member for member in members}
    flats = []
    for raw_flat in response.get("Items", []):
        flat = _plain_numbers(raw_flat)
        member = members_by_owner.get(flat.get("ownerId"), {})
        flat.update(
            {
                "ownerName": member.get("name", flat.get("ownerName", "")),
                "email": member.get("email", ""),
                "phone": member.get("phone", ""),
                "role": member.get("role", "OWNER"),
            }
        )
        flats.append(flat)
    return sorted(
        flats,
        key=lambda item: item["flatNumber"],
    )


def _active_apartment(dynamodb, apartment_id: str) -> dict:
    apartment = dynamodb.Table(_table_name("Apartments")).get_item(
        Key={"apartmentId": apartment_id}, ConsistentRead=True
    ).get("Item")
    if not apartment:
        raise LookupError("Apartment was not found")
    if apartment.get("status") != "ACTIVE":
        raise ValueError("This apartment is read-only")
    return apartment


def create_flat(
    apartment_id: str,
    flat_number: str,
    owner_name: str,
    email: str,
    phone: str,
    role: str,
    created_by: str = "local-admin",
    user_id: str | None = None,
) -> dict:
    dynamodb = _resource()
    _active_apartment(dynamodb, apartment_id)
    existing_flats = dynamodb.Table(_table_name("Flats")).query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
    ).get("Items", [])
    if any(flat.get("flatNumber", "").casefold() == flat_number.casefold() for flat in existing_flats):
        raise ValueError("A flat with this number already exists")
    existing_members = dynamodb.Table(_table_name("Members")).query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
    ).get("Items", [])
    if any(member.get("email", "").casefold() == email.casefold() for member in existing_members):
        raise ValueError("An owner with this email already exists in the apartment")
    if role != "ADMIN" and not any(
        member.get("role") == "ADMIN" and member.get("status") == "ACTIVE"
        for member in existing_members
    ):
        raise ValueError("The apartment must have at least one active admin")

    now = datetime.now(timezone.utc).isoformat()
    flat_id = str(uuid4())
    owner_id = str(uuid4())
    user_id = user_id or owner_id
    flat = {
        "apartmentId": apartment_id,
        "flatId": flat_id,
        "flatNumber": flat_number,
        "ownerId": owner_id,
        "ownerName": owner_name,
        "status": "ACTIVE",
        "createdAt": now,
        "createdBy": created_by,
        "lastUpdated": now,
        "lastUpdatedBy": created_by,
    }
    member = {
        "apartmentId": apartment_id,
        "userId": user_id,
        "GSI1PK": user_id,
        "GSI1SK": apartment_id,
        "ownerId": owner_id,
        "flatId": flat_id,
        "name": owner_name,
        "email": email,
        "phone": phone,
        "role": role,
        "status": "ACTIVE",
        "createdAt": now,
        "createdBy": created_by,
        "lastUpdated": now,
        "lastUpdatedBy": created_by,
    }
    flats_table = dynamodb.Table(_table_name("Flats"))
    members_table = dynamodb.Table(_table_name("Members"))
    flats_table.put_item(Item=flat)
    try:
        members_table.put_item(Item=member)
    except Exception:
        flats_table.delete_item(Key={"apartmentId": apartment_id, "flatId": flat_id})
        raise
    return {**flat, "email": email, "phone": phone, "role": role}


def update_flat(
    apartment_id: str,
    flat_id: str,
    flat_number: str,
    owner_name: str,
    email: str,
    phone: str,
    role: str,
    status: str,
    updated_by: str = "local-admin",
    new_user_id: str | None = None,
) -> dict:
    dynamodb = _resource()
    _active_apartment(dynamodb, apartment_id)
    flats_table = dynamodb.Table(_table_name("Flats"))
    members_table = dynamodb.Table(_table_name("Members"))
    flat = flats_table.get_item(
        Key={"apartmentId": apartment_id, "flatId": flat_id}, ConsistentRead=True
    ).get("Item")
    if not flat:
        raise LookupError("Flat was not found in this apartment")

    existing_flats = flats_table.query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
    ).get("Items", [])
    if any(
        other["flatId"] != flat_id
        and other.get("flatNumber", "").casefold() == flat_number.casefold()
        for other in existing_flats
    ):
        raise ValueError("A flat with this number already exists")

    members = members_table.query(
        KeyConditionExpression=Key("apartmentId").eq(apartment_id)
    ).get("Items", [])
    member = next((item for item in members if item.get("ownerId") == flat.get("ownerId")), None)
    if not member:
        raise LookupError("Current flat owner record was not found")
    if any(
        item.get("userId") != member.get("userId")
        and item.get("email", "").casefold() == email.casefold()
        for item in members
    ):
        raise ValueError("An owner with this email already exists in the apartment")

    remains_admin = member.get("role") == "ADMIN" and (role != "ADMIN" or status != "ACTIVE")
    active_admins = sum(
        item.get("role") == "ADMIN" and item.get("status") == "ACTIVE"
        for item in members
    )
    if remains_admin and active_admins <= 1:
        raise ValueError("At least one active apartment admin is required")

    now = datetime.now(timezone.utc).isoformat()
    updated_flat = {
        **flat,
        "flatNumber": flat_number,
        "ownerName": owner_name,
        "status": status,
        "lastUpdated": now,
        "lastUpdatedBy": updated_by,
    }
    replacement_user_id = new_user_id or member["userId"]
    updated_member = {
        **member,
        "userId": replacement_user_id,
        "GSI1PK": replacement_user_id,
        "GSI1SK": apartment_id,
        "name": owner_name,
        "email": email,
        "phone": phone,
        "role": role,
        "status": status,
        "lastUpdated": now,
        "lastUpdatedBy": updated_by,
    }
    flats_table.put_item(Item=updated_flat)
    try:
        if replacement_user_id != member["userId"]:
            members_table.put_item(Item=updated_member)
            members_table.delete_item(Key={"apartmentId": apartment_id, "userId": member["userId"]})
        else:
            members_table.put_item(Item=updated_member)
    except Exception:
        flats_table.put_item(Item=flat)
        if replacement_user_id != member["userId"]:
            members_table.delete_item(Key={"apartmentId": apartment_id, "userId": replacement_user_id})
        raise
    return {**updated_flat, "email": email, "phone": phone, "role": role}


def upsert_month_charge(
    apartment_id: str,
    month: str,
    flat_id: str,
    maintenance_charge: int,
    amount_received: int,
    remarks: str | None,
    updated_by: str = "local-admin",
) -> dict:
    from data_model.domain import calculate_payment_state

    state = calculate_payment_state(maintenance_charge, amount_received, remarks)
    dynamodb = _resource()
    apartment = dynamodb.Table(_table_name("Apartments")).get_item(
        Key={"apartmentId": apartment_id}, ConsistentRead=True
    ).get("Item")
    if not apartment:
        raise LookupError("Apartment was not found")
    if apartment.get("status") != "ACTIVE":
        raise ValueError("This apartment is read-only")

    flat = dynamodb.Table(_table_name("Flats")).get_item(
        Key={"apartmentId": apartment_id, "flatId": flat_id}, ConsistentRead=True
    ).get("Item")
    if not flat:
        raise LookupError("Flat was not found in this apartment")
    if flat.get("status") != "ACTIVE":
        raise ValueError("This flat is not active")

    table = dynamodb.Table(_table_name("MaintenanceCharges"))
    charge_key = f"{month}#{flat_id}"
    existing = table.get_item(
        Key={"apartmentId": apartment_id, "chargeKey": charge_key},
        ConsistentRead=True,
    ).get("Item")
    now = datetime.now(timezone.utc).isoformat()
    manual_base_charge = (existing or {}).get("manualBaseCharge")
    if (existing or {}).get("chargeSource") == "EXPENSES":
        manual_base_charge = maintenance_charge - int((existing or {}).get("expenseAssessment", 0))
    item = {
        **(existing or {}),
        "apartmentId": apartment_id,
        "chargeKey": charge_key,
        "apartmentFlatKey": f"{apartment_id}#{flat_id}",
        "chargePeriod": month,
        "flatId": flat_id,
        "flatNumber": flat["flatNumber"],
        "ownerId": (existing or {}).get("ownerId", flat.get("ownerId", "")),
        "ownerName": (existing or {}).get("ownerName", flat.get("ownerName", "")),
        "maintenanceCharge": maintenance_charge,
        "amountReceived": state.amount_received,
        "due": state.due,
        "paymentStatus": state.status,
        "remarks": state.remarks or "",
        **({"manualBaseCharge": manual_base_charge} if manual_base_charge is not None else {}),
        "createdAt": (existing or {}).get("createdAt", now),
        "createdBy": (existing or {}).get("createdBy", updated_by),
        "lastUpdated": now,
        "lastUpdatedBy": updated_by,
    }
    table.put_item(Item=item)
    return item


def get_month_dashboard(apartment_id: str, month: str) -> dict:
    charges = list_month_charges(apartment_id, month)
    expenses = list_month_expenses(apartment_id, month)
    past_due_charges = list_previous_due_charges(apartment_id, month)
    current_due = sum(item["due"] for item in charges)
    past_due = sum(item["due"] for item in past_due_charges)
    owner_funded_expense_amount = sum(
        item["amount"] for item in expenses
        if item.get("fundingSource", "OWNER_FUNDED") == "OWNER_FUNDED"
    )
    expense_assessed_amount = sum(
        max(0, item.get("maintenanceCharge", 0) - item.get("manualBaseCharge", 0))
        for item in charges if item.get("chargeSource") == "EXPENSES"
    )
    has_expense_assessments = any(item.get("chargeSource") == "EXPENSES" for item in charges)
    return {
        "apartmentId": apartment_id,
        "month": month,
        "totals": {
            "expenseAmount": sum(item["amount"] for item in expenses),
            "maintenanceCharges": sum(item["maintenanceCharge"] for item in charges),
            "ownerFundedExpenseAmount": owner_funded_expense_amount,
            "expenseAssessedAmount": expense_assessed_amount,
            "roundingVariance": expense_assessed_amount - owner_funded_expense_amount if has_expense_assessments else 0,
            "amountReceived": sum(item["amountReceived"] for item in charges),
            "due": current_due,
            "pastDue": past_due,
            "totalOutstanding": current_due + past_due,
            "flatCount": len(charges),
            "partialCount": sum(item["paymentStatus"] == "PARTIAL" for item in charges),
            "pendingCount": sum(item["paymentStatus"] == "PENDING" for item in charges),
        },
        "expenses": expenses,
        "charges": sorted(charges, key=lambda item: item["flatNumber"]),
        "pastDueCharges": past_due_charges,
    }
