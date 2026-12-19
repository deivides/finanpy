from django import forms
from django.conf import settings
from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import (
    AdminUserCreationForm,
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserChangeForm,
    UserCreationForm,
)
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

from core.forms import StyledFormMixin

from .emails import send_password_reset_email
from .models import User

LOGIN_BLOCKED_MESSAGE = _(
    'Muitas tentativas de acesso. Tente novamente em alguns minutos ou use '
    "'Esqueci minha senha'."
)
DUPLICATE_EMAIL_MESSAGE = _('Já existe um usuário com este e-mail.')
WRONG_PASSWORD_MESSAGE = _('Senha incorreta.')


def normalize_email(email):
    return email.strip().lower() if email else email


class UserAdminCreationForm(AdminUserCreationForm):
    class Meta(AdminUserCreationForm.Meta):
        model = User
        fields = ('email', 'first_name', 'last_name')
        field_classes = {}

    def clean_email(self):
        return normalize_email(self.cleaned_data.get('email'))


class UserAdminChangeForm(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = User
        fields = '__all__'
        field_classes = {}

    def clean_email(self):
        return normalize_email(self.cleaned_data.get('email'))


class SignUpForm(StyledFormMixin, UserCreationForm):
    # Required acceptance of the terms and the privacy policy (RF84); the
    # signup template writes the label with the links.
    accept_terms = forms.BooleanField(
        label=_('Li e aceito os Termos de uso e a Política de privacidade'),
        error_messages={
            'required': _(
                'Para criar a conta, aceite os Termos de uso e a Política de '
                'privacidade.'
            ),
        },
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('first_name', 'last_name', 'email')
        field_classes = {}
        labels = {
            'first_name': _('Nome'),
            'last_name': _('Sobrenome'),
            'email': _('E-mail'),
        }
        error_messages = {
            'email': {
                'unique': DUPLICATE_EMAIL_MESSAGE,
            },
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['first_name'].required = True
        self.fields['last_name'].required = True
        self.fields['first_name'].widget.attrs['autofocus'] = True
        self.fields['email'].widget.attrs.pop('autofocus', None)
        self.fields['first_name'].widget.attrs['autocomplete'] = 'given-name'
        self.fields['last_name'].widget.attrs['autocomplete'] = 'family-name'
        self.fields['email'].widget.attrs['autocomplete'] = 'email'
        self.fields['password1'].widget.attrs['autocomplete'] = 'new-password'
        self.fields['password2'].widget.attrs['autocomplete'] = 'new-password'
        self.fields['password1'].label = _('Senha')
        self.fields['password2'].label = _('Confirmação de senha')

    def clean_email(self):
        return normalize_email(self.cleaned_data.get('email'))

    def save(self, commit=True):
        # Records the version of the terms accepted and when (RF84).
        self.instance.terms_version = settings.TERMS_VERSION
        self.instance.terms_accepted_at = timezone.now()
        return super().save(commit)


class LoginBlockedMixin:
    """Show the block message of RF80 instead of "invalid login".

    The EmailBackend marks `request.login_blocked` when the attempt is
    refused; the message is the same for registered and unknown e-mails.
    """

    def get_invalid_login_error(self):
        if getattr(self.request, 'login_blocked', False):
            return forms.ValidationError(
                LOGIN_BLOCKED_MESSAGE, code='login_blocked',
            )
        return super().get_invalid_login_error()


class LoginForm(LoginBlockedMixin, StyledFormMixin, AuthenticationForm):
    username = forms.EmailField(
        label=_('E-mail'),
        widget=forms.EmailInput(
            attrs={'autofocus': True, 'autocomplete': 'email'},
        ),
    )
    password = forms.CharField(
        label=_('Senha'),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )

    error_messages = {
        'invalid_login': _(
            'E-mail ou senha inválidos. Verifique os dados e tente novamente.'
        ),
        'inactive': _('Esta conta está inativa.'),
    }

    def clean_username(self):
        return normalize_email(self.cleaned_data.get('username'))


class AdminLoginForm(LoginBlockedMixin, AdminAuthenticationForm):
    """Admin login with the same block message (RF80)."""


class UserPasswordResetForm(StyledFormMixin, PasswordResetForm):
    """E-mail form of the password reset (RF76).

    `send_mail` is replaced so the e-mail goes through users/emails.py:
    text + HTML, in the language of the user's profile, failures logged.
    """

    email = forms.EmailField(
        label=_('E-mail'),
        max_length=254,
        widget=forms.EmailInput(
            attrs={'autofocus': True, 'autocomplete': 'email'},
        ),
    )

    def clean_email(self):
        return normalize_email(self.cleaned_data.get('email'))

    def send_mail(
        self, subject_template_name, email_template_name, context,
        from_email, to_email, html_email_template_name=None,
    ):
        path = reverse(
            'password_reset_confirm',
            kwargs={'uidb64': context['uid'], 'token': context['token']},
        )
        action_url = f'{context["protocol"]}://{context["domain"]}{path}'
        send_password_reset_email(context['user'], action_url)


class UserSetPasswordForm(StyledFormMixin, SetPasswordForm):
    """New password of the reset link (RF77)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['new_password1'].label = _('Nova senha')
        self.fields['new_password2'].label = _('Confirmação da nova senha')


class UserPasswordChangeForm(StyledFormMixin, PasswordChangeForm):
    """Password change in the profile (RF78)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['old_password'].label = _('Senha atual')
        self.fields['new_password1'].label = _('Nova senha')
        self.fields['new_password2'].label = _('Confirmação da nova senha')
        self.error_messages = {
            **self.error_messages,
            'password_incorrect': _(
                'A senha atual está incorreta. Digite-a novamente.'
            ),
        }


class CurrentPasswordMixin:
    """`password` field checked against the user's current password."""

    def __init__(self, *args, user, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if not self.user.check_password(password):
            raise forms.ValidationError(
                WRONG_PASSWORD_MESSAGE, code='password_incorrect',
            )
        return password


class EmailChangeForm(CurrentPasswordMixin, StyledFormMixin, forms.Form):
    """New e-mail (unique) + current password (RF79)."""

    new_email = forms.EmailField(
        label=_('Novo e-mail'),
        max_length=254,
        widget=forms.EmailInput(
            attrs={'autofocus': True, 'autocomplete': 'email'},
        ),
    )
    password = forms.CharField(
        label=_('Senha atual'),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )

    def clean_new_email(self):
        email = normalize_email(self.cleaned_data.get('new_email'))
        if email == self.user.email:
            raise forms.ValidationError(
                _('Este já é o e-mail da sua conta.'), code='same_email',
            )
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                DUPLICATE_EMAIL_MESSAGE, code='unique',
            )
        return email


class UserDeleteForm(CurrentPasswordMixin, StyledFormMixin, forms.Form):
    """Current password to delete the account (RF86)."""

    password = forms.CharField(
        label=_('Senha atual'),
        strip=False,
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password'}),
    )


class TermsAcceptForm(StyledFormMixin, forms.Form):
    """Acceptance of a new version of the terms (RF84)."""

    accept_terms = forms.BooleanField(
        label=_('Li e aceito os Termos de uso e a Política de privacidade'),
        error_messages={
            'required': _(
                'Para continuar, aceite os Termos de uso e a Política de '
                'privacidade.'
            ),
        },
    )
