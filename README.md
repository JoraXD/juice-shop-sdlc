# Juice Shop SDLC · v20.2.0

This repository contains the changed application files under overlay, a source-integrity manifest, and a GitHub Actions workflow. The upstream training project stays at commit 5658473cf8814459bf89000ce373b20ed0b4eb37. Its unrelated workflows and training data are not republished here.

Use a clean project directory with Node.js 24 and Python 3.10 or later. Run the following from the root of this repository.

```sh
git clone --branch v20.2.0 --depth 1 https://github.com/juice-shop/juice-shop.git app
test "$(git -C app rev-parse HEAD)" = 5658473cf8814459bf89000ce373b20ed0b4eb37
python3 apply.py app
cd app
npm ci --package-lock=true --ignore-scripts --no-audit --no-fund
(cd frontend && npm ci --package-lock=true --ignore-scripts --no-audit --no-fund)
npm run build:server
(cd frontend && ./node_modules/.bin/ng build --configuration production)
node --test --test-force-exit --test-reporter=spec ../qa/controls.cjs
```

The check suite runs the patched handlers in process. It uses synthetic users, in-memory SQLite, a real MarsDB test collection, a DOM simulation and a local key pair. It does not expose a server or deploy a production image. A passing run does not imply live security acceptance.

The original training release is intentionally insecure. Do not expose it publicly. Production mode requires a new RSA key pair mounted outside the tree through JWT_PRIVATE_KEY_PATH and JWT_PUBLIC_KEY_PATH, and an independent ANSWER_HMAC_KEY. The new password-change contract uses a POST body. Existing administrators require trusted provisioning before sign-in.

See the [production plan](docs/production-plan.md) for staging, release gates, rollback and on-call duties. The 26 local checks include one test per original criterion and two additional regressions. Coverage varies by layer. The suite does not replace browser and system acceptance. A workflow that fails before runner assignment provides no build evidence.

## Free local run

From a Git checkout, use Node.js 24, npm, Git, Python 3.10+, shasum and Bash. Run `bash tools/verify-local.sh`. With an existing upstream Git clone, supply its path as the first argument. The script exports the committed revision into a temporary directory, applies the patch, builds, tests and saves local logs under evidence/. No runner registration, cloud billing or production credentials are needed. This is a local verification record. It does not update the Actions status.

## Staging CD on GitHub Actions

`.github/workflows/staging-cd.yml` rebuilds the patched image and runs the isolated promotion, bad-release and rollback drill on a GitHub runner (`127.0.0.1` only). The first successful record is run 50339475840; its summary and probe JSON are in `report/github-actions-staging-cd-50339475840/`, and [docs/staging-cd.md](docs/staging-cd.md) describes the workflow. This is a staging exercise, not a production deployment.
