## Week 7 — Issue selection

**Issue link:** https://github.com/ascherj/pathreview/issues/89#issuecomment-5027875743

**Issue title:** API reference doc is missing the POST /profiles request body schema
 #89

**Tier:** [X] Tier 1  [ ] Tier 2  [ ] Tier 3

**Problem summary:**
Currently, there is no API documentation to display the data structure for the endpoint used to create new user profiles. Because of this, developers using the API cannot see the expected request format, even though the data requirements are already defined within the schemas folder. A successful fix will properly connect the profile schema to the POST /profiles route definition in the routes folder so that it successfully shows in the generated API docs. Once resolved, the documentation will accurately guide users on exactly what fields they need to send to the underlying core services when creating a new profile.

**Branch name:** fix/89-api-reference-doc-missing 

**Setup confirmation:** [X] App runs locally at localhost:5173

**Cohort ledger:** [X] Issue added to cohort ledger


## Week 8 — Reproduction & solution planning

**Reproduction commit link:** https://github.com/ThomasH07/pathreview/commit/c2f931fe2d3fe2456189526fa02df7fa331e21fc

**Reproduction summary:**
I generated the live OpenAPI spec with `app.openapi()` and added a reproduction
test (`tests/integration/test_openapi_profiles.py`). It confirms that `POST
/profiles` references an auto-generated `Body_create_profile_endpoint_profiles_post`
schema instead of `ProfileCreate` — `ProfileCreate` is entirely absent from
`components/schemas`, and its `max_length` constraints are dropped — because the
route uses raw `Form(...)`/`File(...)` params rather than binding the schema.

**PLAN.md link:** https://github.com/ThomasH07/pathreview/blob/fix/89-api-reference-doc-missing/PLAN.md

**Walkthrough video (recommended):** _(not recorded)_

**Blockers or open questions:**
Need to confirm in Week 9 that `Annotated[ProfileCreate, Form()]` emits a `$ref`
to `ProfileCreate` (vs. inlining its properties) while still accepting the
`resume_file` upload in the same `multipart/form-data` request.
