import os
import re
from datetime import date
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from mangum import Mangum
from pydantic import BaseModel, ConfigDict, Field, field_validator

from data_model.domain import calculate_payment_state
from backend.app.repository import (
    create_apartment,
    create_flat,
    create_expense,
    get_month_dashboard,
    list_apartments,
    list_apartment_flats,
    recalculate_month_charges,
    update_flat,
    upsert_month_charge,
    list_user_apartments,
)
from backend.app.auth import Principal, get_principal
from backend.app.authorization import require_apartment_admin, require_apartment_member
from backend.app.identity import ensure_cognito_user


MONTH_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class ChargeUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    maintenanceCharge: int = Field(gt=0)
    amountReceived: int = Field(ge=0)
    remarks: str | None = Field(default=None, max_length=500)


class FlatInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    flatNumber: str = Field(min_length=1, max_length=30)
    ownerName: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=254)
    phone: str = Field(min_length=5, max_length=30)
    role: str = Field(pattern="^(OWNER|ADMIN)$")
    status: str = Field(default="ACTIVE", pattern="^(ACTIVE|INACTIVE)$")

    @field_validator("flatNumber", "ownerName", "email", "phone")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This field cannot be blank")
        return value

    @field_validator("email")
    @classmethod
    def validate_email_shape(cls, value: str) -> str:
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value.strip()):
            raise ValueError("Enter a valid email address")
        return value


class ApartmentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=120)
    flatNumber: str = Field(min_length=1, max_length=30)
    ownerName: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=254)
    phone: str = Field(min_length=5, max_length=30)

    @field_validator("name", "flatNumber", "ownerName", "email", "phone")
    @classmethod
    def reject_blank_values(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("This field cannot be blank")
        return value

    @field_validator("email")
    @classmethod
    def validate_email_shape(cls, value: str) -> str:
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value.strip()):
            raise ValueError("Enter a valid email address")
        return value


class ExpenseInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str = Field(min_length=1, max_length=80)
    expenseDate: date
    amount: int = Field(gt=0)
    fundingSource: Literal["OWNER_FUNDED", "CORPUS"] = "OWNER_FUNDED"
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("category")
    @classmethod
    def reject_blank_category(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Expense category cannot be blank")
        return value

app = FastAPI(title="Apartment Management API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/apartments")
def apartments(principal: Principal = Depends(get_principal)):
    if principal.user_id == "local-admin":
        return list_apartments()
    return list_user_apartments(principal.user_id)


@app.post("/api/apartments")
def add_apartment(apartment: ApartmentCreate, principal: Principal = Depends(get_principal)):
    if principal.user_id != "local-admin":
        raise HTTPException(status_code=403, detail="Apartment onboarding is performed by the application operator")
    try:
        return create_apartment(
            apartment.name.strip(), apartment.flatNumber.strip(), apartment.ownerName.strip(),
            apartment.email.strip().lower(), apartment.phone.strip(),
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/api/apartments/{apartment_id}/dashboard")
def apartment_dashboard(
    apartment_id: str,
    month: str = Query(..., description="Billing month in YYYY-MM format"),
    _member: dict = Depends(require_apartment_member),
):
    if not MONTH_PATTERN.fullmatch(month):
        raise HTTPException(status_code=422, detail="month must use YYYY-MM format")
    return get_month_dashboard(apartment_id, month)


@app.get("/api/apartments/{apartment_id}/flats")
def apartment_flats(apartment_id: str, _member: dict = Depends(require_apartment_member)):
    return list_apartment_flats(apartment_id)


@app.post("/api/apartments/{apartment_id}/expenses")
def add_apartment_expense(apartment_id: str, expense: ExpenseInput, member: dict = Depends(require_apartment_admin)):
    try:
        values = {
            "apartment_id": apartment_id,
            "category": expense.category.strip(),
            "expense_date": expense.expenseDate.isoformat(),
            "amount": expense.amount,
            "funding_source": expense.fundingSource,
            "notes": expense.notes,
        }
        if member.get("userId") != "local-admin":
            values["created_by"] = member["userId"]
        return create_expense(**values)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/api/apartments/{apartment_id}/expenses/recalculate/{month}")
def recalculate_expenses(apartment_id: str, month: str, member: dict = Depends(require_apartment_admin)):
    if not MONTH_PATTERN.fullmatch(month):
        raise HTTPException(status_code=422, detail="month must use YYYY-MM format")
    try:
        if member.get("userId") == "local-admin":
            return recalculate_month_charges(apartment_id, month)
        return recalculate_month_charges(apartment_id, month, member["userId"])
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/api/apartments/{apartment_id}/flats")
def add_apartment_flat(apartment_id: str, flat: FlatInput, member: dict = Depends(require_apartment_admin)):
    try:
        user_id = ensure_cognito_user(flat.email.strip().lower()) if os.getenv("AWS_LAMBDA_FUNCTION_NAME") else None
        values = (
            apartment_id, flat.flatNumber.strip(), flat.ownerName.strip(),
            flat.email.strip().lower(), flat.phone.strip(), flat.role,
        )
        if member.get("userId") == "local-admin":
            return create_flat(*values)
        return create_flat(*values, member["userId"], user_id)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.put("/api/apartments/{apartment_id}/flats/{flat_id}")
def edit_apartment_flat(apartment_id: str, flat_id: str, flat: FlatInput, _member: dict = Depends(require_apartment_admin)):
    try:
        values = (
            apartment_id, flat_id, flat.flatNumber.strip(), flat.ownerName.strip(),
            flat.email.strip().lower(), flat.phone.strip(), flat.role, flat.status,
        )
        if os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
            existing = next((item for item in list_apartment_flats(apartment_id) if item.get("flatId") == flat_id), None)
            if not existing:
                raise LookupError("Flat was not found in this apartment")
            replacement_user_id = None
            if existing.get("email", "").casefold() != flat.email.strip().casefold():
                replacement_user_id = ensure_cognito_user(flat.email.strip().lower())
            return update_flat(*values, new_user_id=replacement_user_id)
        return update_flat(*values)
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.put("/api/apartments/{apartment_id}/charges/{month}/{flat_id}")
def update_month_charge(
    apartment_id: str,
    month: str,
    flat_id: str,
    update: ChargeUpdate,
    member: dict = Depends(require_apartment_admin),
):
    if not MONTH_PATTERN.fullmatch(month):
        raise HTTPException(status_code=422, detail="month must use YYYY-MM format")
    try:
        calculate_payment_state(
            update.maintenanceCharge,
            update.amountReceived,
            update.remarks,
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    try:
        return upsert_month_charge(
            apartment_id=apartment_id,
            month=month,
            flat_id=flat_id,
            maintenance_charge=update.maintenanceCharge,
            amount_received=update.amountReceived,
            remarks=update.remarks,
            updated_by=member.get("userId", "local-admin"),
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


handler = Mangum(app)
