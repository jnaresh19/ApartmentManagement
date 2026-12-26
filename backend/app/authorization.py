"""Apartment membership and administrator checks for API requests."""

from fastapi import Depends, HTTPException

from backend.app.auth import Principal, get_principal
from backend.app.repository import get_member_for_user


def require_apartment_member(apartment_id: str, principal: Principal = Depends(get_principal)) -> dict:
    if principal.user_id == "local-admin":
        return {"userId": "local-admin", "role": "ADMIN", "status": "ACTIVE"}
    member = get_member_for_user(apartment_id, principal.user_id)
    if not member or member.get("status") != "ACTIVE":
        raise HTTPException(status_code=403, detail="You are not an active member of this apartment")
    return member


def require_apartment_admin(member: dict = Depends(require_apartment_member)) -> dict:
    if member.get("role") != "ADMIN":
        raise HTTPException(status_code=403, detail="Apartment administrator access is required")
    return member
