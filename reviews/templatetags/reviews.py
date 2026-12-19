from django import template

from reviews.eligibility import can_review
from reviews.models import Review

register = template.Library()


@register.simple_tag
def show_review_link(user):
    """True when the profile shows "Minha avaliação" (task 19.3.5): the
    user has a review or can review Finanpy.
    """
    if not user.is_authenticated:
        return False
    return Review.objects.filter(user=user).exists() or can_review(user)
