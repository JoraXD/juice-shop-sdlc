# Production release and maintenance plan

**Decision on 18 December 2026 — HOLD.** Keep Juice Shop in an isolated lab with synthetic accounts. The reference production system is a hardened storefront derived from the coursework. Never expose the training image or promote it as a fallback. No production service, keys or customer records are required for this exercise. All thresholds below are proposed targets.

## 1. Release authority

| Gate | Owner | Required record | Stop condition |
|---|---|---|---|
| Source | Maintainer | Reviewed commit, pinned upstream, manifest comparison, independent approval on identity and access changes | Unreviewed changes, missing files or unknown source |
| CI | Build engineer | Successful hosted job for the exact revision, lockfile installs, both builds, regression log and digests | A missing runner, skipped check or failed command blocks promotion |
| Security | AppSec | Disposition of scanner findings and diagnostics, reviewed dependencies, passing 24 acceptance criteria against the candidate, protected logs | Any unresolved high risk or any missing scoped criterion |
| Staging | QA lead | Eight browser checks, owner and moderator accounts, migration rehearsal, restore and rollback timing | A functional regression, missing audit data or failed recovery drill |
| Release | Release manager and SRE | Signed image digest, environment diff, change window, previous approved digest and on-call handover | No safe rollback, inadequate telemetry or missing sign-off |

Require the verification job on the protected main branch before merge. Configure protected deployment environments with independent approval and no self-approval. These are control requirements for the future service. The assurance workflow implements verification; the separate staging-cd workflow runs the isolated promotion and rollback drill on a GitHub runner. Neither is a production deployment.

## 2. Prepare a production candidate

1. Remove training routes, challenge state, fixtures, demo accounts, lab secrets, startup data resets and unsupported upload modes. Retire obsolete HTTP destinations. Resolve header, directory exposure and cross-origin configuration findings at the edge. Restrict outbound access and deny parser access to files and networks using operating-system controls.
2. Build from the reviewed source once on an isolated runner. Inventory dependencies and produce a software bill of materials. Review native dependency build scripts separately before allowing them. Review deprecations, scan the final image and sign the digest. The current compile job disables installation scripts and cannot certify a deployable container.
3. Run as a non-root identity with read-only application files, bounded temporary storage, a read-only secret mount and least-privilege service accounts. Terminate TLS at the ingress and restrict databases, telemetry and administrative access to private networks. Store synthetic staging data separately.
4. Replace legacy password hashing with a versioned salted Argon2id scheme. Benchmark costs on production-class hardware. Require a verified reset for inactive and privileged users, migrate active accounts on verified login, then remove the legacy verifier. Provision administrators through a separate authenticated enrollment process, confirm MFA recovery with a second operator and revoke old sessions.
5. Set NODE_ENV=production. Mount a matching RSA pair through JWT_PRIVATE_KEY_PATH and JWT_PUBLIC_KEY_PATH. Assign environment-specific JWT_ISSUER and JWT_AUDIENCE. Inject an independent random ANSWER_HMAC_KEY of at least 32 characters from the secret manager. Re-enroll recovery answers when replacing that key or retire answer-based recovery. Never commit key material. Current signing supports one pair at a time. Drain requests, rotate both files together across all instances, invalidate sessions and require sign-in. Test mismatched-key startup refusal before reopening traffic.
6. Replace process-local session state with a shared revocation-aware store. Migrate reviews to stable owner IDs, quarantine ambiguous legacy matches and make the edit history durable and access-controlled. Compare record counts before and after the migration, including audit entries. Test concurrent updates and restart recovery.
7. Deploy matching backend and browser client versions together. Validate the password-change POST contract, old-client retirement, anonymous basket behavior and successful enrollment in staging. Collect request IDs and sanitized decisions, never passwords, raw tokens, recovery answers or document content.

## 3. Observe and promote

Promote the same signed digest through an isolated staging environment and a canary. Require the QA lead and release manager to record outcomes. Use the preceding 24 hours of healthy traffic as the comparator. Without a trusted baseline or enough samples hold the stage and use a representative synthetic workload in staging.

| Traffic | Minimum observation | Decision |
|---|---|---|
| 5% | 15 minutes and 500 requests | Verify sign-in, session continuity, ownership and review audit delivery |
| 25% | 30 minutes and 2,000 requests | Compare errors and latency, recheck browser purchase path and revocation |
| 100% | 60 minutes of enhanced monitoring | Record final digest, alert status, duty owner and change ticket |

Stop immediately on any confirmed unauthorized disclosure, unauthorized edit, invalid identity acceptance or missing mandatory moderation event. Pause if the 5xx share exceeds 1% for five minutes or p95 latency exceeds twice the baseline for ten minutes. Check sample counts and isolate the changed cohort. For a sustained breach withdraw the canary. Review denials by route and release if the rate is three times the baseline for ten minutes with 20 or more events. Avoid automatic account lockouts based on that signal alone.

## 4. Rollback and incidents

The incident commander acknowledges a suspected security incident within 10 minutes, freezes promotion and assigns a timeline owner. Route traffic to the last independently approved digest only if its schema and key policy remain safe. Otherwise isolate the affected feature or use maintenance mode. Preserve redacted logs and the release manifest, revoke exposed identities and rotate affected keys. Escalate data exposure to the privacy owner for assessment.

Use expand-and-contract migrations and retain backwards compatibility through the rollback window. Take encrypted daily snapshots and capture changes at least every 15 minutes. Restore into an isolated environment first. Compare counts, permissions and event continuity before switching traffic. Target at most 15 minutes of lost writes and 60 minutes to restore safe service. Never restore revoked sessions. If these targets cannot be demonstrated during rehearsal, block the release.

Before recovery, repeat affected access checks and the guest journey, verify alert delivery, then require AppSec and SRE approval. Publish a corrective action record within two business days with owners, due dates and regression IDs.

## 5. Routine maintenance

- On each change, rerun verification and review dependency and configuration differences. Archive signed evidence separately from short-lived Actions artifacts.
- Daily, SRE checks backups, telemetry gaps, availability and unexpected identity failures. Target 99.9% successful service availability over 30 days, measured by synthetic probes from two locations.
- Weekly, AppSec triages advisories and scanner coverage gaps. Assign critical items within 24 hours and target remediation within 72 hours. Document any exception, compensating control, reviewer and expiry.
- Monthly, the service owner reviews access grants, stale sessions and log retention. Keep restricted operational logs for 30 days by default, subject to privacy review and incident holds.
- Quarterly, rehearse restore, signing-key rotation and incident response. Review STRIDE after boundary changes. Record actual detection, recovery and data loss against targets.
