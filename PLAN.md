# Solution plan

**Issue:** API reference doc is missing the POST /profiles request body schema — [#89](https://github.com/ascherj/pathreview/issues/89)

## Understand

**Expected:** The generated OpenAPI docs (Swagger UI at `/docs`, ReDoc at `/redoc`)
should show the request body for `POST /profiles`, backed by the existing
`ProfileCreate` schema — including its field constraints (`github_username`
`max_length=255`, `portfolio_url` `max_length=500`) — so developers know exactly
what to send. This is how `POST /reviews` already behaves via `data: ReviewCreate`.

**Actual:** `create_profile_endpoint` (api/routes/profiles.py:23) declares its body
with raw `Form(default=None)` / `File(default=None)` params typed as bare
`str` / `UploadFile`, and never binds `ProfileCreate`. Confirmed against the
live spec (`app.openapi()`):

- `POST /profiles` references an auto-generated
  `Body_create_profile_endpoint_profiles_post` schema, **not** `ProfileCreate`.
- `ProfileCreate` is **absent** from `components/schemas`.
- The generated body drops all constraints — fields appear as plain `string`
  with no `maxLength`, no optionality/default metadata.

**Root cause:** the route implementation bypasses the `ProfileCreate` Pydantic
model, so FastAPI has nothing rich to document. This is a route-wiring bug, not
merely stale markdown.

## Map

Files I expect to touch:

- `api/routes/profiles.py` — bind `ProfileCreate` to the POST body (the core fix).
- `api/schemas/profile.py` — likely unchanged; may add field `description`s/examples
  so the docs are more informative.
- `tests/integration/test_openapi_profiles.py` — reproduction test already added;
  remove the `xfail` markers once the fix lands (strict xfail will flag XPASS).
- `docs/API.md` — expand the `POST /profiles` line to note the request fields and
  that the body is documented interactively.

## Plan

1. Rewire `create_profile_endpoint` to accept the model as form data:
   `data: Annotated[ProfileCreate, Form()]` alongside `resume_file: UploadFile =
   File(default=None)`. FastAPI 0.139 (installed) supports model-as-form-data, so
   this keeps the `multipart/form-data` contract needed for the file upload while
   binding `ProfileCreate`. Replace the manual `ProfileCreate(...)` construction
   with the injected `data`.
2. Regenerate the spec and confirm `POST /profiles` references `ProfileCreate`,
   that `ProfileCreate` appears in `components/schemas`, and that `max_length`
   constraints survive.
3. Remove the `@pytest.mark.xfail` markers from
   `tests/integration/test_openapi_profiles.py` and confirm the three assertions
   now pass.
4. Update `docs/API.md` to describe the `POST /profiles` request fields.
5. Run the full test suite + `make lint`/typecheck to confirm no regression in the
   create-profile flow.

## Inputs & outputs

- **Input:** the current route signature and the existing `ProfileCreate` schema.
- **Output:** an OpenAPI spec where `POST /profiles` has a request body that
  `$ref`s `ProfileCreate` with its constraints, rendered in Swagger UI / ReDoc.
  No change to the actual HTTP contract (still `multipart/form-data`, same field
  names), so the frontend upload continues to work unchanged.

## Risks & unknowns

- **Does `Annotated[ProfileCreate, Form()]` emit a `$ref` to `ProfileCreate`, or
  inline its properties?** Need to verify in Week 9; if it inlines, I may add an
  explicit `openapi_extra` on the route or register the schema so the test's
  `$ref` assertion holds. Fallback: relax the test to assert the constraints are
  present regardless of ref vs inline.
- **Mixing a Pydantic form model with `UploadFile` in one request** — must confirm
  both still parse at runtime (drive a real `POST /profiles` with a resume file),
  not just that the docs look right.
- **Frontend coupling** — the frontend (frontend/) posts this form; changing param
  names would break it, so I will keep `github_username` / `portfolio_url` /
  `resume_file` exactly as-is.
- The `custom_openapi()` override in api/main.py caches `app.openapi_schema`; tests
  and manual checks must account for the cache (fresh process per check).

## Edge cases

- Request with **no fields at all** (both optional) — must still validate and
  document as optional, not suddenly required.
- Request with **only a resume file** and no github/portfolio — the previous
  behavior must be preserved.
- Field **exceeding `max_length`** — should now surface as a documented 422, and
  the constraint should be visible in the docs.
- Non-PDF/Markdown resume upload — existing 422 path in the route must remain intact.
- Spec generation must not require a live database (it doesn't today — the
  reproduction test calls `app.openapi()` with no DB).
