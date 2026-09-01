import sqlite3
import json

conn = sqlite3.connect('risolve.db')
c = conn.cursor()

c.execute("UPDATE transactions SET scenario_type = 'new_device' WHERE scenario_type = 'new_device_risk'")
c.execute("UPDATE transactions SET scenario_type = 'failed_attempt_burst' WHERE scenario_type = 'failed_burst'")
conn.commit()

print('Scenarios updated')
print(f'Total count: {c.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]}')
print('Normal JSON formats:')
print(c.execute("SELECT risk_label, risk_reason_codes FROM transactions WHERE scenario_type=\"normal\" LIMIT 2").fetchall())
print('Legitimate anomalies JSON:')
print(c.execute("SELECT risk_label, scenario_type, risk_reason_codes FROM transactions WHERE risk_label=0 AND scenario_type != \"normal\" LIMIT 2").fetchall())

conn.close()
