"""Security boundaries affected by the runtime dependency updates."""

import time
from unittest.mock import patch

import jwt
import pytest
from jwt.types import Options
from pydantic import EmailStr, TypeAdapter


def test_jwt_unverified_decode_cannot_mutate_later_verified_claim_checks():
    # PYSEC-2026-4146 had no fixed-version event in the original audit.
    # Test the actual behavior, rather than relying on its affected-version list.
    key = "synthetic-only-signing-key-at-least-32-bytes"
    token = jwt.encode({"exp": int(time.time()) - 60}, key, algorithm="HS256")
    options: Options = {"verify_signature": False}
    jwt.decode(token, options=options, algorithms=["HS256"])
    assert options == {"verify_signature": False}
    options["verify_signature"] = True
    with pytest.raises(jwt.ExpiredSignatureError):
        jwt.decode(token, key, options=options, algorithms=["HS256"])


def test_empty_oct_jwk_cannot_be_used_as_a_verification_key():
    with pytest.raises(jwt.InvalidKeyError):
        jwt.PyJWK.from_dict({"kty": "oct", "k": "", "alg": "HS256"})


def test_pydantic_email_validation_never_invokes_dns():
    # Python 3.10 has no supported dnspython release fixing both advisories.
    # Pydantic's email path performs syntax validation only.
    adapter = TypeAdapter(EmailStr)
    with patch(
        "email_validator.deliverability.validate_email_deliverability",
        side_effect=AssertionError("DNS deliverability must remain disabled"),
    ):
        assert adapter.validate_python("user@example.com") == "user@example.com"
