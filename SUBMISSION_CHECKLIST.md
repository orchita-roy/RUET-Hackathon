# Submission Checklist and Video Outline

## Manual submission steps

- [ ] Create a new GitHub repository created after problem release.
- [ ] Review `git status`; commit the tested workspace; push it.
- [ ] Deploy that exact commit with one Uvicorn worker.
- [ ] Verify public HTTPS `GET /health` and replay Night 0 against the public base URL.
- [ ] Run a concurrent 30-request smoke test against the deployment.
- [ ] Record base URL, repository URL, and deployed commit hash.
- [ ] Give the organizer account repository access if the repository is private.
- [ ] Submit before the lock time and make no later changes/redeploys.
- [ ] Keep the API online and unchanged for the stricter organizer-required availability period.

## Suggested explanation video (about 2-3 minutes)

1. **Contract:** two FastAPI routes, manual contract validation, exact errors.
2. **Sequencer:** isolated per-session queues, monotonic 1500 ms gap handling, immediate wake, cached duplicates.
3. **Compiler:** safe English-to-AST mapping from the official wording conventions and keyword table; no `eval` or runtime AI call.
4. **Facts:** complete historical event history, eight built-ins, 49 concrete feature/window keywords, strict missing/type semantics.
5. **Ledger:** ordered frozen/funds/rules/capacity/freeze pipeline, holds, internal transfers, verdict release/capture, confirmed fraud.
6. **Verification:** Night 0 concurrent replay, operator/feature registry tests, validation, ledger, isolation, and rush-hour concurrency.
7. **Deployment:** Docker, provider `PORT`, stable HTTPS, single worker because state is process-local.
