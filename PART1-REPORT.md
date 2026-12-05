# Part 1 — Takeoff Pipeline Investigation

## Executive summary

I investigated five defects affecting result correctness, job completion, cache identity, sheet labeling, and concurrency configuration.

The existing test suite passed before the investigation, but targeted regression tests exposed defects that the original suite did not cover. I added tests that reproduce the observed failure conditions and verified that they pass after the fixes.

The full test suite now passes: `37 passed`.

## Findings and fixes

### 1. Duplicate page results after progress publishing failures

**Symptom:** A page could be measured and stored, then a progress event could fail. The scheduler retried the page. Because each retry used a different receipt and the database only enforced receipt uniqueness, the same job/page could be stored more than once.

**Evidence before fix:**
- A targeted test stored the same `(job_id, page_no)` with two different receipts.
- The original implementation returned `True` for the second insert, demonstrating that a duplicate was accepted.
- A 120-page run reported 122 measured pages and 28,037.59 sq ft; another run reported 124 measured pages and 28,300.49 sq ft.

**Fix:**
- Added a unique database index on `(job_id, page_no)`.
- Added migration 6 to create that index.
- Added a regression test proving a second receipt for the same job/page is not stored.

**Migration limitation:** Migration 6 fails safely if legacy duplicate rows already exist. It preserves those rows and leaves the schema version at 5. Existing duplicates need an explicit audit and reconciliation before this migration can succeed on an affected database. The migration does not silently delete customer data.

**Remaining concern:** Progress publishing can still trigger a page retry after the measurement has been stored. The uniqueness constraint prevents duplicate result rows, but it does not eliminate the extra work or retry latency. A durable outbox or best-effort progress event design should be evaluated separately.

### 2. Jobs could remain stuck when pages permanently failed

**Symptom:** Completion logic considered a job settled only when `pages_done == total_pages`. A job with all pages either completed or permanently failed could therefore remain unsettled.

**Evidence before fix:** A regression test with three total pages, two completed pages, and one failed page returned false from the original completion check.

**Fix:** A job is now settled when `pages_done + pages_failed == total_pages`.

**Remaining concern:** This assumes terminal page counters are not overcounted. Counter behavior under duplicate dispatch or concurrent permanent-failure handling remains worth testing.

### 3. Cache fingerprint omitted drawing scale

**Symptom:** Jobs with the same sheet size and page count but different drawing scales could share a fingerprint, even though scale affects measurements.

**Evidence before fix:** A regression test built jobs at scales 48 and 96 and found identical fingerprints (`c5c497bf66c8ceed`).

**Fix:** Included drawing scale in the fingerprint calculation and added a test requiring different scales to produce different fingerprints.

**Remaining concern:** The memo key also includes page number. If a cover sheet is inserted and page positions shift, cache reuse may be reduced even when the underlying drawing sheet is unchanged. This needs a separate investigation into stable sheet identity.

### 4. Sheet labels collided at series boundaries

**Symptom:** The original sheet-label calculation produced invalid or repeated labels at series boundaries.

**Evidence before fix:** A regression test covering pages 99, 100, and 199 exposed a duplicate label at the boundary.

**Fix:** Changed the calculation to use one-based sheet numbers and 99 sheets per series. Verified examples include:
- Page 1 → A-01
- Page 99 → A-99
- Page 100 → B-01
- Page 150 → B-51
- Page 199 → C-01

**Assumption to confirm:** The original code's `SHEETS_PER_SERIES = 100` conflicted with its documented example that page 150 should be B-51. I chose 99 sheets per series to preserve that explicit example and produce unique labels. The intended customer numbering convention should be confirmed.

### 5. Shared concurrency configuration was read from the wrong section

**Symptom:** The configuration set `shared_gate = true` under `[vision]`, but the flag loader read it from `[flags]`. The shared gate was therefore disabled despite the configuration.

**Evidence before fix:** A configuration test asserting that the shared gate was enabled failed against the original implementation.

**Fix:** Read `shared_gate` from the `[vision]` section. Added tests for configuration loading and shared gate selection.

**Important limitation:** The current in-process shared semaphore is shared only within one Python process. Separate Lambda execution environments can each have their own semaphore. This does not enforce an account-wide limit across processes or environments.

## Runtime observations

Two original 120-page runs produced:
- 122 measured pages, 28,037.59 sq ft, and `stuck` status; elapsed 20.01 seconds.
- 124 measured pages, 28,300.49 sq ft, and `stuck` status; elapsed 20.02 seconds.

After the fixes, an observed 120-page run produced:
- 119 measured pages, 26,931.02 sq ft, and `complete` status; elapsed 0.08 seconds.

These runs used different job IDs and encountered different injected failures. They are observations, not a controlled benchmark. The corrected result count is consistent with one page failing rather than duplicate result rows being counted. The elapsed-time difference should not be interpreted as a guaranteed performance improvement.

## Ruled out / not established

- The original full test suite passing did not establish correctness; it lacked coverage for the failure cases described above.
- The green dashboards alone do not prove that result rows are unique or that all pages reached a terminal state.
- The observed runtime difference does not establish a controlled performance benchmark.
- The local shared semaphore does not establish an account-wide concurrency limit across Lambda environments.
- I did not modify `takeoff/services/vision.py`, as required.
- I did not treat disabling memoization, progress events, or feature flags as a fix.

## Customer-success note

We investigated the reported takeoff discrepancies and intermittent slow runs. We found that retrying a page after a progress-event failure could store that page's measurement more than once. We also found issues in job completion handling, drawing-scale cache identity, sheet numbering, and shared concurrency configuration.

We added regression tests and corrected these behaviors without changing the vision service. The full test suite passes with 37 tests.

We are treating historical duplicate records and distributed concurrency as separate follow-up items. Existing duplicate records require review before the new database uniqueness migration can be applied, and the local concurrency gate does not by itself enforce a global limit across separate execution environments.

## Confidence, unknowns, and next investigation

**Confidence:** High that the five code/configuration defects described above are reproduced by targeted regression tests and corrected by the committed changes.

**Unknowns:**
- Whether production databases already contain duplicate `(job_id, page_no)` rows.
- Whether the intended sheet series convention is 99 or 100 sheets.
- Whether production concurrency is enforced by a distributed token/lease mechanism outside this local repository.
- Whether page-number-based memo identity causes avoidable cache misses when sheets move.

**Next investigation:**
1. Audit existing result data for duplicate job/page pairs before applying migration 6.
2. Verify the production distributed concurrency implementation across execution environments.
3. Confirm the sheet numbering convention with the product owner.
4. Test memo identity when a cover sheet is inserted or page order changes.

**Observation that would change this diagnosis:** If production traces show that duplicate result rows are not associated with progress-publish retries, I would revisit the retry and persistence sequence and investigate other duplicate-dispatch paths.
