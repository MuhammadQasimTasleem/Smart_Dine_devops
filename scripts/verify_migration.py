import json, sqlite3, subprocess

con = sqlite3.connect(r"E:\Final exam devops lab\Smart Dine(Django v.1)\Smart_Dine\db.sqlite3")
cur = con.cursor()
app_tables = [
    "auth_user",
    "authtoken_token",
    "accounts_userprofile",
    "accounts_emailverificationtoken",
    "accounts_passwordresettoken",
    "admin_panel_category",
    "admin_panel_menuitem",
    "admin_panel_order",
    "admin_panel_orderitem",
    "admin_panel_reservation",
    "django_migrations",
]
sqlite_counts = {t: cur.execute(f'SELECT COUNT(*) FROM "{t}"').fetchone()[0] for t in app_tables}
sqlite_sample_cats = [r[0] for r in cur.execute("SELECT slug FROM admin_panel_category ORDER BY slug").fetchall()]
sqlite_sample_items = cur.execute("SELECT id, name, price FROM admin_panel_menuitem ORDER BY id LIMIT 5").fetchall()
sqlite_sample_users = cur.execute("SELECT id, username FROM auth_user ORDER BY id").fetchall()
con.close()

sql_lines = [
    "SELECT 'CNT|' || t.name || '|' || (xpath('/row/cnt/text()', query_to_xml(format('SELECT count(*) AS cnt FROM %I.%I', 'public', t.name), false, true, '')))[1]::text "
    f"FROM (VALUES {', '.join(f'(\x27{t}\x27)' for t in app_tables)}) AS t(name);"
]
sql_lines.append("SELECT 'CAT|' || slug FROM admin_panel_category ORDER BY slug;")
sql_lines.append("SELECT 'ITEM|' || id || '|' || name || '|' || price::text FROM admin_panel_menuitem ORDER BY id LIMIT 5;")
sql_lines.append("SELECT 'USR|' || id || '|' || username FROM auth_user ORDER BY id;")
sql_lines.append("SELECT 'SEQ|' || c.relname || '|' || coalesce((xpath('/row/v/text()', query_to_xml(format('SELECT max(id) AS v FROM %I.%I', n.nspname, t.relname), false, true, '')))[1]::text,'0') || '|' || coalesce((xpath('/row/lv/text()', query_to_xml(format('SELECT last_value AS lv FROM %I.%I', n.nspname, c.relname), false, true, '')))[1]::text,'0') FROM pg_class c JOIN pg_depend d ON d.objid=c.oid JOIN pg_class t ON t.oid=d.refobjid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.relkind='S' AND n.nspname='public' AND d.deptype IN ('a', 'i') ORDER BY c.relname;")

proc = subprocess.run(
    ["docker", "exec", "-i", "smart_dine-db-1", "sh", "-c", 'psql -At -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1'],
    input="\n".join(sql_lines) + "\n",
    text=True, capture_output=True, check=True
)
pg_counts, pg_cats, pg_items, pg_users, pg_seqs = {}, [], [], [], []
for line in proc.stdout.splitlines():
    parts = line.split("|")
    if parts[0] == "CNT":
        pg_counts[parts[1]] = int(parts[2])
    elif parts[0] == "CAT":
        pg_cats.append(parts[1])
    elif parts[0] == "ITEM":
        pg_items.append((int(parts[1]), parts[2], float(parts[3])))
    elif parts[0] == "USR":
        pg_users.append((int(parts[1]), parts[2]))
    elif parts[0] == "SEQ":
        pg_seqs.append((parts[1], int(parts[2]), int(parts[3])))

print("=== SQLite vs PostgreSQL Row Counts ===")
all_ok = True
for t in app_tables:
    sc, pc = sqlite_counts[t], pg_counts.get(t, -1)
    status = "MATCH" if sc == pc else "MISMATCH"
    if status != "MATCH":
        all_ok = False
    print(f"  {t:<34} SQLite={sc:<4} Postgres={pc:<4} [{status}]")

print(f"\nCategory slugs match: {sqlite_sample_cats == pg_cats} ({len(pg_cats)} categories)")
s_items_norm = [(i, n, float(p)) for i, n, p in sqlite_sample_items]
print(f"Sample 5 menu items match: {s_items_norm == pg_items}")
print(f"User IDs & usernames match: {sqlite_sample_users == pg_users} ({len(pg_users)} users)")

print("\n=== PostgreSQL Primary-Key Sequences ===")
seq_bad = []
for seq, max_id, last_val in pg_seqs:
    ok = last_val >= max_id
    if not ok:
        seq_bad.append(seq)
    if max_id > 0:
        print(f"  {seq:<44} max_id={max_id:<4} last_val={last_val:<4} [{'OK' if ok else 'BEHIND'}]")
if not seq_bad:
    print("  All non-empty table sequences are synchronized (OK).")
else:
    print("  BEHIND sequences:", seq_bad)
print(f"\nOVERALL MIGRATION VERIFIED: {all_ok and sqlite_sample_cats == pg_cats and s_items_norm == pg_items and sqlite_sample_users == pg_users and not seq_bad}")
