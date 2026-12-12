from django import template

from profiles.onboarding import get_steps

register = template.Library()


@register.inclusion_tag('components/_onboarding.html', takes_context=True)
def onboarding_tour(context):
    """First-access tutorial (PRD RF56): the steps of the current page.

    base_app.html calls it only when `request.onboarding_active`, so users
    who completed or skipped the tutorial pay no extra query.
    """
    request = context['request']
    return {
        'request': request,
        'csrf_token': context.get('csrf_token'),
        'steps': get_steps(request),
    }
