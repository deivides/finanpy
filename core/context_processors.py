from django.conf import settings


def legal(request):
    """Contact e-mail for the public footer and the legal pages (RF83)."""
    return {'CONTACT_EMAIL': settings.CONTACT_EMAIL}
