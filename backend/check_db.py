import sqlite3
conn = sqlite3.connect('soc2_analyzer.db')
rows = conn.execute('SELECT id, status, error_message, progress_pct, current_step FROM analyses ORDER BY id DESC LIMIT 5').fetchall()
for row in rows:
    print(f"ID: {row[0]} | Status: {row[1]} | Progress: {row[3]}% | Step: {row[4]}")
    if row[2]:
        print(f"  ERROR: {row[2]}")
conn.close()
