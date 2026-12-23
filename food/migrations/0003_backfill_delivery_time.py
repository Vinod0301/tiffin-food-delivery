from django.db import migrations
from django.db.models import F

def backfill(apps, schema_editor):
    Order = apps.get_model("food", "Order")
    # Prior versions stored no delivered timestamp. Use creation date as a
    # historical estimate; do not fabricate structured addresses.
    Order.objects.using(schema_editor.connection.alias).filter(
        status="Delivered", delivered_at__isnull=True
    ).update(delivered_at=F("created"))

class Migration(migrations.Migration):
    dependencies = [("food", "0002_order_city_order_delivered_at_order_house_number_and_more")]
    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
