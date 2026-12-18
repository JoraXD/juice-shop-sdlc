# Staging CD drill (GitHub Actions)

`.github/workflows/staging-cd.yml` runs on `workflow_dispatch` and on pushes to `cd/**` or the workflow file itself. On a Linux runner it checks out the pinned upstream commit, applies the overlay, restores the two closing code-snippet markers, builds the patched image with `cd/Dockerfile`, and starts `cd/cd_drill.py run`. The controller listens only on 127.0.0.1 and promotes the candidate only after a successful health and login-injection probe. It also checks a bad release and a kill-and-rollback sequence.

The job uploads the controller output as the `staging-cd-<run-id>` artifact. It is an isolated test environment, not a production deployment.

First successful staging run: [50339475840](https://github.com/JoraXD/juice-shop-sdlc/actions/runs/50339475840), commit 4b19f85, 18 December 2026. The run's summary, logs and probe JSON are copied under `report/github-actions-staging-cd-50339475840/`.

Measured on that run: previous slot ready 8.59 s, candidate ready 3.29 s, rollback 3.25 s after two failed health checks (failCount 2). The candidate image rebuilt in the run had digest `sha256:1bc7c44ba097173bbcd6d7bb444ab2c7890fa69816fed0408e3d46b35f4c6086`. Profiles of the separate local run remain under `report/REGENERATED-EVIDENCE-RU.md`.
