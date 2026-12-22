FROM postgres:16-alpine

LABEL maintainer="SP23-BSE-126" \
      app="smart-dine-db" \
      description="PostgreSQL 16 database image for Smart Dine"

ENV POSTGRES_DB=smartdine \
    POSTGRES_USER=smartdine

COPY init/01_init.sql /docker-entrypoint-initdb.d/01_init.sql

EXPOSE 5432

HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=6 \
    CMD pg_isready -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" || exit 1
