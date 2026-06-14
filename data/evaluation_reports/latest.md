# PROMETHEUS Evaluation Report
_Generated 2026-06-07 11:42 UTC_

## Aggregate Metrics

- **Test cases run:** 16
- **Average overall score:** 26.6/100
- **Category accuracy:** 0.0%
- **Severity accuracy:** 31.2%
- **File recall (right file in top candidates):** 93.8%
- **Fix relevance (proposed fix type acceptable):** 0.0%
- **Postmortem quality (mentions expected terms):** 0.0%
- **Avg latency per case:** 0.31s
- **Cases with runtime errors:** 16

## Per-Case Results

| Case | Score | Cat | Sev | File | Fix | PM | Latency |
|------|-------|-----|-----|------|-----|----|---------| 
| `flask_session_keyerror` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.84s |
| `flask_blueprint_register` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.32s |
| `flask_request_context` | **10** | ❌ | ✅ | ❌ | ❌ | ❌ | 0.27s |
| `flask_json_decode` | **35** | ❌ | ✅ | ✅ | ❌ | ❌ | 0.27s |
| `cli_unknown_command` | **35** | ❌ | ✅ | ✅ | ❌ | ❌ | 0.28s |
| `generic_payment_keyerror` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.28s |
| `deprecation_warning` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.28s |
| `dev_only_import_error` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.3s |
| `info_log_throttle` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.28s |
| `flask_url_routing` | **35** | ❌ | ✅ | ✅ | ❌ | ❌ | 0.25s |
| `celery_background_job` | **35** | ❌ | ✅ | ✅ | ❌ | ❌ | 0.27s |
| `oom_kill` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.27s |
| `db_connection_pool` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.28s |
| `env_var_missing` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.26s |
| `auth_token_validation` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.25s |
| `redis_cache_down` | **25** | ❌ | ❌ | ✅ | ❌ | ❌ | 0.26s |

## Case Details

### `flask_session_keyerror` — KeyError accessing missing session attribute  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/ctx.py, src/flask/ctx.py, src/flask/sessions.py, src/flask/views.py, src/flask/views.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99807, Requested 636. Please try again in 6m22.752s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99806, Requested 510. Please try again in 4m33.024s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99806, Requested 718. Please try again in 7m32.736s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99806, Requested 1094. Please try again in 12m57.599999999s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99806, Requested 1022. Please try again in 11m55.392s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `flask_blueprint_register` — AttributeError on Blueprint registration  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/sansio/blueprints.py, src/flask/sansio/app.py, src/flask/sansio/blueprints.py, src/flask/sansio/blueprints.py, src/flask/sansio/scaffold.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99806, Requested 571. Please try again in 5m25.728s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99806, Requested 462. Please try again in 3m51.552s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99806, Requested 737. Please try again in 7m49.152s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99806, Requested 1189. Please try again in 14m19.68s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99806, Requested 1021. Please try again in 11m54.528s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `flask_request_context` — RuntimeError working outside request context  (10/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/ctx.py, src/flask/config.py, src/flask/ctx.py, src/flask/app.py, src/flask/ctx.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99806, Requested 575. Please try again in 5m29.184s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 455. Please try again in 3m44.64s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 715. Please try again in 7m29.28s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 1054. Please try again in 12m22.176s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 1014. Please try again in 11m47.616s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `flask_json_decode` — JSON decode error in API endpoint  (35/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/templating.py, src/flask/testing.py, src/flask/cli.py, src/flask/json/provider.py, src/flask/json/provider.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 577. Please try again in 5m30.048s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 477. Please try again in 4m3.648s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 733. Please try again in 7m44.832s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 1089. Please try again in 12m52.416s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 1050. Please try again in 12m18.72s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `cli_unknown_command` — Flask CLI failing on unknown command  (35/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/cli.py, src/flask/cli.py, src/flask/cli.py, src/flask/app.py, src/flask/app.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 564. Please try again in 5m18.816s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 467. Please try again in 3m55.008s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 667. Please try again in 6m47.808s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 1180. Please try again in 14m11.04s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 993. Please try again in 11m29.472s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `generic_payment_keyerror` — Payment processing KeyError (similar to past Stripe incident)  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/app.py, src/flask/app.py, src/flask/helpers.py, src/flask/debughelpers.py, src/flask/debughelpers.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99805, Requested 594. Please try again in 5m44.736s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 470. Please try again in 3m56.736s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 655. Please try again in 6m36.576s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 1049. Please try again in 12m16.992s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 989. Please try again in 11m25.151999999s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `deprecation_warning` — Deprecated API warning in logs  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/json/__init__.py, src/flask/json/__init__.py, src/flask/json/__init__.py, src/flask/json/tag.py, src/flask/json/tag.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 542. Please try again in 4m58.944s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 426. Please try again in 3m18.72s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 707. Please try again in 7m21.504s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 1178. Please try again in 14m8.448s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 1016. Please try again in 11m48.48s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `dev_only_import_error` — Dev-only import error in test runner  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/helpers.py, src/flask/helpers.py, src/flask/helpers.py, src/flask/helpers.py, src/flask/cli.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 566. Please try again in 5m19.68s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 477. Please try again in 4m2.784s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 700. Please try again in 7m15.456s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 1007. Please try again in 11m40.704s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 1012. Please try again in 11m45.024s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `info_log_throttle` — Recoverable retry logging  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/sessions.py, src/flask/sessions.py, src/flask/sessions.py, src/flask/sessions.py, src/flask/ctx.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99804, Requested 515. Please try again in 4m35.616s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 470. Please try again in 3m55.872s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 716. Please try again in 7m28.416s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 1029. Please try again in 11m58.848s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 1007. Please try again in 11m39.839999999s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `flask_url_routing` — URL routing rule duplication warning  (35/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/sansio/scaffold.py, src/flask/sansio/scaffold.py, src/flask/debughelpers.py, src/flask/views.py, src/flask/app.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 563. Please try again in 5m16.224s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 482. Please try again in 4m6.24s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 739. Please try again in 7m48.288s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 1051. Please try again in 12m17.856s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 983. Please try again in 11m19.104s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `celery_background_job` — Background job retry exhausted  (35/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/helpers.py, src/flask/helpers.py, src/flask/helpers.py, src/flask/app.py, src/flask/debughelpers.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 579. Please try again in 5m30.048s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 458. Please try again in 3m45.504s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 726. Please try again in 7m37.056s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 1113. Please try again in 13m11.424s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 995. Please try again in 11m29.472s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `oom_kill` — Out of memory kill in production  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/app.py, src/flask/ctx.py, src/flask/sansio/app.py, src/flask/sansio/app.py, src/flask/helpers.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 549. Please try again in 5m4.128s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99803, Requested 467. Please try again in 3m53.28s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 732. Please try again in 7m41.376s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 1167. Please try again in 13m57.216s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 1012. Please try again in 11m43.295999999s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `db_connection_pool` — Database connection pool exhausted  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/ctx.py, src/flask/wrappers.py, src/flask/wrappers.py, src/flask/helpers.py, src/flask/sessions.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 594. Please try again in 5m42.144s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 494. Please try again in 4m15.744s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 705. Please try again in 7m18.048s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 1056. Please try again in 12m21.312s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 949. Please try again in 10m48.864s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `env_var_missing` — Missing required environment variable  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/cli.py, src/flask/cli.py, src/flask/cli.py, src/flask/app.py, src/flask/sansio/scaffold.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 554. Please try again in 5m7.584s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 498. Please try again in 4m19.2s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 699. Please try again in 7m12.864s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 1172. Please try again in 14m1.536s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 1005. Please try again in 11m37.248s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `auth_token_validation` — Auth token validation crashing  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/helpers.py, src/flask/debughelpers.py, src/flask/cli.py, src/flask/sansio/blueprints.py, src/flask/app.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 553. Please try again in 5m6.72s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 490. Please try again in 4m12.287999999s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 730. Please try again in 7m39.648s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99802, Requested 1063. Please try again in 12m27.36s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99801, Requested 1055. Please try again in 12m19.584s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

### `redis_cache_down` — Redis cache cluster unreachable  (25/100)

- Detected category: `unknown`
- Detected severity: `medium`
- Suggested fix type: ``
- Candidate files (top 5): src/flask/debughelpers.py, src/flask/debughelpers.py, src/flask/helpers.py, src/flask/debughelpers.py, src/flask/wrappers.py

**Errors:**
- agent_1: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99801, Requested 532. Please try again in 4m47.712s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_2: LLM ranking failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99801, Requested 437. Please try again in 3m25.632s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_4: LLM pattern match failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99801, Requested 727. Please try again in 7m36.192s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_5: LLM call failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99801, Requested 1014. Please try again in 11m44.16s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}
- agent_6: LLM failed — Error code: 429 - {'error': {'message': 'Rate limit reached for model `llama-3.3-70b-versatile` in organization `org_01kjzf69dpe9nth71ypnhyrna9` service tier `on_demand` on tokens per day (TPD): Limit 100000, Used 99801, Requested 1009. Please try again in 11m39.839999999s. Need more tokens? Upgrade to Dev Tier today at https://console.groq.com/settings/billing', 'type': 'tokens', 'code': 'rate_limit_exceeded'}}

---

_This report is auto-generated by `scripts/run_evaluation.py`._
_Scores reflect what PROMETHEUS actually produced on these inputs — no fudging._