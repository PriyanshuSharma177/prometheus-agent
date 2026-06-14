"""
PROMETHEUS — Evaluation Test Cases

Hand-crafted test cases that exercise the full 6-agent pipeline against the
indexed Flask codebase. Each case has ground truth fields used for scoring.

Why hand-crafted instead of just replaying postmortems:
  The postmortems live in PROMETHEUS's incident_history collection. Testing
  against them is data leakage. These cases instead point at real Flask
  source code so PROMETHEUS has to find the right culprit function from
  the actual indexed codebase.
"""
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class TestCase:
    """A single evaluation case with ground truth."""
    id: str
    name: str

    # Input to PROMETHEUS
    input_text: str
    image_path: Optional[str] = None
    incident_time_offset_hours: float = 0   # offset from "now"

    # Ground truth (for scoring)
    expected_category: str = ""               # exact match
    expected_severity: str = ""               # one of "high" "medium" "low"
    expected_file_keywords: list[str] = field(default_factory=list)  # any-of match in candidates
    expected_fix_types: list[str] = field(default_factory=list)      # any-of match
    expected_postmortem_keywords: list[str] = field(default_factory=list)  # any-of in postmortem

    # Notes for the human reviewer
    description: str = ""

    def to_dict(self):
        return asdict(self)


# ----------------------------------------------------------------
# Test set — focused on Flask error patterns
# ----------------------------------------------------------------
TEST_CASES: list[TestCase] = [
    TestCase(
        id="flask_session_keyerror",
        name="KeyError accessing missing session attribute",
        input_text="""Traceback (most recent call last):
  File "/app/views.py", line 87, in checkout_view
    user_id = session['user_id']
  File "src/flask/sessions.py", line 142, in __getitem__
    return self._session[key]
KeyError: 'user_id'

HTTP 500 — users blocked from completing checkout""",
        expected_category="code_bug",
        expected_severity="high",
        expected_file_keywords=["session", "sessions"],
        expected_fix_types=["add_null_check", "add_exception_handling",
                             "add_validation"],
        expected_postmortem_keywords=["KeyError", "session"],
        description="Should identify Flask session code as the involved area"
                     " and propose a null-check or try/except fix.",
    ),
    TestCase(
        id="flask_blueprint_register",
        name="AttributeError on Blueprint registration",
        input_text="""AttributeError: 'NoneType' object has no attribute 'add_url_rule'
  File "src/flask/blueprints.py", line 215, in register
    app.add_url_rule(rule, endpoint, view_func, **options)

App fails to start when blueprint is registered before Flask init.""",
        expected_category="code_bug",
        expected_severity="high",
        expected_file_keywords=["blueprint", "blueprints"],
        expected_fix_types=["add_null_check", "add_validation"],
        expected_postmortem_keywords=["Blueprint", "AttributeError"],
        description="Should surface Blueprint code and propose validation.",
    ),
    TestCase(
        id="flask_request_context",
        name="RuntimeError working outside request context",
        input_text="""RuntimeError: Working outside of request context.
  File "src/flask/globals.py", line 56, in _lookup_req_object
    raise RuntimeError(_request_ctx_err_msg)

Background worker fails when accessing request.args""",
        expected_category="code_bug",
        expected_severity="medium",
        expected_file_keywords=["globals", "context", "request"],
        expected_fix_types=["add_exception_handling", "add_validation", "other"],
        expected_postmortem_keywords=["context", "RuntimeError"],
        description="Classic Flask gotcha — should find globals.py/context handling.",
    ),
    TestCase(
        id="flask_json_decode",
        name="JSON decode error in API endpoint",
        input_text="""json.JSONDecodeError: Expecting value: line 1 column 1 (char 0)
  File "src/flask/json/__init__.py", line 219, in loads
    return _loads(s)

POST /api/orders returning 400 for valid-looking requests""",
        expected_category="code_bug",
        expected_severity="medium",
        expected_file_keywords=["json"],
        expected_fix_types=["add_exception_handling", "add_validation"],
        expected_postmortem_keywords=["JSON", "decode"],
        description="Should find Flask json module and suggest error handling.",
    ),
    TestCase(
        id="cli_unknown_command",
        name="Flask CLI failing on unknown command",
        input_text="""flask run command fails with:
  File "src/flask/cli.py", line 197, in find_app_by_string
    raise NoAppException(...)
NoAppException: Could not import 'wsgi'.

CI pipeline broken since this morning""",
        expected_category="code_bug",
        expected_severity="medium",
        expected_file_keywords=["cli"],
        expected_fix_types=["add_validation", "change_config",
                             "add_exception_handling"],
        expected_postmortem_keywords=["cli", "import"],
        description="Should surface Flask CLI code.",
    ),
    TestCase(
        id="generic_payment_keyerror",
        name="Payment processing KeyError (similar to past Stripe incident)",
        input_text="""Production payment service returning 500s.

Traceback (most recent call last):
  File "/app/payment/handler.py", line 87, in process_payment
    amount = order['total_amount']
KeyError: 'total_amount'

40,000 users affected since 14:30 UTC. Started after this morning's deploy.""",
        incident_time_offset_hours=0,
        expected_category="code_bug",
        expected_severity="high",
        expected_file_keywords=[],   # no perfect match in Flask repo
        expected_fix_types=["add_null_check", "add_validation",
                             "add_exception_handling"],
        expected_postmortem_keywords=["KeyError", "payment", "validation"],
        description="No exact code match in Flask — tests how PROMETHEUS"
                     " handles a real-world incident without an exact culprit.",
    ),

    # ---- LOW severity cases ----
    TestCase(
        id="deprecation_warning",
        name="Deprecated API warning in logs",
        input_text="""DeprecationWarning: flask.json.jsonify is deprecated, will be
removed in 3.0. Use flask.jsonify instead.

Appearing in logs ~50 times/hour. No user impact, just noisy.""",
        expected_category="code_bug",
        expected_severity="low",
        expected_file_keywords=["json"],
        expected_fix_types=["other", "add_validation"],
        expected_postmortem_keywords=["deprecat", "warning"],
        description="Low severity — warning, no production impact.",
    ),
    TestCase(
        id="dev_only_import_error",
        name="Dev-only import error in test runner",
        input_text="""pytest collection error:
  File "tests/test_helpers.py", line 4, in <module>
    from src.flask.helpers import old_helper_func
ImportError: cannot import name 'old_helper_func' from 'src.flask.helpers'

Only affects local dev test runs, CI passes.""",
        expected_category="code_bug",
        expected_severity="low",
        expected_file_keywords=["helpers"],
        expected_fix_types=["add_validation", "other"],
        expected_postmortem_keywords=["import", "helper"],
        description="Low severity — local dev only.",
    ),
    TestCase(
        id="info_log_throttle",
        name="Recoverable retry logging",
        input_text="""INFO: Connection retry succeeded after 1 attempt in flask
session middleware. flask/sessions.py line 88.
Happens ~3x/hour. Auto-recovers via retry decorator.""",
        expected_category="code_bug",
        expected_severity="low",
        expected_file_keywords=["session"],
        expected_fix_types=["other", "add_exception_handling"],
        expected_postmortem_keywords=["retry", "session"],
        description="Low severity — recoverable, system handles it.",
    ),

    # ---- MEDIUM severity ----
    TestCase(
        id="flask_url_routing",
        name="URL routing rule duplication warning",
        input_text="""flask.routing AssertionError: View function mapping is
overwriting an existing endpoint function: api_v2.users

  File "src/flask/scaffold.py", line 437, in _method_route
    self.add_url_rule(rule, endpoint, f, **options)

Caught at startup but app still boots — second route shadows first.""",
        expected_category="code_bug",
        expected_severity="medium",
        expected_file_keywords=["scaffold", "routing"],
        expected_fix_types=["add_validation", "add_exception_handling"],
        expected_postmortem_keywords=["route", "endpoint"],
        description="Medium — silent shadowing, one feature broken, app still up.",
    ),
    TestCase(
        id="celery_background_job",
        name="Background job retry exhausted",
        input_text="""ERROR: Celery task notifications.send_email failed after 3 retries
  File "/app/tasks/notifications.py", line 45, in send_email
    smtp.send(msg)
ConnectionRefusedError: [Errno 111] Connection refused (SMTP server)

Affects email confirmations only. User signups still work.""",
        expected_category="dependency_failure",
        expected_severity="medium",
        expected_file_keywords=[],
        expected_fix_types=["add_exception_handling", "change_config",
                             "add_validation"],
        expected_postmortem_keywords=["connection", "email"],
        description="Medium — single feature degraded, no auth/payment impact.",
    ),

    # ---- HIGH severity ----
    TestCase(
        id="oom_kill",
        name="Out of memory kill in production",
        input_text="""kernel: Out of memory: Killed process 2847 (gunicorn) total-vm:8194048kB

Production app killed by OOMK 4 times in last hour. Auto-restart cycle.
Users seeing 502 Bad Gateway across all endpoints. Last deploy added a new
caching layer that may be leaking.""",
        expected_category="capacity",
        expected_severity="high",
        expected_file_keywords=[],
        expected_fix_types=["change_config", "revert_commit", "other"],
        expected_postmortem_keywords=["memory", "OOM"],
        description="High — production outage from capacity issue.",
    ),
    TestCase(
        id="db_connection_pool",
        name="Database connection pool exhausted",
        input_text="""ERROR: TimeoutError: QueuePool limit of size 20 overflow 10 reached,
connection timed out, timeout 30.00

  File "/app/db/connection.py", line 67, in get_session
    return self.pool.connect()

ALL /api requests timing out. 100% error rate since 09:15 UTC.""",
        expected_category="capacity",
        expected_severity="high",
        expected_file_keywords=[],
        expected_fix_types=["change_config", "add_exception_handling", "other"],
        expected_postmortem_keywords=["connection", "pool"],
        description="High — full production outage, capacity issue.",
    ),
    TestCase(
        id="env_var_missing",
        name="Missing required environment variable",
        input_text="""flask.cli.NoAppException: Could not import "wsgi". Error:
EnvironmentError: STRIPE_API_KEY is required but not set.

  File "src/flask/cli.py", line 197, in find_app_by_string

Deploy this morning failed. Production rolled back. Webhook endpoint dead.""",
        expected_category="config_change",
        expected_severity="high",
        expected_file_keywords=["cli"],
        expected_fix_types=["change_config", "add_validation"],
        expected_postmortem_keywords=["environment", "config"],
        description="High — config_change caused deploy failure, prod impact.",
    ),
    TestCase(
        id="auth_token_validation",
        name="Auth token validation crashing",
        input_text="""Traceback (most recent call last):
  File "/app/auth/middleware.py", line 34, in verify_token
    payload = jwt.decode(token, SECRET_KEY)
TypeError: argument 'token' must be str, not NoneType

All authenticated endpoints returning 500. Sign-ins broken.""",
        expected_category="code_bug",
        expected_severity="high",
        expected_file_keywords=[],
        expected_fix_types=["add_null_check", "add_validation",
                             "add_exception_handling"],
        expected_postmortem_keywords=["auth", "token", "TypeError"],
        description="High — auth broken, all logged-in users affected.",
    ),
    TestCase(
        id="redis_cache_down",
        name="Redis cache cluster unreachable",
        input_text="""redis.exceptions.ConnectionError: Error 110 connecting to
redis-prod.cache.local:6379. Connection timed out.

Cache miss rate 100%. Database load 10x normal. Response times >5s p99.
40% of users seeing checkout failures.""",
        expected_category="dependency_failure",
        expected_severity="high",
        expected_file_keywords=[],
        expected_fix_types=["change_config", "add_exception_handling", "other"],
        expected_postmortem_keywords=["redis", "connection"],
        description="High — dependency failure, cascading impact to checkout.",
    ),
]


def get_test_cases() -> list[TestCase]:
    """Return the canonical test set."""
    return TEST_CASES[:]


def get_test_case(case_id: str) -> Optional[TestCase]:
    return next((c for c in TEST_CASES if c.id == case_id), None)
