FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY mochivocab_app/web/package*.json ./
RUN npm ci
COPY mochivocab_app/web/ ./
RUN npm run build

FROM python:3.14-slim-bookworm
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TZ=Asia/Ho_Chi_Minh \
    BANHGAU_MODE=cloud BANHGAU_WEB_DIST=/app/web-dist \
    BANHGAU_DICTIONARY_PATH=/app/data/dictionary.open.db \
    BANHGAU_DATABASE_CA_FILE=/app/supabase-root.crt
RUN apt-get update && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --create-home --uid 10001 banhgau
COPY mochivocab_app/requirements-web.txt ./
RUN pip install --no-cache-dir -r requirements-web.txt
COPY mochivocab_app/app/ ./app/
COPY mochivocab_app/scripts/build_open_dictionary.py ./scripts/build_open_dictionary.py
COPY mochivocab_app/data/open_dictionary/ ./data/open_dictionary/
RUN python -m scripts.build_open_dictionary \
    && chmod 0444 data/dictionary.open.db \
    && rm data/open_dictionary/entries.tsv.gz
COPY --from=frontend /build/dist ./web-dist/
COPY deploy/start.sh ./start.sh
COPY deploy/supabase-root.crt ./supabase-root.crt
USER banhgau
EXPOSE 10000
ENTRYPOINT ["sh", "/app/start.sh"]
