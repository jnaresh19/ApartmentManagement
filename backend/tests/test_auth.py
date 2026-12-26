import pytest
from fastapi import HTTPException
from starlette.requests import Request

from backend.app import authorization
from backend.app.auth import Principal, get_principal


def make_request(event):
    return Request({"type": "http", "method": "GET", "path": "/", "headers": [], "aws.event": event})


def test_lambda_requires_gateway_jwt_claims(monkeypatch):
    monkeypatch.setenv("AWS_LAMBDA_FUNCTION_NAME", "apm-api")
    with pytest.raises(HTTPException) as error:
        get_principal(make_request({}))
    assert error.value.status_code == 401


def test_lambda_principal_uses_verified_sub_claim(monkeypatch):
    monkeypatch.setenv("AWS_LAMBDA_FUNCTION_NAME", "apm-api")
    request = make_request({"requestContext": {"authorizer": {"jwt": {"claims": {"sub": "cognito-sub"}}}}})
    assert get_principal(request).user_id == "cognito-sub"


def test_non_member_cannot_access_apartment(monkeypatch):
    monkeypatch.setattr(authorization, "get_member_for_user", lambda apartment_id, user_id: None)
    with pytest.raises(HTTPException) as error:
        authorization.require_apartment_member("apt-1", Principal("user-1", {}))
    assert error.value.status_code == 403


def test_owner_cannot_use_admin_only_action(monkeypatch):
    owner = {"userId": "owner-1", "role": "OWNER", "status": "ACTIVE"}
    monkeypatch.setattr(authorization, "get_member_for_user", lambda apartment_id, user_id: owner)
    with pytest.raises(HTTPException) as error:
        authorization.require_apartment_admin(authorization.require_apartment_member("apt-1", Principal("owner-1", {})))
    assert error.value.status_code == 403
