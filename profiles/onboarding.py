"""First-access tutorial in missions (PRD RF56-RF58).

The tutorial guides a new user through three missions, in order: create
the first account, the first category and the first transaction. The
progress comes from the user's data (no state in the browser), so it
follows the user across pages and devices.

`get_steps()` returns the steps of the current page, which
`components/_onboarding.html` renders as JSON for its inline script:

- On the dashboard: a welcome step (before any mission, or after
  "Refazer tutorial"), then a spotlight on the button of the pending
  mission or, with every mission done, on the balance card with
  "Concluir". After "Refazer tutorial" the missions already done are shown
  first as a recap, with "Próximo".
- On the form of the pending mission: a docked hint about what to fill.
- On any other page: the pending mission, as a spotlight when the page has
  its button (`data-tour`) or docked with a link to it otherwise.

Each step is a dict: `mode` (`center`, `spotlight` or `dock`), `target`
(a `data-tour` value, the script falls back to `dock` when the page does
not show it), `progress`, `title`, `text`, `link_url`/`link_label`,
`next_label` (shows a button that goes to the next step of the page) and
`complete` (shows "Concluir").
"""

from dataclasses import dataclass

from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from accounts.models import Account
from categories.models import Category
from transactions.models import Transaction

# Set by "Refazer tutorial": shows the missions already done as a recap.
RECAP_SESSION_KEY = 'onboarding_recap'


@dataclass(frozen=True)
class Mission:
    name: str
    model: type
    url_name: str
    title: str
    text: str
    form_text: str
    recap_text: str
    link_label: str


MISSIONS = (
    Mission(
        name='account',
        model=Account,
        url_name='account_create',
        title=gettext_lazy('Crie sua primeira conta'),
        text=gettext_lazy(
            'Tudo começa por uma conta: seu banco, sua carteira ou uma '
            'poupança. Crie a primeira por aqui.'
        ),
        form_text=gettext_lazy(
            'Dê um nome à conta (ex.: Nubank), escolha o tipo e a moeda e '
            'informe o saldo que ela tem hoje. Depois, clique em Salvar.'
        ),
        recap_text=gettext_lazy(
            'Aqui você cria suas contas: bancos, carteira, poupança. Cada '
            'uma tem sua moeda e seu saldo.'
        ),
        link_label=gettext_lazy('Nova conta'),
    ),
    Mission(
        name='category',
        model=Category,
        url_name='category_create',
        title=gettext_lazy('Crie sua primeira categoria'),
        text=gettext_lazy(
            'Categorias organizam seu dinheiro: Salário, Mercado, '
            'Aluguel... Crie a primeira por aqui.'
        ),
        form_text=gettext_lazy(
            'Dê um nome (ex.: Mercado) e escolha se ela é de entrada ou de '
            'saída. Cada transação usa uma categoria do mesmo tipo.'
        ),
        recap_text=gettext_lazy(
            'Aqui você cria categorias de entrada e de saída para organizar '
            'suas transações.'
        ),
        link_label=gettext_lazy('Nova categoria'),
    ),
    Mission(
        name='transaction',
        model=Transaction,
        url_name='transaction_create',
        title=gettext_lazy('Registre sua primeira transação'),
        text=gettext_lazy(
            'Agora registre um gasto ou um recebimento. É aqui que o seu '
            'saldo ganha vida.'
        ),
        form_text=gettext_lazy(
            'Informe a descrição, o valor, o tipo e a data, e escolha uma '
            'categoria do mesmo tipo. A conta principal já vem selecionada.'
        ),
        recap_text=gettext_lazy(
            'Aqui você registra entradas e saídas. O saldo das contas se '
            'atualiza na hora.'
        ),
        link_label=gettext_lazy('Nova transação'),
    ),
)


def mission_status(user):
    """{mission name: True when the user already did it}."""
    return {
        mission.name: mission.model.objects.filter(user=user).exists()
        for mission in MISSIONS
    }


def _step(mode, title, text, **extra):
    step = {
        'mode': mode,
        'target': '',
        'progress': '',
        'title': str(title),
        'text': str(text),
        'link_url': '',
        'link_label': '',
        'next_label': '',
        'complete': False,
    }
    step.update(extra)
    return step


def _progress(number):
    return _('Missão %(number)s de %(total)s') % {
        'number': number, 'total': len(MISSIONS),
    }


def _mission_step(number, mission):
    """The pending mission, pointing at its button (or linking to it)."""
    return _step(
        'spotlight',
        mission.title,
        mission.text,
        target=f'{mission.name}-create',
        progress=_progress(number),
        link_url=reverse(mission.url_name),
        link_label=str(mission.link_label),
    )


def _welcome_step():
    return _step(
        'center',
        _('Bem-vindo ao Finanpy!'),
        _(
            'Em três missões rápidas você deixa suas finanças prontas: uma '
            'conta, uma categoria e a sua primeira transação. Vamos lá?'
        ),
        next_label=_('Começar'),
    )


def _final_step():
    return _step(
        'spotlight',
        _('Missões cumpridas!'),
        _(
            'Este é o seu saldo total, já com as suas transações. Daqui em '
            'diante, é só registrar suas entradas e saídas.'
        ),
        target='balance',
        complete=True,
    )


def get_steps(request):
    """Steps of the tutorial for the current page (see the module doc)."""
    done = mission_status(request.user)
    pending = next(
        (
            (number, mission)
            for number, mission in enumerate(MISSIONS, start=1)
            if not done[mission.name]
        ),
        None,
    )
    match = request.resolver_match
    url_name = match.url_name if match else ''

    if url_name == 'dashboard':
        recap = request.session.get(RECAP_SESSION_KEY, False)
        steps = []
        if recap or not any(done.values()):
            steps.append(_welcome_step())
        if recap:
            for number, mission in enumerate(MISSIONS, start=1):
                if done[mission.name]:
                    steps.append(_step(
                        'spotlight',
                        mission.link_label,
                        mission.recap_text,
                        target=f'{mission.name}-create',
                        progress=_progress(number),
                        next_label=_('Próximo'),
                    ))
        if pending:
            steps.append(_mission_step(*pending))
        else:
            steps.append(_final_step())
        return steps

    if pending is None:
        return [_step(
            'dock',
            _('Missões cumpridas!'),
            _('Veja o resultado no dashboard e conclua o tutorial.'),
            link_url=reverse('dashboard'),
            link_label=_('Ir para o dashboard'),
        )]

    number, mission = pending
    if url_name == mission.url_name:
        return [_step(
            'dock',
            mission.title,
            mission.form_text,
            progress=_progress(number),
        )]
    return [_mission_step(number, mission)]
