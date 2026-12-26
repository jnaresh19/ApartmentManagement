"""Extract an authenticated user from API Gateway's verified JWT claims."""

import os
from dataclasses import dataclass

from fastapi import HTTPException, Request


@dataclass(frozen=True)
class Principal:
    user_id: str
    claims: dict


def get_principal(request: Request) -> Principal:
    # The local development server has no identity provider. Lambda is always
    # fail-closed, even if a deployment accidentally sets AUTH_MODE=local.
    if not os.getenv("AWS_LAMBDA_FUNCTION_NAME") and os.getenv("AUTH_MODE", "local") == "local":
        return Principal("local-admin", {"sub": "local-admin", "email": "local@example.test"})

    event = request.scope.get("aws.event", {})
    claims = (
        event.get("requestContext", {})
        .get("authorizer", {})
        .get("jwt", {})
        .get("claims", {})
    )
    subject = claims.get("sub")
    if not subject:
        raise HTTPException(status_code=401, detail="A valid sign-in is required")
    return Principal(str(subject), claims)
