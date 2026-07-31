"""Reproduction test for issue #89.

API reference doc is missing the POST /profiles request body schema.

Root cause: `create_profile_endpoint` in api/routes/profiles.py declares its
request body with raw `Form(default=None)` / `File(default=None)` parameters
typed as bare `str` / `UploadFile`, instead of binding the existing
`ProfileCreate` Pydantic schema. As a result the generated OpenAPI spec:

  * references an auto-generated `Body_create_profile_endpoint_profiles_post`
    schema instead of `ProfileCreate`,
  * never lists `ProfileCreate` under `components/schemas`, and
  * drops the field constraints defined on `ProfileCreate`
    (`max_length=255` on github_username, `max_length=500` on portfolio_url).

These tests assert the intended post-fix behaviour, so they currently fail
(marked xfail below to keep CI green until the Week 9 fix lands). Once the
route is wired to `ProfileCreate`, remove the xfail markers — strict=True will
flag them as XPASS to remind us.
"""

import pytest

from api.main import app


def _profiles_post_body_ref(spec: dict) -> str | None:
    """Return the $ref of the POST /profiles request body schema, if any."""
    request_body = spec["paths"]["/profiles"]["post"].get("requestBody", {})
    for media in request_body.get("content", {}).values():
        ref = media.get("schema", {}).get("$ref")
        if ref:
            return ref
    return None


@pytest.mark.xfail(
    strict=True,
    reason="Issue #89: ProfileCreate is not registered in the OpenAPI schema",
)
def test_profile_create_schema_is_documented() -> None:
    spec = app.openapi()
    schemas = spec["components"]["schemas"]
    assert "ProfileCreate" in schemas, (
        "ProfileCreate is missing from components/schemas; the POST /profiles "
        "body is documented via an auto-generated Body_* schema instead."
    )


@pytest.mark.xfail(
    strict=True,
    reason="Issue #89: POST /profiles body does not reference ProfileCreate",
)
def test_profiles_post_references_profile_create() -> None:
    spec = app.openapi()
    ref = _profiles_post_body_ref(spec)
    assert (
        ref == "#/components/schemas/ProfileCreate"
    ), f"Expected POST /profiles body to reference ProfileCreate, got {ref!r}"


@pytest.mark.xfail(
    strict=True,
    reason="Issue #89: field constraints are lost in the generated body schema",
)
def test_profiles_post_body_preserves_field_constraints() -> None:
    spec = app.openapi()
    schemas = spec["components"]["schemas"]
    body = schemas["ProfileCreate"]["properties"]
    # Constraints defined on ProfileCreate must survive into the docs.
    assert _max_length(body["github_username"]) == 255
    assert _max_length(body["portfolio_url"]) == 500


def _max_length(prop: dict) -> int | None:
    """Extract maxLength from a schema property (handles Optional anyOf)."""
    if "maxLength" in prop:
        return prop["maxLength"]
    for variant in prop.get("anyOf", []):
        if "maxLength" in variant:
            return variant["maxLength"]
    return None
