from django.db import migrations, models

# Tip keys at the time of this migration (profiles.onboarding.TIP_KEYS).
TIP_KEYS = [
    'hide_balances', 'preferences', 'main_account', 'transaction_filters',
]


def mark_tips_seen(apps, schema_editor):
    """Existing users already know the app: they get no tips (RF61)."""
    Profile = apps.get_model('profiles', 'Profile')
    Profile.objects.update(seen_tips=TIP_KEYS)


class Migration(migrations.Migration):
    """Add Profile.onboarding_bonus and Profile.seen_tips (PRD RF59-RF61)."""

    dependencies = [
        ('profiles', '0005_profile_onboarding_completed'),
    ]

    operations = [
        migrations.AddField(
            model_name='profile',
            name='onboarding_bonus',
            field=models.BooleanField(
                default=False, verbose_name='missão bônus aceita',
            ),
        ),
        migrations.AddField(
            model_name='profile',
            name='seen_tips',
            field=models.JSONField(
                blank=True, default=list, verbose_name='dicas vistas',
            ),
        ),
        migrations.RunPython(mark_tips_seen, migrations.RunPython.noop),
    ]
