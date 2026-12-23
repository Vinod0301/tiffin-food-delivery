from django.db import migrations
from django.db.models import F

def backfill(apps,schema_editor):
    Order=apps.get_model("food","Order")
    qs=Order.objects.using(schema_editor.connection.alias)
    qs.update(subtotal=F("total"))
    qs.filter(status="Delivered").update(payment_status="Paid")

class Migration(migrations.Migration):
    dependencies=[("food","0004_coupon_order_checkout_key_order_coupon_code_and_more")]
    operations=[migrations.RunPython(backfill,migrations.RunPython.noop)]
