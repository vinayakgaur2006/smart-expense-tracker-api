# AI Notes

I used Claude (Anthropic) throughout this project. Below is an honest
breakdown of what it generated, what I checked/changed, and where I
overrode its suggestions.

> Note: personalize this file before submitting — swap in your own
> specifics anywhere it says "I" if you want it to reflect exactly how
> you worked, rather than reusing this draft verbatim.

## 1. AI-generated vs. hand-written

- **AI-generated:** the full first draft of `src/app.py` (routes,
  validation function, error handlers) and `tests/test_app.py` (the pytest
  suite). I described the required endpoints (add/list/filter/total/delete)
  from the assignment spec and asked Claude to implement them in Flask.
- **Written/directed by me:**
  - The project structure (`src/` + `tests/` split, app-factory pattern in
    `create_app()`) — I asked for this specifically so each test gets an
    isolated in-memory store instead of sharing global state across tests.
  - The choice of Flask over FastAPI (see "suggestions not used" below).
  - The validation rules to enforce (positive amount, non-empty title,
    strict `YYYY-MM-DD` date format, required-field checks) — I specified
    these; Claude implemented them.
  - The decision to lowercase categories on write so filtering/totaling is
    case-insensitive — this came from testing with mixed-case categories
    and noticing `Food` and `food` were treated as different buckets.
  - The bonus feature choice (monthly summary endpoint) and its response
    shape (`grand_total` + `by_month` array sorted chronologically).

## 2. What I validated, tested, or changed

- Ran the server locally and exercised every endpoint manually with
  `curl` (add, list, filter, get-by-id, update, delete, both total
  endpoints, and the monthly summary) before accepting the generated code.
- Verified error paths explicitly: missing required fields, negative/zero
  amount, non-numeric amount, malformed date, empty title, non-JSON body,
  and 404s on get/update/delete of an unknown id.
- Checked that deleting an expense and then re-fetching it returns 404
  (i.e., the in-memory store isn't stale).
- Changed the original single-file draft (no `src`/`tests` separation) into
  the app-factory pattern specifically so `tests/test_app.py` could spin up
  a fresh `Flask` app per test via a `pytest` fixture, instead of tests
  sharing one global dictionary — the first draft would have made test
  order matter, which I didn't want.
- Ran `pytest` locally and confirmed all tests pass on a clean checkout
  before writing the install/run/test commands into `README.md`, so the
  documented commands are exactly what I ran.

## 3. AI suggestions I decided not to use

- **FastAPI + Pydantic instead of Flask** — Claude's first instinct was to
  reach for FastAPI. I kept it on Flask instead: the assignment doesn't
  need async support or auto-generated OpenAPI docs, and Flask keeps the
  dependency list (and anyone reviewing the code) simpler for a
  small in-memory CRUD API.
- **SQLite persistence as the bonus feature** — Claude suggested adding a
  real database layer. I picked the monthly-summary endpoint instead,
  since the assignment caps the bonus at one item and persistence felt
  like a bigger scope change than the assignment was asking for.
- **Broader/looser input validation** ("just accept whatever and coerce
  types") — I asked Claude to make validation stricter (reject `amount` as
  a string even if numeric-looking, require exact `YYYY-MM-DD`) because I'd
  rather fail loudly on bad input than silently store malformed data.
