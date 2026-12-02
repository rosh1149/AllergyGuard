# Examiner Challenge Questions & Evidence-Based Responses (50 Questions)

**Audit Date:** 2026-12-02  
**Scope:** Skeptical technical, domain-safety, security, database, and product-level questions grounded in observed repository code and live runtime checks.

---

## A. Architecture, Deployment & Runtime Sync (Q1–Q10)

1. **Q1: How do you know the code in your repository is actually what is running in Docker?**
   - *Evidence:* Pre-remediation inspection showed `allergyguard-backend-1` was at Alembic `0004 (head)` while `backend/migrations/versions/0005_community_intelligence.py` and `backend/app/api/routes/community.py` existed on disk, causing `GET /api/community/discovery` to return `404`.
   - *Realistic Answer:* Container rebuilds are required whenever migrations or new route modules are added; we caught this drift and verified `alembic current` and live endpoints after rebuilding.

2. **Q2: Why did the frontend notification bell fail silently before your fix?**
   - *Evidence:* `frontend/src/api/sync.tsx` (lines 71, 81, 87) and `frontend/src/components/NotificationBell.tsx` (lines 34, 47) passed `"/api/community/..."` into `api()`, which prepends `/api`, producing `/api/api/community/...` `404`s that were caught and swallowed.
   - *Realistic Answer:* Double-prefixing in client API wrappers is a common integration bug when callers mix absolute-prefixed and relative paths; it was fixed and verified against the rebuilt backend.

3. **Q3: Does your WebSocket real-time sync actually work behind Nginx in production/Docker?**
   - *Evidence:* `frontend/nginx.conf` (lines 6–11) originally lacked `proxy_http_version 1.1`, `Upgrade`, and `Connection "upgrade"`, which breaks `/api/ws` upgrades behind Nginx.
   - *Realistic Answer:* Without HTTP/1.1 upgrade headers, Nginx strips WebSocket handshakes. Adding those headers to `location /api/` enables WebSocket proxying.

4. **Q4: What happens if a WebSocket user disconnects or scales to multiple backend workers?**
   - *Evidence:* `backend/app/realtime/manager.py` uses an in-memory `ConnectionManager` (`connect`, `disconnect`, `subscribe`, `unsubscribe`, `broadcast_event`).
   - *Realistic Answer:* An in-memory manager works for a single Uvicorn worker, but multi-worker or multi-instance deployments would require Redis pub/sub or an external broker so broadcasts reach clients on other workers.

5. **Q5: Why does `frontend/nginx.conf` set `proxy_read_timeout 180s`?**
   - *Evidence:* `frontend/nginx.conf` line 10 explicitly comments `# photo analysis can call external services`.
   - *Realistic Answer:* OCR / vision-based photo analysis can exceed Nginx's default 60s timeout; 180s prevents premature `504 Gateway Timeout` responses.

6. **Q6: What happens if PostgreSQL is down when `/api/health` is called?**
   - *Evidence:* `GET /api/health` returned `{"status":"ok","database":"ok"}` when DB was up.
   - *Realistic Answer:* The health endpoint explicitly checks database connectivity rather than returning a static `200 OK`, enabling container orchestration to detect DB outages.

7. **Q7: Are all routes in backend notifications guaranteed to point to valid frontend pages?**
   - *Evidence:* `backend/app/api/routes/community.py` line 889 originally set `link_url="/restaurants"`, which is not a valid customer React route (`/community` or `/check/restaurant`).
   - *Realistic Answer:* Backend-generated `link_url` values were not validated against frontend router definitions; this was corrected to `/community`.

8. **Q8: How does the app handle concurrent ingredient analysis requests?**
   - *Evidence:* 8 concurrent `POST /api/analyze/text` probes completed with `0` errors (`min=230ms`, `median=355ms`, `max=398ms`).
   - *Realistic Answer:* FastAPI async/threaded handling sustained 8 parallel text analyses under 400ms without errors.

9. **Q9: Is there any risk of stale state if two restaurant managers edit a recipe at the same time?**
   - *Evidence:* `backend/app/restaurant/recipes.py::create_version()` sets `is_current=False` across existing versions and inserts `number` without checking `expected_version`.
   - *Realistic Answer:* Yes—unlike `community.py`, `recipes.py::create_version()` lacks optimistic locking, making concurrent recipe updates last-writer-wins.

10. **Q10: Why are there both `/api/indian/*` and `/api/community/*` correction/feedback concepts?**
    - *Evidence:* `indian_platform.py::admin_decide_correction` handles `CommunityCorrection` records, while `community.py` handles community restaurant/product reports and declarations.
    - *Realistic Answer:* The two evolved across iterations: Indian ingredient/dish alias corrections vs. restaurant/product community intelligence. Consolidating moderation workflows is a clear P2 roadmap item.

---

## B. Food-Allergy Safety & Domain Logic (Q11–Q22)

11. **Q11: What is the single biggest safety risk when a user uploads a cropped or blurry ingredient photo?**
    - *Evidence:* Known inherent limitation (`BUG-08`): if OCR reads `"Ingredients"` with `confidence >= 0.6` on a cropped or partially occluded label, the system can output `NOT_LISTED_IN_VERIFIED_RECORDS` instead of warning that the label is incomplete.
    - *Realistic Answer:* OCR cannot prove negative absence on a partial photo. The UI must emphasize manual verification for `NOT_LISTED_IN_VERIFIED_RECORDS`, and future work should add label completeness/truncation heuristics.

12. **Q12: Why does the system use `NOT_LISTED_IN_VERIFIED_RECORDS` instead of saying "Safe"?**
    - *Evidence:* Safety classification nomenclature observed in `assess()` / `BUG-08` audit findings.
    - *Realistic Answer:* Calling an unchecked or unverified item "Safe" creates false medical assurance; stating that no allergen was listed in verified records accurately bounds the claim.

13. **Q13: How do you handle Indian regional ingredient aliases like *hing* (asafoetida)?**
    - *Evidence:* Live probe submitted a duplicate community correction for `hing` (`missing_alias`), returning `200 OK` then `409 Conflict`.
    - *Realistic Answer:* Indian culinary ingredients often have regional names and hidden carriers (e.g., wheat flour in compounded *hing*). Users can submit missing aliases, though auto-propagation on approval is still missing (`BUG-05`).

14. **Q14: When an admin approves a `CommunityCorrection`, does the ingredient dictionary update immediately?**
    - *Evidence:* `indian_platform.py::admin_decide_correction` marks `CommunityCorrection.status="approved"` without updating `IndianIngredient` or `IndianDish` (`BUG-05`).
    - *Realistic Answer:* No—currently approval only changes the ticket status; an admin or seed update is still needed to apply the change to `IndianIngredient`/`IndianDish`.

15. **Q15: What happens if a user submits empty text or a massive 20,000-character paste to `/api/analyze/text`?**
    - *Evidence:* Live boundary tests confirmed empty text and `>10,000`-character payloads return `422 Unprocessable Entity`.
    - *Realistic Answer:* Input length bounds are enforced at schema/API validation level, preventing empty analyses and oversized payload abuse.

16. **Q16: Can a restaurant owner edit a dish recipe without leaving a version trail?**
    - *Evidence:* `backend/app/restaurant/recipes.py::create_version()` creates numbered versions and flips `is_current=False` on prior versions.
    - *Realistic Answer:* Recipe edits append new version rows rather than overwriting prior versions in place, preserving historical versions, though optimistic concurrency (`expected_version`) is missing.

17. **Q17: Does AllergyGuard replace medical advice or an EpiPen?**
    - *Evidence:* Domain safety review (`29_FOOD_ALLERGY_SAFETY_AND_DOMAIN_REVIEW.md`) & `NOT_LISTED_IN_VERIFIED_RECORDS` framing.
    - *Realistic Answer:* No. It is a decision-support screening tool; cross-contamination, undocumented kitchen substitutions, and OCR omissions mean severe allergy sufferers must still verify with manufacturers or kitchen staff.

18. **Q18: How does the system prevent duplicate spam in community ingredient corrections?**
    - *Evidence:* Live duplicate test (`hing`, `missing_alias`) returned `200 OK` on first submission and `409 Conflict` on the second.
    - *Realistic Answer:* Duplicate pending submissions for the same target/type are rejected with `409 Conflict`.

19. **Q19: Are core safety rules `R1`–`R6` preserved across UI and community updates?**
    - *Evidence:* Audit constraint and evaluation suite (`app.evaluation`, 52 cases) verify deterministic `assess()` behavior.
    - *Realistic Answer:* Yes, `assess()` rules `R1`–`R6` remain decoupled from community UI/notification layers and are regression-tested via `python -m app.evaluation`.

20. **Q20: What if a restaurant updates its allergen declaration—how are customers notified?**
    - *Evidence:* `community.py::restaurant_update_declaration` creates notifications (with `link_url` fixed from `/restaurants` to `/community`) and broadcasts via `realtime/manager.py`.
    - *Realistic Answer:* Declaration updates emit real-time WebSocket events and persistent notifications for subscribed/affected users.

21. **Q21: Can a user rely on a community report without moderation?**
    - *Evidence:* Community reports and restaurant declarations go through structured status/moderation flows in `community.py`.
    - *Realistic Answer:* Community reports are surfaced as user-contributed intelligence rather than verified manufacturer facts, and admin moderation controls visibility/status.

22. **Q22: Why is `consent_accepted` needed on community reports?**
    - *Evidence:* `CommunityReportIn.consent_accepted: bool = True` (`community.py:108`) originally defaulted to `True` (`BUG-06`).
    - *Realistic Answer:* Defaulting consent to `True` violates explicit opt-in principles for user-submitted allergy incident/safety reports; requiring explicit `consent_accepted=True` ensures informed submission.

---

## C. Security, Privacy & Access Control (Q23–Q36)

23. **Q23: Can a customer view another restaurant's internal dashboard via ID guessing (IDOR)?**
    - *Evidence:* Live probe: Customer -> `GET /api/restaurants/1` returned `404 Not Found`; Owner -> `GET /api/restaurants/999` returned `404 Not Found`.
    - *Realistic Answer:* Ownership/role checks block unauthorized restaurant access, returning `404` rather than leaking existence.

24. **Q24: Can a customer access `/api/admin/metrics`?**
    - *Evidence:* Live probe: Customer -> `GET /api/admin/metrics` returned `403 Forbidden`.
    - *Realistic Answer:* Admin endpoints enforce role-based access control and reject non-admin tokens with `403`.

25. **Q25: Can a customer enumerate other users' past assessments via `/api/me/assessments/{id}`?**
    - *Evidence:* Live probe: Customer -> `GET /api/me/assessments/99999` returned `404 Not Found`.
    - *Realistic Answer:* Queries scope assessments to the authenticated `user_id`, returning `404` for non-owned or missing IDs.

26. **Q26: Is the Indian ingredient search vulnerable to SQL injection or reflected XSS?**
    - *Evidence:* Live probe: `GET /api/indian/ingredients?q=' OR 1=1--<script>` returned `200 OK` without SQL syntax errors or unhandled 500s.
    - *Realistic Answer:* SQLAlchemy parameterized queries prevent SQL injection, and React escapes rendered text by default.

27. **Q27: How are WebSocket channel subscriptions authorized?**
    - *Evidence:* `backend/app/realtime/manager.py` `subscribe()` validates channel prefixes (`public:*`, `user:{id}`, `role:admin`, `restaurant:{id}`).
    - *Realistic Answer:* Channel subscription is checked against the authenticated user's ID/role/restaurant scope rather than allowing arbitrary channel joins.

28. **Q28: How is the WebSocket authenticated if browsers can't easily set `Authorization` headers on `new WebSocket()`?**
    - *Evidence:* `frontend/src/api/sync.tsx` `wsUrlForToken` connects to `/api/ws?token=...`.
    - *Realistic Answer:* Passing JWT in the query string works across browsers, though query-string tokens can appear in reverse-proxy access logs—short-lived WS tickets are a recommended hardening step.

29. **Q29: What happens if someone guesses or brute-forces an Allergy Passport share token?**
    - *Evidence:* Live probe: invalid passport share token returned `404 Not Found`.
    - *Realistic Answer:* Invalid tokens return `404`; token entropy and optional expiration/revocation protect shared medical profiles.

30. **Q30: Are demo credentials hardcoded for production?**
    - *Evidence:* Demo accounts (`customer@demo.allergyguard.app`, `owner@demo.allergyguard.app`, `admin@demo.allergyguard.app`, `reviewer@demo.allergyguard.app` / `Demo1234!`) exist for local/demo evaluation.
    - *Realistic Answer:* Seeded demo accounts must be disabled or rotated before any public production deployment.

31. **Q31: Why did `CommunityReportIn` have `consent_accepted: bool = True`?**
    - *Evidence:* `backend/app/api/routes/community.py:108`.
    - *Realistic Answer:* It was an oversight during rapid schema implementation; remediated so callers must explicitly pass `consent_accepted: true`.

32. **Q32: Could a malicious user flood `/api/analyze/text` with huge strings?**
    - *Evidence:* Boundary test with `>10,000` chars returned `422 Unprocessable Entity`.
    - *Realistic Answer:* Payload size is capped at 10,000 characters by schema validation, though per-IP/user rate limiting is still recommended for public hosting.

33. **Q33: Does the frontend expose admin routes to regular customers?**
    - *Evidence:* Backend enforces `403` on `/api/admin/metrics` regardless of frontend route navigation.
    - *Realistic Answer:* UI hiding is convenience only; true enforcement happens server-side on every admin API endpoint.

34. **Q34: What happens when a non-existent dish is queried?**
    - *Evidence:* Live probe returned `404 Not Found`.
    - *Realistic Answer:* Clean `404` without stack traces or internal DB details.

35. **Q35: Are there any silent error swallows in the frontend?**
    - *Evidence:* `sync.tsx` and `NotificationBell.tsx` caught `404`s from `/api/api/community/...` without surfacing an error state.
    - *Realistic Answer:* Background polling/notification fetches swallow errors to avoid blocking the main UI, which hid `BUG-01` until network/API auditing caught it.

36. **Q36: How is database state protected during migrations?**
    - *Evidence:* Alembic revisions `0001` through `0005` manage incremental schema changes without dropping existing tables.
    - *Realistic Answer:* Incremental Alembic migrations preserve existing rows when containers are rebuilt without `docker compose down -v`.

---

## D. Data Accuracy, Provenance & UX Quality (Q37–Q50)

37. **Q37: Are all data sources in AllergyGuard verified against live external regulators?**
    - *Evidence:* `28_DATA_ACCURACY_AND_PROVENANCE_AUDIT.md` documents provenance boundaries between curated local datasets, user-submitted corrections, and external lookups.
    - *Realistic Answer:* Curated local records are static/seeded snapshots unless updated; external APIs or user submissions have distinct trust levels.

38. **Q38: Why should an examiner trust the evaluation metrics?**
    - *Evidence:* `backend/app/evaluation.py` runs deterministic test cases (`python -m app.evaluation`) against the actual classification engine.
    - *Realistic Answer:* Deterministic unit/evaluation suites verify rule consistency (`R1`–`R6`), though they do not measure real-world OCR noise on arbitrary camera photos.

39. **Q39: What happens if a restaurant has multiple branches or changes suppliers?**
    - *Evidence:* `recipes.py::create_version()` tracks recipe versions per dish, and `community.py` supports restaurant declarations.
    - *Realistic Answer:* Supplier changes require the restaurant to publish a new recipe version or declaration; AllergyGuard cannot detect unrecorded kitchen changes.

40. **Q40: Why did `NotificationBell` show no notifications even when events existed?**
    - *Evidence:* `BUG-01` (`/api/api/community/notifications` `404`) + `BUG-03` (backend container on `0004` without `community.py`).
    - *Realistic Answer:* Both the un-rebuilt backend container and the double `/api/api/` frontend prefix prevented notifications from loading.

41. **Q41: If a user clicks a restaurant declaration notification, where do they land?**
    - *Evidence:* `BUG-04` (`community.py:889` had `link_url="/restaurants"`).
    - *Realistic Answer:* Before remediation, `/restaurants` was a dead/wrong customer route; after fixing to `/community`, it routes to the Community Intelligence page.

42. **Q42: How does AllergyGuard handle Indian dishes with hidden allergens (e.g., cashews in gravies, ghee/dairy)?**
    - *Evidence:* Indian ingredient & dish endpoints (`/api/indian/ingredients`, `/api/indian/dishes`) + community correction workflow.
    - *Realistic Answer:* It cross-references dish/ingredient records and aliases, but accuracy depends on completeness of the dish composition database.

43. **Q43: Is the community intelligence feature actually necessary, or is it feature bloat?**
    - *Evidence:* Community reports, restaurant declarations, and real-time notifications connect diners, restaurants, and admins.
    - *Realistic Answer:* Crowdsourced incident/alias reporting is valuable for catching unlisted regional ingredients and restaurant changes, provided moderation and provenance labels clearly distinguish unverified reports from verified records.

44. **Q44: Why was Alembic at `0004` when `0005` existed in Git/disk?**
    - *Evidence:* Observed via `docker compose exec backend alembic current` (`0004 (head)`) and `GET /api/community/discovery` (`404`).
    - *Realistic Answer:* The Docker image was built before `0005` and `community.py` were added, and `docker compose up -d --build` had not been re-run.

45. **Q45: What happens if two admins moderate the same report or correction simultaneously?**
    - *Evidence:* `indian_platform.py::admin_decide_correction` and `recipes.py::create_version()` lack optimistic locking, unlike `community.py` which uses `expected_version` checks in places.
    - *Realistic Answer:* Concurrent admin or restaurant writes outside `community.py`'s optimistic-locking paths can overwrite each other.

46. **Q46: Can an unauthenticated visitor browse community discovery?**
    - *Evidence:* `GET /api/community/discovery` was tested both unauthenticated and authenticated (returning `404` pre-rebuild due to `BUG-03`).
    - *Realistic Answer:* Discovery is designed as a public/customer-accessible read endpoint (verified post-rebuild in Phase 12).

47. **Q47: How do you test that frontend TypeScript types match backend schemas?**
    - *Evidence:* `tsc -b && vite build` compiles all TypeScript modules during frontend Docker build.
    - *Realistic Answer:* TypeScript catches compile-time mismatches within the frontend, though runtime API contract tests are needed to catch URL path typos like `/api/api/...`.

48. **Q48: What is the latency profile of text analysis under load?**
    - *Evidence:* 8 concurrent `POST /api/analyze/text` calls: `min=230ms`, `median=355ms`, `max=398ms`, `0` errors.
    - *Realistic Answer:* Sub-400ms worst-case latency under 8 concurrent requests shows the deterministic text pipeline is fast and responsive.

49. **Q49: What is your honest assessment of production readiness right now?**
    - *Evidence:* Core auth, RBAC, text analysis, and evaluation suite work reliably, while community sync had deployment/path/consent bugs (`BUG-01`–`BUG-07`) and OCR partial-label omission (`BUG-08`) remains an inherent domain risk.
    - *Realistic Answer:* Suitable as a strong academic/beta prototype after applying the P0/P1 fixes; requires rate limiting, Redis-backed WS fanout, auto-applied corrections, and OCR completeness checks before high-stakes public production.

50. **Q50: If you could only fix three things before a live demo/grading session, what would they be?**
    - *Evidence:* `BUG-01`, `BUG-02`, `BUG-03`, `BUG-04`, `BUG-06`.
    - *Realistic Answer:* (1) Rebuild/migrate Docker stack to `0005` so `/api/community/*` is live, (2) fix `/api/api/community/...` paths in `sync.tsx` and `NotificationBell.tsx` + Nginx WS headers, and (3) require explicit `consent_accepted` and valid notification `link_url`.
