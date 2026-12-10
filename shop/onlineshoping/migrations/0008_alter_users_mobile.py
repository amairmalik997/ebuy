from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("onlineshoping", "0007_alter_orders_day_alter_products_category_and_more"),
    ]

    operations = [
        migrations.AlterField(
            model_name="users",
            name="mobile",
            field=models.CharField(max_length=20, unique=True),
        ),
    ]
