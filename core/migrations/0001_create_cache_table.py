from django.core.management import call_command
from django.db import migrations


def create_cache_table(apps, schema_editor):
    """Create the DatabaseCache table `finanpy_cache` (PRD RNF28).

    `createcachetable` skips tables that already exist, so running it on
    every `migrate` (new databases, the test database, deploys) is safe.
    """
    call_command(
        'createcachetable',
        database=schema_editor.connection.alias,
        verbosity=0,
    )


class Migration(migrations.Migration):
    dependencies = []

    operations = [
        migrations.RunPython(create_cache_table, migrations.RunPython.noop),
    ]
