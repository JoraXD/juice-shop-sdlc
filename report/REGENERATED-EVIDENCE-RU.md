# Повторно снятые доказательства для patched-сборки — 18 декабря 2026

Сборка: `juiceshop-patched:sdlc` (digest `sha256:b82997ef…`), версия 20.2.0. Контейнеры слушали только `127.0.0.1`.
Исходный baseline-архив рецензии не содержал этих patched-артефактов; они сняты заново.

## XSS — 4 вектора, официальный и patched

Скрипт: `xss-exec-run.mjs`; Playwright 1.65.0 + Google Chrome 159 headless, viewport 1320×800.
Результат baseline (`xss-exec/xss-exec-results-baseline.json`):

| Вектор | Вставлен элемент | JS исполнился |
|---|---|---|
| `<script>` | 1 (`scriptNodes=1`) | нет |
| `<img src=x onerror=…>` | 1 | **да** |
| `<input autofocus onfocus=…>` | 1 | **да** (в этом прогоне) |
| `<svg><animate onbegin=…>` | 2 | **да** |

На patched (`xss-exec-results-patched.json`): у всех четырёх 0 вставленных элементов, 0 script nodes, JS не исполнялся. Снимки — `xss-exec/xss-exec-{baseline,patched}-*.png`.
Примечание: более ранняя запись говорила про `V3` как «зависит от фокуса»; этот прогон дал исполнение, т.е. исполняющихся event-handler векторов здесь три.

## Гостевой путь F01–F08

`guest-journey-run.mjs` → `guest/guest-journey-patched.json`: **8/8 pass**, включая F05 (счётчик корзины 1) и F06 («anonymous», Total Price: 1.99¤). Снимки — `guest/patched-0*.png`.

## 26 unit-проверок команды

`node --test --test-force-exit --test-reporter=spec ../repo/qa/controls.cjs` на patched build (Node 24.24.0) → **26 pass / 0 fail**.
Лог: `unit/controls.log`.

## Динамический ретест

`retest/run-security-tests.mjs` (адаптирован под post-fix контракт: `passwordRepeat`, POST для change-password, 400 вместо 500 и т.п.).
Запуск на нативной patched-сборке с `NODE_ENV=unsafe` (Node 24.24.0, loopback 3031).
`retest/out/exploit-results.json`: **28 pass / 0 fail / 4 info / 1 partial (T42)**.
T42: публичный GET не отдаёт историю модерации; запись истории проверяет unit-набор (26/26).

## Холодный откат (новый контейнер, не `docker start`)

`cold-rollback-test.py`: после `docker kill` кандидата — два 502, затем `docker rm -f` предыдущего контейнера и свежий `docker run` того же официального digest на его томе.
`~/juiceshop-cd/evidence/cold-rollback-20261218/cold-rollback.json`:
`elapsedSeconds = 2.62`, `directReadySeconds = 2.03`, `failCount = 2`, gateway again 20.2.0, login 200 + token.
Это не прод и не «холодный диск»; это свежий процесс контейнера в лаборатории. Основной прогон с `docker start` дал 3.31 с.

## Digest в заголовке шлюза

В `cd_drill.py` добавлен `X-Staging-Digest` (и в обычные, и в ошибочные ответы шлюза).
`digest-headers.json`: blue → `…@sha256:8739101…`, green → `…@sha256:b82997…`, после возврата снова blue.
Версия у обоих 20.2.0, поэтому digest заголовок и login-probe — то, что различает слоты.

## Попытка отката на общем томе (НЕ подтвердилась)

`shared-volume-test.json`: patched зарегистрировал пользователя (201), затем official на том же клоне тома ответил на login 401, а в таблице `Users` этого пользователя уже не было. Совместимость отката на общем томе не доказана; оставляем разные тома для релизов.

## Попытка синтетической канарейки (не подтверждена)

`canary_proxy.py` делил запросы по `X-Canary-Key` (SHA-256 → 0…9999) для 5 / 25 / 100%; `canary-synthetic.json` — журнал.
На 5% получено 85 из 2000 (4.25%), но 198 ответов — 502; на 25% и 100% контейнеры после нагрузки завершились с exit 133.
Долю 5/25/100% по этому прогону подтвердить нельзя; canary остаётся целью плана.


## GitHub Actions staging CD (18.12.2026)

Run 50339475840 (`staging-cd.yml`, main @ 4b19f85): success, 3m40s. Job rebuilt the patched image (digest `sha256:1bc7c44…`), previous ready 8.59 s, candidate ready 3.29 s, rollback 3.25 s / failCount 2, DRILL OK. Evidence: `github-actions-50339475840/summary.json` и `drill.log`, `run.json`.

## Короткий повтор канарейки (18.12, после перезапуска)

`canary-synthetic-small.json`: 200 запросов на стадию, все ответы 200. 5% → 9 candidate / 191 previous; 25% → 47 / 153; 100% → 200 / 0. Это короткий smoke-тест распределения; 15/30/60 минут и 500/2000 запросов не выполнялись, поэтому canary остаётся целью плана.
