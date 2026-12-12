from django.db import migrations, models


class Migration(migrations.Migration):
    """Add Profile.onboarding_completed (PRD RF58).

    The field is first added with default True, so every existing profile
    is marked as done and only users who sign up after this migration see
    the tutorial; then the default becomes False for new profiles.
    """

    dependencies = [
        ('profiles', '0004_profile_theme'),
    ]

    operations = [
        migrations.AddField(
            model_name='profile',
            name='onboarding_completed',
            field=models.BooleanField(
                default=True, verbose_name='tutorial concluído',
            ),
        ),
        migrations.AlterField(
            model_name='profile',
            name='onboarding_completed',
            field=models.BooleanField(
                default=False, verbose_name='tutorial concluído',
            ),
        ),
    ]
