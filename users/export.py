"""Export of the user's data (PRD RF85).

A ZIP built in memory (nothing is saved on the server) with one CSV per
kind of data. The CSV files are UTF-8 with BOM (Excel opens them right),
have English headers equal to the schema fields and neutral values:
decimals as `1234.56`, dates as `YYYY-MM-DD`, ISO currency codes, date and
times in ISO 8601 (UTC) and booleans as `true`/`false`. Foreign keys hold
the id of the related row, found in the `id` column of its own CSV.
"""
import csv
import io
import zipfile
from datetime import UTC, date, datetime
from decimal import Decimal

from django.apps import apps

from accounts.models import Account
from categories.models import Category
from profiles.models import Profile
from transactions.models import Transaction
from transfers.models import Transfer

USER_FIELDS = [
    'email', 'first_name', 'last_name', 'email_verified',
    'email_verified_at', 'pending_email', 'terms_version',
    'terms_accepted_at', 'date_joined', 'last_login',
]
PROFILE_FIELDS = [
    'phone', 'birth_date', 'language', 'timezone', 'theme', 'hide_balances',
    'onboarding_completed', 'onboarding_bonus', 'seen_tips',
]
ACCOUNT_FIELDS = [
    'id', 'name', 'bank_name', 'account_type', 'currency',
    'initial_balance', 'is_main', 'created_at', 'updated_at',
]
CATEGORY_FIELDS = ['id', 'name', 'category_type', 'created_at', 'updated_at']
TRANSACTION_FIELDS = [
    'id', 'account', 'category', 'description', 'amount',
    'transaction_type', 'date', 'created_at', 'updated_at',
]
TRANSFER_FIELDS = [
    'id', 'from_account', 'to_account', 'amount', 'received_amount',
    'description', 'date', 'created_at', 'updated_at',
]
REVIEW_FIELDS = [
    'rating', 'comment', 'allow_publish', 'status', 'created_at',
    'updated_at',
]


def neutral(value):
    """CSV text of a value, in a format that does not depend on locale."""
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'true' if value else 'false'
    if isinstance(value, datetime):
        if value.tzinfo is not None:
            value = value.astimezone(UTC)
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return f'{value:f}'
    if isinstance(value, (list, tuple)):
        return ';'.join(str(item) for item in value)
    return str(value)


def field_value(obj, field):
    """Value of `field`; for a foreign key, the related id."""
    model_field = obj._meta.get_field(field)
    if model_field.is_relation:
        return getattr(obj, model_field.attname)
    return getattr(obj, field)


def csv_bytes(fields, rows):
    """UTF-8 CSV with BOM: header `fields`, one line per row of values."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(fields)
    for row in rows:
        writer.writerow([neutral(value) for value in row])
    return buffer.getvalue().encode('utf-8-sig')


def model_rows(queryset, fields):
    return (
        [field_value(obj, field) for field in fields] for obj in queryset
    )


def profile_rows(user):
    profile = Profile.objects.filter(user=user).first()
    row = [getattr(user, field) for field in USER_FIELDS]
    row += [
        getattr(profile, field) if profile else None
        for field in PROFILE_FIELDS
    ]
    return [row]


def export_files(user):
    """List of (file name, bytes) with every CSV of `user`."""
    files = [
        ('profile.csv', csv_bytes(
            USER_FIELDS + PROFILE_FIELDS, profile_rows(user),
        )),
        ('accounts.csv', csv_bytes(ACCOUNT_FIELDS, model_rows(
            Account.objects.filter(user=user).order_by('pk'), ACCOUNT_FIELDS,
        ))),
        ('categories.csv', csv_bytes(CATEGORY_FIELDS, model_rows(
            Category.objects.filter(user=user).order_by('pk'),
            CATEGORY_FIELDS,
        ))),
        ('transactions.csv', csv_bytes(TRANSACTION_FIELDS, model_rows(
            Transaction.objects.filter(user=user).order_by('date', 'pk'),
            TRANSACTION_FIELDS,
        ))),
        ('transfers.csv', csv_bytes(TRANSFER_FIELDS, model_rows(
            Transfer.objects.filter(user=user).order_by('date', 'pk'),
            TRANSFER_FIELDS,
        ))),
    ]
    # The review (Sprint 19) joins the export once the app exists.
    if apps.is_installed('reviews'):
        review_model = apps.get_model('reviews', 'Review')
        files.append(('review.csv', csv_bytes(REVIEW_FIELDS, model_rows(
            review_model.objects.filter(user=user), REVIEW_FIELDS,
        ))))
    return files


def build_export(user):
    """Bytes of the ZIP with the CSV files of `user`."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, content in export_files(user):
            archive.writestr(name, content)
    return buffer.getvalue()
