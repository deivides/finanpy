import json

from django import template
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.safestring import mark_safe

from profiles.onboarding import get_steps

register = template.Library()

# Same escapes as Django's json_script: the JSON can go inside a <script>
# element without closing it or starting a comment.
JSON_SCRIPT_ESCAPES = {
    ord('>'): '\\u003E',
    ord('<'): '\\u003C',
    ord('&'): '\\u0026',
}


def script_json(value):
    """JSON for a <script type="application/json"> element.

    The json_script filter writes the whole element and accepts no nonce,
    so the template writes the element (with the CSP nonce, PRD RNF21)
    around this escaped JSON.
    """
    return mark_safe(
        json.dumps(value, cls=DjangoJSONEncoder).translate(
            JSON_SCRIPT_ESCAPES
        )
    )


@register.inclusion_tag('components/_onboarding.html', takes_context=True)
def onboarding_tour(context):
    """First-access tutorial (PRD RF56): the steps of the current page.

    base_app.html calls it only when `request.onboarding_active`, so users
    who completed or skipped the tutorial pay no extra query. The CSP
    nonce is passed on because an inclusion tag gets a new context.
    """
    request = context['request']
    steps = get_steps(request)
    return {
        'request': request,
        'csrf_token': context.get('csrf_token'),
        'csp_nonce': context.get('csp_nonce'),
        'steps': steps,
        'steps_json': script_json(steps),
    }
