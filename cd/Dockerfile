FROM node:24-bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 make g++ ca-certificates \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /juice-shop
COPY app/ .
RUN npm install --ignore-scripts --no-audit --no-fund \
 && npm rebuild sqlite3 \
 && npm install jws@4.0.1 --no-audit --no-fund --no-save \
 && npm run build:server \
 && cd frontend && npm install --ignore-scripts --no-audit --no-fund \
 && npx ng build --configuration production
RUN groupadd -g 65532 juice \
 && useradd -u 65532 -g 65532 -M -d /juice-shop juice \
 && mkdir -p logs \
 && chown -R 65532:0 /juice-shop \
 && chmod -R g=u /juice-shop
USER 65532
EXPOSE 3000
CMD ["node", "build/app.js"]
