# SmartHeart Controlled Production Deployment Runbook

This runbook is intentionally fail-closed. Never use `docker compose down -v`.

> **Companion document:** [`DEPLOYMENT_GUIDE.md`](DEPLOYMENT_GUIDE.md) — Thai-language guide covering the same procedure with explanations, plus a question→command lookup table for read-only server inspection, troubleshooting by symptom, and viva preparation. Read that one first if you are inspecting the server rather than shipping a release.
>
> **Note:** the branch name `codex/ai-alignment` below refers to the release this runbook was written for. Substitute the branch and commit actually being released.

## 1. Release candidate gates (local)

1. Work on `codex/ai-alignment` and commit only reviewed project files.
2. Require a clean worktree.
3. Record the current production commit as `PREVIOUS_COMMIT`.
4. Run backend tests, Python compile, Dashboard build, and Flutter analysis.
5. Generate the release manifest:

   ```powershell
   .\deployment\new_release_manifest.ps1 -PreviousCommit <production-commit>
   ```

6. Verify and copy the manifest plus its SHA-256 to protected backup storage.

## 2. Server preflight (read-only)

After fetching the exact release commit, do not merge or pull an unspecified branch tip:

```bash
git fetch origin
git switch --detach <release-commit>
bash smart-heart-backend/deployment/preflight_server.sh <release-commit>
```

The preflight must confirm exact HEAD, clean worktree, `.env`, Dashboard build, compose validity, and current containers. Pin `TIMESCALE_IMAGE`, `NGINX_IMAGE`, and `SMARTHEART_API_IMAGE`; never use `latest`.

## 3. Fresh verified backup

Load `.env` without printing it, then run:

```bash
set -a
. smart-heart-backend/.env
set +a
bash smart-heart-backend/deployment/backup_production.sh
```

Download the new dump/config archive or copy it to separate protected storage. Do not proceed unless `sha256sum -c` passes.

## 4. Build without changing running containers

```bash
cd smartheart-dashboard
npm ci
npm run build
cd ../smart-heart-backend
docker compose --env-file .env -f docker-compose.prod.yml build api
```

With legacy Compose, replace `docker compose` with `docker-compose`.

## 5. Database migration

Migrations are additive and idempotent, but they still require the verified backup:

```bash
set -a
. .env
set +a
bash deployment/migrate_production.sh
```

Run migrations before starting the new API image.

## 6. Controlled service switch

```bash
docker compose --env-file .env -f docker-compose.prod.yml up -d --no-deps api
docker compose --env-file .env -f docker-compose.prod.yml up -d --no-deps nginx
docker compose --env-file .env -f docker-compose.prod.yml ps
```

Do not recreate the database container and do not remove its volume.

## 7. Automated and manual smoke tests

```bash
bash deployment/smoke_production.sh <release-commit>
```

Then manually verify Patient, Doctor, and Caregiver login; an existing session; one new fixture session; processing lifecycle; Normal/PAC/PVC/REFUSED fixtures; signal/beats/analysis/alerts endpoints; and a permission-denial case. Record timestamps and HTTP outcomes without storing tokens or patient data in the release manifest.

## 8. Rollback trigger and procedure

Rollback immediately for unhealthy containers, strict model-load failure, migration error, broken API schema, NaN/Infinity, PVC/PAC mismatch, repeated processing failures, or permission leakage.

1. Stop sending new test uploads.
2. Capture API/Nginx logs and container inspect output.
3. Set `SMARTHEART_API_IMAGE` back to the previous immutable image.
4. Recreate only API and Nginx with `up -d --no-deps`; do not touch DB/volume.
5. Repeat health and existing-session smoke tests.
6. Additive audit columns normally remain. Restore the database dump only when data/schema corruption is confirmed and after explicit approval.

## 9. Completion record

Record release commit, previous commit, manifest SHA-256, backup path/checksum, image references, migration output, smoke results, deployer, UTC deployment time, and rollback decision. Mark the release deployed only after every required check passes.
