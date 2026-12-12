"""First-access tutorial in missions and contextual tips (PRD RF56-RF61).

The tutorial guides a new user through three missions, in order: create
the first account, the first category and the first transaction. At the
end it offers an optional bonus mission (RF59): a second account and the
first transfer. The progress comes from the user's data (no state in the
browser), so it follows the user across pages and devices.

`get_steps()` returns the steps of the current page, which
`components/_onboarding.html` renders as JSON for its inline script.

While the tutorial is active (`request.onboarding_active`):

- On the dashboard: a welcome step (before any mission, or after
  "Refazer tutorial"), then a spotlight on the button of the pending
  mission or, with every mission done, on the balance card with
  "Concluir" (and "Missão bônus", unless the user already did it). After
  "Refazer tutorial" the missions already done are shown first as a recap,
  with "Próximo". With the bonus accepted and done, the final spotlight is
  on "Minhas contas".
- On the form of the pending mission: a docked hint about what to fill.
- On any other page: the pending mission, as a spotlight when the page has
  its button (`data-tour`) or docked with a link to it otherwise.

After the tutorial, the page gets its tips not seen yet
(`request.pending_tips`, RF60); the script shows the first one whose target
is visible.

Each step is a dict: `mode` (`center`, `spotlight`, `dock` or `tip`),
`target` (a `data-tour` value; a spotlight falls back to `dock` when the
page does not show it, a tip is not shown), `progress`, `title`, `text`,
`link_url`/`link_label`, `next_label` (shows a button that goes to the next
step of the page), `complete` (shows "Concluir"), `bonus` (shows "Missão
bônus") and `tip` (the key "Entendi" marks as seen).
"""

from dataclasses import dataclass

from django.urls import reverse
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy

from accounts.models import Account
from categories.models import Category
from transactions.models import Transaction
from transfers.models import Transfer

from .models import Profile

# Set by "Refazer tutorial": shows the missions already done as a recap.
RECAP_SESSION_KEY = 'onboarding_recap'


@dataclass(frozen=True)
class Mission:
    name: str
    url_name: str
    target: str
    title: str
    text: str
    form_text: str
    recap_text: str
    link_label: str


ACCOUNT_LABEL = gettext_lazy('Nova conta')

MISSIONS = (
    Mission(
        name='account',
        url_name='account_create',
        target='account-create',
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
        link_label=ACCOUNT_LABEL,
    ),
    Mission(
        name='category',
        url_name='category_create',
        target='category-create',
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
        url_name='transaction_create',
        target='transaction-create',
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

# Optional, after the three missions (RF59). The second account has no
# recap: the account recap already covers it.
BONUS_MISSIONS = (
    Mission(
        name='second_account',
        url_name='account_create',
        target='account-create',
        title=gettext_lazy('Crie uma segunda conta'),
        text=gettext_lazy(
            'Para transferir, você precisa de duas contas. Crie a segunda '
            '(uma poupança, por exemplo) por aqui.'
        ),
        form_text=gettext_lazy(
            'Dê um nome (ex.: Poupança), escolha o tipo e informe o saldo '
            'que ela tem hoje. A conta principal continua a mesma.'
        ),
        recap_text='',
        link_label=ACCOUNT_LABEL,
    ),
    Mission(
        name='transfer',
        url_name='transfer_create',
        target='transfer-create',
        title=gettext_lazy('Faça sua primeira transferência'),
        text=gettext_lazy(
            'Transferências movem dinheiro entre as suas contas, sem contar '
            'como entrada nem saída. Faça a primeira por aqui.'
        ),
        form_text=gettext_lazy(
            'Escolha a origem (a conta principal já vem selecionada), o '
            'destino e o valor. Entre moedas diferentes, informe também o '
            'valor recebido.'
        ),
        recap_text=gettext_lazy(
            'Aqui você move dinheiro entre as suas contas. O saldo das duas '
            'muda, mas os totais do mês não.'
        ),
        link_label=gettext_lazy('Nova transferência'),
    ),
)


@dataclass(frozen=True)
class Tip:
    key: str
    url_names: tuple
    target: str
    title: str
    text: str


# Contextual tips (RF60), in the order they are shown on a page.
TIPS = (
    Tip(
        key='hide_balances',
        url_names=('dashboard', 'account_list'),
        target='balance-toggle',
        title=gettext_lazy('Ocultar saldos'),
        text=gettext_lazy(
            'Vai usar o Finanpy perto de outras pessoas? Use este botão para '
            'esconder os saldos e os totais do mês. A escolha fica salva.'
        ),
    ),
    Tip(
        key='preferences',
        url_names=('dashboard',),
        target='preferences',
        title=gettext_lazy('Idioma e tema'),
        text=gettext_lazy(
            'No menu você troca o idioma (PT/EN) e o tema: sistema, claro ou '
            'escuro.'
        ),
    ),
    Tip(
        key='main_account',
        url_names=('account_list',),
        target='main-account',
        title=gettext_lazy('Conta principal'),
        text=gettext_lazy(
            'A conta principal já vem selecionada nas novas transações e '
            'transferências. Para trocar, edite outra conta e marque '
            '"Conta principal".'
        ),
    ),
    Tip(
        key='transaction_filters',
        url_names=('transaction_list',),
        target='transaction-filters',
        title=gettext_lazy('Filtros'),
        text=gettext_lazy(
            'Filtre por mês e por tipo: os totais de entradas e saídas '
            'acompanham o filtro.'
        ),
    ),
)
TIP_KEYS = tuple(tip.key for tip in TIPS)


def mission_status(user):
    """{mission name: True when the user already did it}."""
    accounts = Account.objects.filter(user=user).count()
    return {
        'account': accounts >= 1,
        'category': Category.objects.filter(user=user).exists(),
        'transaction': Transaction.objects.filter(user=user).exists(),
        'second_account': accounts >= 2,
        'transfer': Transfer.objects.filter(user=user).exists(),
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
        'bonus': False,
        'tip': '',
    }
    step.update(extra)
    return step


def _progress(number, bonus=False):
    if bonus:
        return _('Missão bônus %(number)s de %(total)s') % {
            'number': number, 'total': len(BONUS_MISSIONS),
        }
    return _('Missão %(number)s de %(total)s') % {
        'number': number, 'total': len(MISSIONS),
    }


def _pending(missions, done):
    """(number, mission) of the first mission not done yet, or None."""
    for number, mission in enumerate(missions, start=1):
        if not done[mission.name]:
            return number, mission
    return None


def _mission_step(number, mission, bonus):
    """The pending mission, pointing at its button (or linking to it)."""
    return _step(
        'spotlight',
        mission.title,
        mission.text,
        target=mission.target,
        progress=_progress(number, bonus),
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


def _final_step(offer_bonus):
    if offer_bonus:
        text = _(
            'Este é o seu saldo total, já com as suas transações. Quer '
            'aprender a transferir entre contas? Encare a missão bônus.'
        )
    else:
        text = _(
            'Este é o seu saldo total, já com as suas transações. Daqui em '
            'diante, é só registrar suas entradas e saídas.'
        )
    return _step(
        'spotlight',
        _('Missões cumpridas!'),
        text,
        target='balance',
        complete=True,
        bonus=offer_bonus,
    )


def _bonus_final_step():
    return _step(
        'spotlight',
        _('Missão bônus cumprida!'),
        _(
            'Aqui estão os saldos das suas contas, já com a transferência. '
            'Agora você domina o Finanpy.'
        ),
        target='accounts',
        complete=True,
    )


def _url_name(request):
    match = request.resolver_match
    return match.url_name if match else ''


def get_tip_steps(request):
    """Tips of the current page not seen yet (RF60)."""
    url_name = _url_name(request)
    pending = getattr(request, 'pending_tips', [])
    return [
        _step(
            'tip', tip.title, tip.text,
            target=tip.target, progress=_('Dica'), tip=tip.key,
        )
        for tip in TIPS
        if tip.key in pending and url_name in tip.url_names
    ]


def get_tutorial_steps(request):
    """Steps of the tutorial for the current page (see the module doc)."""
    done = mission_status(request.user)
    bonus = (
        Profile.objects.filter(user=request.user)
        .values_list('onboarding_bonus', flat=True)
        .first()
    )
    pending = _pending(MISSIONS, done)
    pending_bonus = None
    if pending is None and bonus:
        pending_bonus = _pending(BONUS_MISSIONS, done)
    current = pending or pending_bonus
    url_name = _url_name(request)

    if url_name == 'dashboard':
        recap = request.session.get(RECAP_SESSION_KEY, False)
        steps = []
        main_done = [done[mission.name] for mission in MISSIONS]
        if recap or not any(main_done):
            steps.append(_welcome_step())
        if recap:
            for number, mission in enumerate(MISSIONS, start=1):
                if done[mission.name]:
                    steps.append(_recap_step(mission, _progress(number)))
            transfer = BONUS_MISSIONS[-1]
            if done[transfer.name]:
                steps.append(
                    _recap_step(transfer, _progress(2, bonus=True))
                )
        if current:
            steps.append(
                _mission_step(*current, bonus=pending_bonus is not None)
            )
        elif bonus:
            steps.append(_bonus_final_step())
        else:
            offer = not all(
                done[mission.name] for mission in BONUS_MISSIONS
            )
            steps.append(_final_step(offer))
        return steps

    if current is None:
        return [_step(
            'dock',
            _('Missão bônus cumprida!') if bonus else _('Missões cumpridas!'),
            _('Veja o resultado no dashboard e conclua o tutorial.'),
            link_url=reverse('dashboard'),
            link_label=_('Ir para o dashboard'),
        )]

    number, mission = current
    if url_name == mission.url_name:
        return [_step(
            'dock',
            mission.title,
            mission.form_text,
            progress=_progress(number, bonus=pending_bonus is not None),
        )]
    return [_mission_step(number, mission, bonus=pending_bonus is not None)]


def _recap_step(mission, progress):
    return _step(
        'spotlight',
        mission.link_label,
        mission.recap_text,
        target=mission.target,
        progress=progress,
        next_label=_('Próximo'),
    )


def get_steps(request):
    """Tutorial steps while it is active; tips of the page afterwards."""
    if getattr(request, 'onboarding_active', False):
        return get_tutorial_steps(request)
    return get_tip_steps(request)
