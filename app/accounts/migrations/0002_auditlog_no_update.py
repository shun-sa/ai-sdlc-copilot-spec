"""監査ログの UPDATE を禁止するトリガー（DES-003、NFR-SC-23）。DELETE は対象にしない。"""

from django.db import migrations

FORWARD = """
CREATE OR REPLACE FUNCTION accounts_auditlog_forbid_update() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'UPDATE on accounts_auditlog is not allowed';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER accounts_auditlog_no_update
    BEFORE UPDATE ON accounts_auditlog
    FOR EACH ROW EXECUTE FUNCTION accounts_auditlog_forbid_update();
"""

REVERSE = """
DROP TRIGGER IF EXISTS accounts_auditlog_no_update ON accounts_auditlog;
DROP FUNCTION IF EXISTS accounts_auditlog_forbid_update();
"""


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(FORWARD, REVERSE),
    ]
