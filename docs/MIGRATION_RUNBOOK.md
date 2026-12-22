# Database Migration Runbook (SQLite → PostgreSQL)

How the existing `db.sqlite3` data was migrated and can be reproduced cleanly without committing any fixture or credentials:

1. **Export SQLite data** (from `Smart_Dine` using `.env` pointing to SQLite):
   ```powershell
   .\.venv-local\Scripts\python.exe manage.py dumpdata `
     --exclude contenttypes --exclude auth.permission `
     --exclude sessions --exclude admin.logentry --indent 2 `
     | Out-File .\smartdine-data.json -Encoding utf8
   ```
2. **Import into PostgreSQL container** using the project's custom `import_legacy_fixture` command (disconnects `accounts.signals.create_user_profile` during import to prevent duplicate `UserProfile` one-to-one rows):
   ```powershell
   docker cp .\smartdine-data.json smart_dine-web-1:/tmp/smartdine-data.json
   docker exec smart_dine-web-1 python manage.py migrate --noinput
   docker exec smart_dine-web-1 python manage.py import_legacy_fixture /tmp/smartdine-data.json
   docker exec smart_dine-web-1 rm -f /tmp/smartdine-data.json
   Remove-Item .\smartdine-data.json
   ```
3. **Verify row counts, sample records, and primary-key sequences:**
   ```powershell
   .\.venv-local\Scripts\python.exe scripts\verify_migration.py
   ```
