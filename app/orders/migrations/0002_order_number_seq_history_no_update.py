"""注文番号シーケンスと、注文状態履歴の UPDATE を禁止するトリガー（DES-003）。"""

from django.db import migrations

FORWARD = """
CREATE SEQUENCE IF NOT EXISTS orders_order_number_seq
    AS bigint START WITH 1 INCREMENT BY 1 MINVALUE 1 MAXVALUE 99999999 NO CYCLE;

CREATE OR REPLACE FUNCTION orders_history_forbid_update() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'UPDATE on orders_orderstatushistory is not allowed';
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER orders_orderstatushistory_no_update
    BEFORE UPDATE ON orders_orderstatushistory
    FOR EACH ROW EXECUTE FUNCTION orders_history_forbid_update();
"""

REVERSE = """
DROP TRIGGER IF EXISTS orders_orderstatushistory_no_update ON orders_orderstatushistory;
DROP FUNCTION IF EXISTS orders_history_forbid_update();
DROP SEQUENCE IF EXISTS orders_order_number_seq;
"""


class Migration(migrations.Migration):
    dependencies = [
        ("orders", "0001_initial"),
    ]

    operations = [
        migrations.RunSQL(FORWARD, REVERSE),
    ]
