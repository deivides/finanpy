##  Lista de tarefas

> Marque com `X` conforme o andamento: `[ ]` pendente • `[X]` concluído.

### Sprint 0 — Setup do projeto

- [X] **0.1 Ambiente**
  - [X] 0.1.1 Criar o diretório `finanpy` e o ambiente virtual (`python -m venv .venv`).
  - [X] 0.1.2 Ativar o ambiente virtual e instalar Django 5+ (`pip install django`).
  - [X] 0.1.3 Gerar `requirements.txt` com `pip freeze > requirements.txt`.
  - [X] 0.1.4 Criar `.gitignore` (`.venv/`, `__pycache__/`, `db.sqlite3`, `*.pyc`, `.env`).
  - [X] 0.1.5 Inicializar repositório git e fazer o primeiro commit.
- [X] **0.2 Projeto Django**
  - [X] 0.2.1 Criar o projeto com `django-admin startproject core .`.
  - [X] 0.2.2 Criar os apps: `python manage.py startapp users`, `profiles`, `accounts`, `categories`, `transactions`.
  - [X] 0.2.3 Registrar os 5 apps em `INSTALLED_APPS` (usando `'<app>.apps.<App>Config'`).
  - [X] 0.2.4 Ajustar o `name` de cada `AppConfig` e definir `verbose_name` em português (ex.: `'Contas bancárias'`).
- [X] **0.3 Configurações globais (`core/settings.py`)**
  - [X] 0.3.1 Definir `LANGUAGE_CODE = 'pt-br'` (idioma padrão), `LANGUAGES = [('pt-br', 'Português (Brasil)'), ('en-us', 'English (US)')]` e `TIME_ZONE = 'America/Sao_Paulo'`.
  - [X] 0.3.2 Manter `USE_I18N = True` e `USE_TZ = True`.
  - [X] 0.3.3 Configurar `TEMPLATES['DIRS'] = [BASE_DIR / 'templates']`.
  - [X] 0.3.4 Confirmar `DATABASES` com SQLite padrão.
  - [X] 0.3.5 Converter todas as strings do `settings.py` para aspas simples.
  - [X] 0.3.6 Criar o diretório `templates/` e `templates/components/`.
- [X] **0.4 Padrões de código**
  - [X] 0.4.1 Documentar no `README.md` as convenções: inglês no código, pt-BR na UI, aspas simples, PEP 8.
  - [X] 0.4.2 Revisar arquivos gerados pelo `startproject`/`startapp` trocando aspas duplas por simples.

### Sprint 1 — Usuário customizado e base de dados de autenticação

- [X] **1.1 Manager de usuário (`users/managers.py`)**
  - [X] 1.1.1 Criar `UserManager(BaseUserManager)`.
  - [X] 1.1.2 Implementar `create_user(email, password=None, **extra_fields)` com `normalize_email` e validação de e-mail obrigatório.
  - [X] 1.1.3 Implementar `create_superuser` definindo `is_staff=True` e `is_superuser=True`.
- [X] **1.2 Model `User` (`users/models.py`)**
  - [X] 1.2.1 Criar `User(AbstractUser)` com `username = None`.
  - [X] 1.2.2 Definir `email = models.EmailField('e-mail', unique=True)`.
  - [X] 1.2.3 Adicionar `created_at` e `updated_at`.
  - [X] 1.2.4 Definir `USERNAME_FIELD = 'email'` e `REQUIRED_FIELDS = ['first_name', 'last_name']`.
  - [X] 1.2.5 Atribuir `objects = UserManager()`.
  - [X] 1.2.6 Definir `Meta` com `verbose_name = 'usuário'` e `verbose_name_plural = 'usuários'`.
  - [X] 1.2.7 Implementar `__str__` retornando o e-mail.
- [X] **1.3 Configuração e migrations**
  - [X] 1.3.1 Definir `AUTH_USER_MODEL = 'users.User'` no `settings.py`.
  - [X] 1.3.2 Rodar `makemigrations users` e `migrate` (primeira migration do projeto).
  - [X] 1.3.3 Criar superusuário com `createsuperuser` e validar login por e-mail no admin.
- [X] **1.4 Admin de usuários (`users/admin.py`)**
  - [X] 1.4.1 Registrar `User` com `UserAdmin` customizado.
  - [X] 1.4.2 Ajustar `ordering = ('email',)`, `list_display` (email, first_name, last_name, is_staff).
  - [X] 1.4.3 Ajustar `fieldsets` e `add_fieldsets` removendo `username`.
  - [X] 1.4.4 Definir `search_fields = ('email', 'first_name', 'last_name')`.

### Sprint 2 — Design system e templates base

- [X] **2.1 Template base (`templates/base.html`)**
  - [X] 2.1.1 Estrutura HTML5 com `lang="pt-br"`, meta viewport e charset.
  - [X] 2.1.2 Incluir o script do Tailwind CDN (`@tailwindcss/browser@4`).
  - [X] 2.1.3 Incluir a fonte Inter via Google Fonts.
  - [X] 2.1.4 Definir `body` com `bg-slate-950 text-slate-100 font-['Inter'] antialiased min-h-screen`.
  - [X] 2.1.5 Adicionar bloco `<style type="text/tailwindcss">` com os componentes da seção 9.4.
  - [X] 2.1.6 Criar blocos `{% block title %}`, `{% block body %}` e `{% block content %}`.
- [X] **2.2 Layout autenticado (`templates/base_app.html`)**
  - [X] 2.2.1 Estender `base.html` e montar estrutura `flex` com sidebar + área de conteúdo.
  - [X] 2.2.2 Criar topbar mobile com logo e botão de abrir menu.
  - [X] 2.2.3 Incluir `_messages.html` no topo do conteúdo.
  - [X] 2.2.4 Envolver o conteúdo no container padrão (seção 9.7).
- [X] **2.3 Componentes (partials)**
  - [X] 2.3.1 `_sidebar.html`: logo em gradiente, links do menu e botão Sair (form POST com `csrf_token`).
  - [X] 2.3.2 Lógica de item ativo com `request.resolver_match.url_name`.
  - [X] 2.3.3 Script inline mínimo para abrir/fechar sidebar no mobile.
  - [X] 2.3.4 `_navbar_public.html`: logo, "Entrar" e "Cadastre-se" (ou "Ir para o dashboard" se autenticado).
  - [X] 2.3.5 `_messages.html`: renderizar `messages` com cores por `message.tags`.
  - [X] 2.3.6 `_form_field.html`: label, campo, help text e lista de erros.
  - [X] 2.3.7 `_empty_state.html`: recebe `text`, `button_label` e `button_url` via `{% include ... with %}`.
  - [X] 2.3.8 `_pagination.html`: anterior/próxima e página atual, preservando querystring de filtros.
- [X] **2.4 Mixin de formulários (`core/forms.py`)**
  - [X] 2.4.1 Criar `StyledFormMixin` aplicando `form-input` a todos os widgets.
  - [X] 2.4.2 Tratar `CheckboxInput` com classe própria (`h-4 w-4 accent-violet-500`).
  - [X] 2.4.3 Configurar `DateInput` com `type='date'` onde aplicável (nos forms dos apps).
- [X] **2.5 Página inicial pública**
  - [X] 2.5.1 Criar `HomeView(TemplateView)` em `core/views.py`.
  - [X] 2.5.2 Criar `templates/home.html` estendendo `base.html` com navbar pública.
  - [X] 2.5.3 Seção hero: título com gradiente de texto, subtítulo e botões "Cadastre-se" e "Entrar".
  - [X] 2.5.4 Seção de destaques com 3 cards (Contas, Categorias, Transações) em grid responsivo.
  - [X] 2.5.5 Rodapé simples com nome do produto e ano.
  - [X] 2.5.6 Registrar rota `''` com `name='home'` em `core/urls.py`.
- [X] **2.6 Validação visual**
  - [X] 2.6.1 Conferir a home em 375px, 768px e 1280px.
  - [X] 2.6.2 Conferir contraste dos textos sobre o fundo escuro.

### Sprint 3 — Cadastro, login e logout

- [X] **3.1 Formulários (`users/forms.py`)**
  - [X] 3.1.1 Criar `SignUpForm(StyledFormMixin, UserCreationForm)` com `model = User` e `fields = ('first_name', 'last_name', 'email')`.
  - [X] 3.1.2 Definir labels em português (Nome, Sobrenome, E-mail, Senha, Confirmação de senha).
  - [X] 3.1.3 Tornar `first_name` e `last_name` obrigatórios.
  - [X] 3.1.4 Criar `LoginForm(StyledFormMixin, AuthenticationForm)` com label "E-mail" no campo `username`.
  - [X] 3.1.5 Personalizar a mensagem de erro de credenciais inválidas em português.
- [X] **3.2 Views (`users/views.py`)**
  - [X] 3.2.1 Criar `SignUpView(CreateView)` com `SignUpForm` e template `users/signup.html`.
  - [X] 3.2.2 Em `form_valid`, salvar o usuário e chamar `login()` antes do redirecionamento.
  - [X] 3.2.3 Definir `success_url = reverse_lazy('dashboard')`.
  - [X] 3.2.4 Redirecionar usuário já autenticado que acessar `/signup/` para o dashboard.
  - [X] 3.2.5 Criar `UserLoginView(LoginView)` com `LoginForm`, template `users/login.html` e `redirect_authenticated_user = True`.
  - [X] 3.2.6 Usar `LogoutView` nativa (POST).
- [X] **3.3 URLs e settings**
  - [X] 3.3.1 Criar `users/urls.py` com `signup`, `login` e `logout`.
  - [X] 3.3.2 Incluir `users.urls` em `core/urls.py`.
  - [X] 3.3.3 Definir `LOGIN_URL = 'login'`, `LOGIN_REDIRECT_URL = 'dashboard'` e `LOGOUT_REDIRECT_URL = 'home'`.
- [X] **3.4 Templates**
  - [X] 3.4.1 `users/signup.html`: card centralizado, logo, título "Crie sua conta", campos e botão "Cadastrar".
  - [X] 3.4.2 Link "Já tem conta? Entrar" no rodapé do card.
  - [X] 3.4.3 `users/login.html`: card centralizado, título "Bem-vindo de volta", campos e botão "Entrar".
  - [X] 3.4.4 Link "Ainda não tem conta? Cadastre-se" no rodapé do card.
  - [X] 3.4.5 Fundo com glow em gradiente (seção 9.2) nas duas telas.
- [X] **3.5 Dashboard provisório**
  - [X] 3.5.1 Criar `DashboardView(LoginRequiredMixin, TemplateView)` em `core/views.py`.
  - [X] 3.5.2 Criar `templates/dashboard.html` estendendo `base_app.html` com título "Dashboard".
  - [X] 3.5.3 Registrar rota `dashboard/` com `name='dashboard'`.
- [X] **3.6 Validação manual**
  - [X] 3.6.1 Cadastrar usuário novo e confirmar redirecionamento ao dashboard.
  - [X] 3.6.2 Tentar cadastrar e-mail duplicado e conferir mensagem.
  - [X] 3.6.3 Fazer logout e login com e-mail.
  - [X] 3.6.4 Acessar `/dashboard/` deslogado e confirmar redirecionamento ao login.

### Sprint 4 — Perfil

- [X] **4.1 Model `Profile` (`profiles/models.py`)**
  - [X] 4.1.1 Criar `Profile` com `user = OneToOneField(settings.AUTH_USER_MODEL, on_delete=CASCADE, related_name='profile')`.
  - [X] 4.1.2 Adicionar `phone` (`CharField`, `max_length=20`, `blank=True`).
  - [X] 4.1.3 Adicionar `birth_date` (`DateField`, `null=True`, `blank=True`).
  - [X] 4.1.4 Adicionar `created_at` e `updated_at`.
  - [X] 4.1.5 Definir `verbose_name` em português e `__str__`.
  - [X] 4.1.6 Rodar `makemigrations profiles` e `migrate`.
- [X] **4.2 Signal (`profiles/signals.py`)**
  - [X] 4.2.1 Criar receiver `post_save` para `User` que cria o `Profile` quando `created=True`.
  - [X] 4.2.2 Importar o módulo de signals no método `ready()` de `ProfilesConfig`.
  - [X] 4.2.3 Validar criação automática cadastrando um novo usuário.
  - [X] 4.2.4 Criar perfil para o superusuário existente via shell/admin.
- [X] **4.3 Admin**
  - [X] 4.3.1 Registrar `Profile` com `list_display = ('user', 'phone', 'birth_date')`.
- [X] **4.4 Edição de perfil**
  - [X] 4.4.1 Criar `ProfileForm(StyledFormMixin, ModelForm)` com `phone` e `birth_date` (input `type='date'`).
  - [X] 4.4.2 Criar `UserNameForm(StyledFormMixin, ModelForm)` com `first_name` e `last_name`.
  - [X] 4.4.3 Criar `ProfileUpdateView(LoginRequiredMixin, View)` tratando GET e POST dos dois forms juntos.
  - [X] 4.4.4 Exibir mensagem "Perfil atualizado com sucesso." e redirecionar para o próprio perfil.
  - [X] 4.4.5 Criar `profiles/urls.py` com rota `profile/` e incluir em `core/urls.py`.
  - [X] 4.4.6 Criar `profiles/profile_form.html` com card, e-mail exibido como somente leitura e botão "Salvar".
  - [X] 4.4.7 Adicionar link "Perfil" na sidebar.
- [X] **4.5 Ocultar saldos (RF33 / US14)**
  - [X] 4.5.1 Adicionar `hide_balances` (`BooleanField`, `default=False`) ao `Profile` e rodar `makemigrations profiles` e `migrate`.
  - [X] 4.5.2 Criar `BalanceVisibilityToggleView(LoginRequiredMixin, View)` (somente POST) que inverte a preferência e volta para `next` (validado com `url_has_allowed_host_and_scheme`) ou para o dashboard.
  - [X] 4.5.3 Criar a rota `profile/toggle-balances/` (`toggle_balances`).
  - [X] 4.5.4 Criar `BalanceVisibilityMixin` em `core/views.py` (coloca `hide_balances` no contexto) e usar em `DashboardView` e `AccountListView`.
  - [X] 4.5.5 Criar os partials `components/_balance_toggle.html` (botão `btn-ghost` com ícone de olho) e `components/_hidden_balance.html` (`R$ ••••••` em cor neutra).
  - [X] 4.5.6 Mascarar o saldo total, o saldo por conta e as entradas, saídas e resultado do mês no dashboard e o saldo na listagem de contas.
  - [X] 4.5.7 Testes em `profiles/tests.py` (alternância, POST obrigatório, login, `next` seguro, isolamento por usuário, máscara no dashboard, incluindo os totais do mês, e na listagem).

### Sprint 5 — Contas bancárias

- [X] **5.1 Model `Account` (`accounts/models.py`)**
  - [X] 5.1.1 Criar `AccountType(models.TextChoices)`: `CHECKING='checking','Conta corrente'`, `SAVINGS='savings','Poupança'`, `WALLET='wallet','Carteira'`, `INVESTMENT='investment','Investimento'`.
  - [X] 5.1.2 Criar `Account` com `user` (FK, `related_name='accounts'`).
  - [X] 5.1.3 Adicionar `name` (`max_length=100`) e `bank_name` (`max_length=100`, `blank=True`).
  - [X] 5.1.4 Adicionar `account_type` com `choices` e default `CHECKING`.
  - [X] 5.1.5 Adicionar `initial_balance` (`DecimalField(max_digits=12, decimal_places=2, default=0)`).
  - [X] 5.1.6 Adicionar `created_at` e `updated_at`.
  - [X] 5.1.7 Definir `Meta.ordering = ['name']` e `verbose_name` em português.
  - [X] 5.1.8 Implementar `__str__` retornando o nome.
  - [X] 5.1.9 Rodar `makemigrations accounts` e `migrate`.
- [X] **5.2 Admin**
  - [X] 5.2.1 Registrar `Account` com `list_display`, `list_filter = ('account_type',)` e `search_fields`.
- [X] **5.3 Mixin de isolamento por usuário**
  - [X] 5.3.1 Criar `UserQuerySetMixin` em `core/views.py` que filtra `get_queryset()` por `user=self.request.user`.
  - [X] 5.3.2 Documentar no README que toda view de dados do usuário deve usar `LoginRequiredMixin` + `UserQuerySetMixin`.
- [X] **5.4 Formulário**
  - [X] 5.4.1 Criar `AccountForm(StyledFormMixin, ModelForm)` com `name`, `bank_name`, `account_type`, `initial_balance`.
  - [X] 5.4.2 Definir labels em português (Nome, Banco, Tipo, Saldo inicial).
- [X] **5.5 Views**
  - [X] 5.5.1 `AccountListView` (`LoginRequiredMixin`, `UserQuerySetMixin`, `ListView`).
  - [X] 5.5.2 `AccountCreateView` atribuindo `form.instance.user = self.request.user` em `form_valid`.
  - [X] 5.5.3 `AccountUpdateView` com queryset filtrado por usuário.
  - [X] 5.5.4 `AccountDeleteView` com página de confirmação.
  - [X] 5.5.5 Usar `SuccessMessageMixin` com mensagens: "Conta criada com sucesso.", "Conta atualizada com sucesso.".
  - [X] 5.5.6 Exibir mensagem "Conta excluída com sucesso." no `form_valid` da exclusão.
- [X] **5.6 URLs**
  - [X] 5.6.1 Criar `accounts/urls.py` com `account_list`, `account_create`, `account_update`, `account_delete`.
  - [X] 5.6.2 Incluir em `core/urls.py` sob o prefixo `accounts/`.
- [X] **5.7 Templates**
  - [X] 5.7.1 `accounts/account_list.html`: cabeçalho com título "Contas" e botão "Nova conta".
  - [X] 5.7.2 Grid de cards de conta (nome, banco, tipo em badge, saldo atual) com ações Editar/Excluir.
  - [X] 5.7.3 Estado vazio "Você ainda não cadastrou nenhuma conta."
  - [X] 5.7.4 `accounts/account_form.html` reutilizado para criar e editar (título dinâmico).
  - [X] 5.7.5 `accounts/account_confirm_delete.html` com aviso de exclusão das transações vinculadas.
  - [X] 5.7.6 Adicionar link "Contas" na sidebar.
- [X] **5.8 Validação manual**
  - [X] 5.8.1 CRUD completo de contas.
  - [X] 5.8.2 Tentar acessar `/accounts/<pk>/edit/` de outro usuário e confirmar 404.

### Sprint 6 — Categorias

- [X] **6.1 Model `Category` (`categories/models.py`)**
  - [X] 6.1.1 Criar `CategoryType(models.TextChoices)`: `INCOME='income','Entrada'`, `EXPENSE='expense','Saída'`.
  - [X] 6.1.2 Criar `Category` com `user` (FK, `related_name='categories'`), `name` (`max_length=100`) e `category_type`.
  - [X] 6.1.3 Adicionar `created_at` e `updated_at`.
  - [X] 6.1.4 Definir `Meta.ordering = ['category_type', 'name']`.
  - [X] 6.1.5 Definir `UniqueConstraint(fields=['user', 'name', 'category_type'], name='unique_user_category')`.
  - [X] 6.1.6 Implementar `__str__` retornando o nome.
  - [X] 6.1.7 Rodar `makemigrations categories` e `migrate`.
- [X] **6.2 Admin**
  - [X] 6.2.1 Registrar com `list_display = ('name', 'category_type', 'user')` e `list_filter`.
- [X] **6.3 Formulário**
  - [X] 6.3.1 Criar `CategoryForm(StyledFormMixin, ModelForm)` com `name` e `category_type`.
  - [X] 6.3.2 Receber `user` no `__init__` e validar duplicidade no `clean()` com mensagem em português.
  - [X] 6.3.3 Passar `user` via `get_form_kwargs()` nas views de criação e edição.
- [X] **6.4 Views**
  - [X] 6.4.1 `CategoryListView` separando entradas e saídas no contexto.
  - [X] 6.4.2 `CategoryCreateView` atribuindo o usuário.
  - [X] 6.4.3 `CategoryUpdateView` com queryset filtrado.
  - [X] 6.4.4 `CategoryDeleteView` capturando `RestrictedError` e exibindo "Esta categoria possui transações e não pode ser excluída."
  - [X] 6.4.5 Mensagens de sucesso para criar, editar e excluir.
- [X] **6.5 URLs**
  - [X] 6.5.1 Criar `categories/urls.py` com `category_list`, `category_create`, `category_update`, `category_delete`.
  - [X] 6.5.2 Incluir em `core/urls.py` sob `categories/`.
- [X] **6.6 Templates**
  - [X] 6.6.1 `categories/category_list.html` com duas colunas (Entradas / Saídas) em grid responsivo.
  - [X] 6.6.2 Cada item com badge de tipo e ações Editar/Excluir.
  - [X] 6.6.3 Estado vazio por coluna.
  - [X] 6.6.4 `categories/category_form.html` (criar/editar).
  - [X] 6.6.5 `categories/category_confirm_delete.html`.
  - [X] 6.6.6 Adicionar link "Categorias" na sidebar.
- [X] **6.7 Validação manual**
  - [X] 6.7.1 CRUD completo de categorias.
  - [X] 6.7.2 Tentar criar categoria duplicada e conferir erro.

### Sprint 7 — Transações

- [X] **7.1 Model `Transaction` (`transactions/models.py`)**
  - [X] 7.1.1 Criar `TransactionType(models.TextChoices)`: `INCOME='income','Entrada'`, `EXPENSE='expense','Saída'`.
  - [X] 7.1.2 Criar `Transaction` com `user` (FK, `related_name='transactions'`).
  - [X] 7.1.3 Adicionar `account` (FK `Account`, `on_delete=CASCADE`, `related_name='transactions'`).
  - [X] 7.1.4 Adicionar `category` (FK `Category`, `on_delete=RESTRICT`, `related_name='transactions'`).
  - [X] 7.1.5 Adicionar `description` (`max_length=200`), `amount` (`DecimalField(12, 2)` com `MinValueValidator(Decimal('0.01'))`).
  - [X] 7.1.6 Adicionar `transaction_type` com choices e `date` (`DateField`, default `timezone.localdate`).
  - [X] 7.1.7 Adicionar `created_at` e `updated_at`.
  - [X] 7.1.8 Definir `Meta.ordering = ['-date', '-created_at']`.
  - [X] 7.1.9 Implementar `__str__` com descrição e valor.
  - [X] 7.1.10 Rodar `makemigrations transactions` e `migrate`.
- [X] **7.2 Saldo da conta**
  - [X] 7.2.1 Implementar a propriedade `Account.balance` usando `aggregate(Sum)` por tipo de transação.
  - [X] 7.2.2 Tratar `None` do `Sum` com `Coalesce` ou `or Decimal('0')`.
- [X] **7.3 Admin**
  - [X] 7.3.1 Registrar com `list_display = ('date', 'description', 'transaction_type', 'amount', 'account', 'category', 'user')`.
  - [X] 7.3.2 Adicionar `list_filter = ('transaction_type', 'date')` e `date_hierarchy = 'date'`.
- [X] **7.4 Formulário**
  - [X] 7.4.1 Criar `TransactionForm(StyledFormMixin, ModelForm)` com `description`, `amount`, `transaction_type`, `date`, `account`, `category`.
  - [X] 7.4.2 Receber `user` no `__init__` e filtrar `account.queryset` e `category.queryset` pelo usuário.
  - [X] 7.4.3 Configurar `date` com `DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')`.
  - [X] 7.4.4 Validar no `clean()` que `category.category_type == transaction_type`, com erro "A categoria selecionada não corresponde ao tipo da transação."
  - [X] 7.4.5 Definir labels em português (Descrição, Valor, Tipo, Data, Conta, Categoria).
- [X] **7.5 Views**
  - [X] 7.5.1 `TransactionListView` com `paginate_by = 20` e `select_related('account', 'category')`.
  - [X] 7.5.2 Filtro por mês/ano via querystring (`?month=AAAA-MM`) aplicado em `get_queryset()`.
  - [X] 7.5.3 Filtro por tipo via querystring (`?type=income|expense`).
  - [X] 7.5.4 Enviar ao contexto os valores atuais dos filtros e os totais de entradas e saídas do resultado filtrado.
  - [X] 7.5.5 `TransactionCreateView` passando `user` em `get_form_kwargs()` e atribuindo `form.instance.user`.
  - [X] 7.5.6 `TransactionUpdateView` com queryset filtrado e `user` no form.
  - [X] 7.5.7 `TransactionDeleteView` com página de confirmação.
  - [X] 7.5.8 Mensagens de sucesso em português para criar, editar e excluir.
- [X] **7.6 URLs**
  - [X] 7.6.1 Criar `transactions/urls.py` com `transaction_list`, `transaction_create`, `transaction_update`, `transaction_delete`.
  - [X] 7.6.2 Incluir em `core/urls.py` sob `transactions/`.
- [X] **7.7 Templates**
  - [X] 7.7.1 `transactions/transaction_list.html` com cabeçalho e botão "Nova transação".
  - [X] 7.7.2 Barra de filtros (input `month`, select de tipo, botão "Filtrar" e link "Limpar").
  - [X] 7.7.3 Cards de totais do filtro (Entradas / Saídas).
  - [X] 7.7.4 Tabela com Data, Descrição, Categoria, Conta, Valor (cor por tipo) e Ações.
  - [X] 7.7.5 Formatação de valores com `floatformat:2` e localização pt-BR (`USE_THOUSAND_SEPARATOR = True`).
  - [X] 7.7.6 Incluir `_pagination.html` preservando filtros.
  - [X] 7.7.7 Estado vazio "Nenhuma transação encontrada."
  - [X] 7.7.8 `transactions/transaction_form.html` (criar/editar).
  - [X] 7.7.9 `transactions/transaction_confirm_delete.html`.
  - [X] 7.7.10 Adicionar link "Transações" na sidebar.
- [X] **7.8 Validação manual**
  - [X] 7.8.1 Criar entradas e saídas e conferir o saldo das contas.
  - [X] 7.8.2 Tentar salvar transação com tipo incompatível com a categoria.
  - [X] 7.8.3 Testar filtros e paginação.
  - [X] 7.8.4 Tentar excluir categoria com transações e conferir bloqueio.

### Sprint 8 — Dashboard e refinamentos visuais

- [X] **8.1 Dados do dashboard (`DashboardView.get_context_data`)**
  - [X] 8.1.1 Buscar as contas do usuário e calcular o saldo total (soma de `balance`).
  - [X] 8.1.2 Calcular o total de entradas do mês corrente com `aggregate(Sum)`.
  - [X] 8.1.3 Calcular o total de saídas do mês corrente.
  - [X] 8.1.4 Calcular o resultado do mês (entradas − saídas).
  - [X] 8.1.5 Buscar as 5 últimas transações com `select_related`.
- [X] **8.2 Template do dashboard**
  - [X] 8.2.1 Saudação "Olá, {nome}" e mês corrente por extenso.
  - [X] 8.2.2 Card de saldo total com gradiente (`bg-gradient-to-br from-violet-600 to-indigo-700`).
  - [X] 8.2.3 Cards de entradas do mês (esmeralda) e saídas do mês (rosa).
  - [X] 8.2.4 Bloco "Últimas transações" (tabela compacta) com link "Ver todas".
  - [X] 8.2.5 Bloco "Minhas contas" com saldo por conta e link "Gerenciar".
  - [X] 8.2.6 Atalhos "Nova transação", "Nova conta" e "Nova categoria".
  - [X] 8.2.7 Estados vazios para usuário sem contas ou sem transações.
- [X] **8.3 Revisão do design system**
  - [X] 8.3.1 Revisar todas as telas garantindo uso exclusivo dos componentes definidos.
  - [X] 8.3.2 Garantir um único `btn-primary` por tela.
  - [X] 8.3.3 Revisar responsividade em 375px, 768px e 1280px em todas as telas.
  - [X] 8.3.4 Revisar estados de foco dos inputs e botões (acessibilidade por teclado).
  - [X] 8.3.5 Revisar todos os textos da interface (pt-BR, ortografia e consistência).
  - [X] 8.3.6 Adicionar `{% block title %}` específico em cada página ("Transações | Finanpy").
- [X] **8.4 Revisão de código**
  - [X] 8.4.1 Conferir aspas simples em todos os arquivos Python.
  - [X] 8.4.2 Rodar verificação PEP 8 (ex.: `ruff check` ou `flake8`) e corrigir apontamentos.
  - [X] 8.4.3 Conferir que todas as views de dados usam `LoginRequiredMixin` + `UserQuerySetMixin`.
  - [X] 8.4.4 Conferir que todos os models possuem `created_at` e `updated_at`.
  - [X] 8.4.5 Atualizar o `README.md` com instruções de instalação e execução.

### Sprint 9 — Testes automatizados

- [X] **9.1 Testes de `users`**
  - [X] 9.1.1 `UserManager.create_user` cria usuário com e-mail normalizado.
  - [X] 9.1.2 `create_user` sem e-mail levanta `ValueError`.
  - [X] 9.1.3 `create_superuser` define `is_staff` e `is_superuser`.
  - [X] 9.1.4 Cadastro válido cria usuário, autentica e redireciona ao dashboard.
  - [X] 9.1.5 Cadastro com e-mail duplicado retorna erro no form.
  - [X] 9.1.6 Login por e-mail funciona; login inválido exibe erro.
  - [X] 9.1.7 Logout via POST redireciona para a home.
- [X] **9.2 Testes de `profiles`**
  - [X] 9.2.1 Signal cria `Profile` ao criar `User`.
  - [X] 9.2.2 Edição de perfil atualiza `User` e `Profile`.
- [X] **9.3 Testes de `accounts`**
  - [X] 9.3.1 Cálculo de `balance` sem transações retorna o saldo inicial.
  - [X] 9.3.2 Cálculo de `balance` com entradas e saídas.
  - [X] 9.3.3 CRUD via views com usuário autenticado.
  - [X] 9.3.4 Acesso a conta de outro usuário retorna 404.
- [X] **9.4 Testes de `categories`**
  - [X] 9.4.1 Restrição de duplicidade por usuário/nome/tipo.
  - [X] 9.4.2 Exclusão de categoria com transações é bloqueada.
  - [X] 9.4.3 Isolamento entre usuários.
- [X] **9.5 Testes de `transactions`**
  - [X] 9.5.1 Form rejeita valor menor ou igual a zero.
  - [X] 9.5.2 Form rejeita categoria incompatível com o tipo.
  - [X] 9.5.3 Form só lista contas e categorias do usuário.
  - [X] 9.5.4 Filtros por mês e tipo retornam os registros corretos.
  - [X] 9.5.5 Isolamento entre usuários.
- [X] **9.6 Testes do dashboard e home**
  - [X] 9.6.1 Home responde 200 para anônimos.
  - [X] 9.6.2 Dashboard redireciona anônimos ao login.
  - [X] 9.6.3 Totais do mês e saldo total calculados corretamente.
- [X] **9.7 Cobertura**
  - [X] 9.7.1 Instalar `coverage` e medir cobertura (`coverage run manage.py test`).
  - [X] 9.7.2 Atingir cobertura mínima de 80%.

### Sprint 10 — Docker

- [X] **10.1 Variáveis de ambiente**
  - [X] 10.1.1 Ler `SECRET_KEY`, `DEBUG` e `ALLOWED_HOSTS` de variáveis de ambiente com `os.environ.get`.
  - [X] 10.1.2 Criar `.env.example` documentando as variáveis (reescrito só com as que o `settings.py` lê: `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `SQLITE_PATH`).
- [X] **10.2 Dockerfile**
  - [X] 10.2.1 Criar `Dockerfile` baseado em `python:3.14-slim` (mesma versão do `.venv`; o PRD original citava 3.12).
  - [X] 10.2.2 Instalar dependências a partir do `requirements.txt` (sem `ruff`/`coverage`, que saíram do arquivo).
  - [X] 10.2.3 Rodar `collectstatic` no build (`STATIC_ROOT = BASE_DIR / 'staticfiles'`, ignorado pelo git).
  - [X] 10.2.4 Definir comando de execução (`migrate` + servidor).
- [X] **10.3 Docker Compose**
  - [X] 10.3.1 Criar `docker-compose.yml` com o serviço `web`.
  - [X] 10.3.2 Montar volume para persistir o `db.sqlite3` (volume `finanpy_data` em `/app/data`, via `SQLITE_PATH`).
  - [X] 10.3.3 Criar `.dockerignore`.
- [X] **10.4 Documentação**
  - [X] 10.4.1 Atualizar o `README.md` com instruções de execução via Docker.
  - [X] 10.4.2 Validar a subida completa do sistema com `docker compose up` (páginas respondendo, estáticos do admin, banco persistindo após `down`/`up`, 500 testes passando no container).

### Sprint 11 — Multimoeda, etapa 1 (RF34–RF37 / US15)

- [X] **11.1 Moeda da conta**
  - [X] 11.1.1 Criar `Currency` (`TextChoices`: BRL, EUR, USD, GBP) e `CURRENCY_SYMBOLS` em `accounts/models.py`.
  - [X] 11.1.2 Adicionar `Account.currency` (`CharField(max_length=3)`, `default=BRL`), rodar `makemigrations accounts` e `migrate`.
  - [X] 11.1.3 Exibir `currency` em `list_display` e `list_filter` do admin.
- [X] **11.2 Formulários**
  - [X] 11.2.1 Adicionar o campo "Moeda" ao `AccountForm`.
  - [X] 11.2.2 Exigir a confirmação `confirm_currency_change` ao trocar a moeda de uma conta com transações (campo só existe nesse caso).
  - [X] 11.2.3 Mostrar a moeda nas opções de conta do `TransactionForm` (`AccountChoiceField`: "AIB (EUR)").
- [X] **11.3 Formatação**
  - [X] 11.3.1 Criar os filtros `money` e `currency_symbol` em `accounts/templatetags/money.py`.
  - [X] 11.3.2 Trocar todo `R$` fixo dos templates pelo filtro `money` (dashboard, contas, transações, exclusão de transação).
  - [X] 11.3.3 Manter o símbolo da moeda nos valores ocultos (`_hidden_balance.html` recebe `currency`).
  - [X] 11.3.4 Mostrar a moeda como badge na listagem de contas.
- [X] **11.4 Totais por moeda**
  - [X] 11.4.1 Criar `core/currency.py` (`user_currencies`, `transaction_totals_by_currency`).
  - [X] 11.4.2 Dashboard: `currency_totals` com saldo, entradas, saídas e resultado do mês por moeda.
  - [X] 11.4.3 Listagem de transações: totais filtrados por moeda.
- [X] **11.5 Testes e documentação**
  - [X] 11.5.1 Testes dos filtros, da moeda da conta, da confirmação de troca, do dashboard e da listagem multimoeda; adaptar os testes existentes a `currency_totals`.
  - [X] 11.5.2 Atualizar PRD (RF34–RF37, RF26/RF27, US15, schema, riscos R11/R12 e backlog 12.1) e `docs/`.

### Sprint 12 — Idioma e fuso horário, etapa 2 (RF38–RF43 / RNF19 / US16–US17)

- [X] **12.1 Configuração**
  - [X] 12.1.1 Instalar o gettext no Windows (ferramenta de desenvolvimento, fora do `requirements.txt`) e documentar em `docs/setup.md`.
  - [X] 12.1.2 Adicionar `django.middleware.locale.LocaleMiddleware` depois de `SessionMiddleware` e antes de `CommonMiddleware`.
  - [X] 12.1.3 Definir `LOCALE_PATHS = [BASE_DIR / 'locale']` e trocar o inglês de `LANGUAGES` para `('en-gb', 'English (UK)')` (hoje é `en-us`, definido na tarefa 0.3.1).
  - [X] 12.1.4 Incluir `path('i18n/', include('django.conf.urls.i18n'))` em `core/urls.py` (sem `i18n_patterns`).
  - [X] 12.1.5 Trocar o `<html lang="pt-br">` fixo do `base.html` por `{{ LANGUAGE_CODE }}`.
- [X] **12.2 Preferências no perfil**
  - [X] 12.2.1 Adicionar `Profile.language` (`CharField`, choices `settings.LANGUAGES`, padrão `pt-br`) e `Profile.timezone` (`CharField`, padrão `America/Sao_Paulo`); rodar `makemigrations profiles` e `migrate`.
  - [X] 12.2.2 Adicionar "Idioma" e "Fuso horário" ao `ProfileForm`, na seção "Preferências" do template; o fuso é um select com `zoneinfo.available_timezones()` em ordem alfabética, validado contra a mesma lista.
  - [X] 12.2.3 No cadastro (`SignUpView.form_valid`), gravar o idioma ativo (`get_language()`) no perfil criado pelo signal.
- [X] **12.3 Ativação por requisição**
  - [X] 12.3.1 Criar `core/middleware.py` com `UserPreferencesMiddleware`, depois de `AuthenticationMiddleware`: para usuário autenticado, ativa `Profile.language` (`translation.activate` + `request.LANGUAGE_CODE`) e `Profile.timezone` (`timezone.activate(ZoneInfo(...))`); usuário sem perfil fica nos padrões.
  - [X] 12.3.2 Conferir que dashboard e formulário de transação usam `timezone.localdate()` (fuso ativo) para "hoje" e "mês corrente".
- [X] **12.4 Troca de idioma**
  - [X] 12.4.1 Criar `LanguageUpdateView(LoginRequiredMixin, View)` (somente POST) em `profiles`: valida o idioma contra `LANGUAGES`, salva `Profile.language`, grava o cookie `settings.LANGUAGE_COOKIE_NAME` e volta para `next` validado com `url_has_allowed_host_and_scheme` (ou para o dashboard).
  - [X] 12.4.2 Criar a rota `profile/language/` (`language_update`).
  - [X] 12.4.3 Criar `components/_language_switcher.html` ("PT" / "EN") e usá-lo na sidebar (para `language_update`) e na navbar pública (para `set_language`).
- [X] **12.5 Marcação dos textos (português como origem)**
  - [X] 12.5.1 Templates: `{% load i18n %}`, `{% translate %}` e `{% blocktranslate %}` em todos os textos, inclusive `aria-label`, `title`, estados vazios e o JavaScript inline da sidebar.
  - [X] 12.5.2 Models: `verbose_name` e choices (`AccountType`, `CategoryType`, `TransactionType`, `Currency`) com `gettext_lazy`.
  - [X] 12.5.3 Forms: rótulos, ajudas e mensagens de erro com `gettext_lazy`, inclusive `BLANK_CHOICE_LABEL` do `StyledFormMixin` e os `empty_label` dos selects.
  - [X] 12.5.4 Views: mensagens de sucesso e de erro com `gettext` / `gettext_lazy`.
- [X] **12.6 Datas e números**
  - [X] 12.6.1 Trocar `date:"d/m/Y"` por `date:"SHORT_DATE_FORMAT"` nos templates (dashboard, listagem e exclusão de transação).
  - [X] 12.6.2 Trocar o rótulo do mês do dashboard (`'F \d\e Y'|lower`) por `date:"YEAR_MONTH_FORMAT"` dentro de um `{% blocktranslate %}`.
  - [X] 12.6.3 Conferir que o filtro `money` segue o idioma ativo (`€ 1.234,56` / `€ 1,234.56`).
- [X] **12.7 Traduções**
  - [X] 12.7.1 Rodar `makemessages -l en_GB`, traduzir o `locale/en_GB/LC_MESSAGES/django.po` e rodar `compilemessages`.
  - [X] 12.7.2 Versionar o `.po` e o `.mo` (RNF19).
- [X] **12.8 Testes**
  - [X] 12.8.1 Middleware: idioma e fuso do perfil ativados; visitante segue `Accept-Language`; usuário sem perfil fica nos padrões.
  - [X] 12.8.2 `LanguageUpdateView`: POST obrigatório, login, idioma inválido rejeitado, cookie gravado, `next` seguro, isolamento por usuário.
  - [X] 12.8.3 Telas principais renderizadas em `en-gb` (textos-chave, datas `d/m/Y`, números `1,234.56`) e em `pt-br` (comportamento atual).
  - [X] 12.8.4 Fuso: totais do mês na virada do mês com fusos diferentes; data padrão da nova transação.
  - [X] 12.8.5 Cadastro grava o idioma ativo no perfil; formulário de perfil valida idioma e fuso.
- [X] **12.9 Documentação**
  - [X] 12.9.1 Marcar US16–US17 e as tarefas desta sprint; atualizar `docs/` (setup do gettext, estrutura, design system) e o `CLAUDE.md` (convenção de textos com `gettext`).

### Sprint 13 — Conta principal e transferências, etapa 3 (RF44–RF53 / US18–US19)

- [X] **13.1 Conta principal**
  - [X] 13.1.1 Adicionar `Account.is_main` (`BooleanField`, padrão `False`), `UniqueConstraint` condicional (uma principal por usuário) e ordenação `['-is_main', 'name']`; migração `accounts.0003_account_is_main` marca a conta mais antiga de cada usuário como principal.
  - [X] 13.1.2 `AccountForm` recebe `user` (`UserFormKwargsMixin` nas views de criar/editar): campo "Conta principal" marcado e bloqueado na primeira conta e na principal atual; ao salvar uma nova principal, desmarca a anterior na mesma transação de banco.
  - [X] 13.1.3 `AccountDeleteView` bloqueia a exclusão da principal enquanto houver outras contas (`locked_main` no contexto, aviso na tela de confirmação).
  - [X] 13.1.4 Conta principal pré-selecionada no `TransactionForm` (nova transação).
  - [X] 13.1.5 Badge `badge-main` ("Principal") no `base.html`, na listagem de contas e no dashboard.
- [X] **13.2 Transferências (app `transfers`)**
  - [X] 13.2.1 Criar o app `transfers` e o model `Transfer` (`from_account`/`to_account` com `RESTRICT`, `amount`, `received_amount`, `description` opcional, `date`, `CheckConstraint` origem ≠ destino); registrar no admin.
  - [X] 13.2.2 `Account.balance` passa a considerar transferências enviadas (`amount`) e recebidas (`received_amount`); `Account.has_movements()` para a confirmação de troca de moeda.
  - [X] 13.2.3 `TransferForm`: contas do usuário, origem padrão = principal, origem ≠ destino, valor recebido = enviado na mesma moeda e obrigatório entre moedas.
  - [X] 13.2.4 Views CRUD (`transfer_list`, `transfer_create` com `?from_account=<pk>`, `transfer_update`, `transfer_delete`) e rotas em `/transfers/`.
  - [X] 13.2.5 `AccountDeleteView` captura `RestrictedError` quando a conta tem transferências.
- [X] **13.3 Templates**
  - [X] 13.3.1 `transfers/transfer_list.html`, `transfer_form.html` e `transfer_confirm_delete.html` (valores em cor neutra; entre moedas, enviado → recebido).
  - [X] 13.3.2 Item "Transferências" na sidebar, ação "Transferir" em cada conta (com 2+ contas) e atalho "Nova transferência" no dashboard.
- [X] **13.4 Traduções**
  - [X] 13.4.1 `makemessages -l en_GB`, traduzir os textos novos e `compilemessages`.
- [X] **13.5 Testes**
  - [X] 13.5.1 Conta principal: primeira conta, troca, não desmarca, por usuário, ordenação/badge, exclusão bloqueada.
  - [X] 13.5.2 Transferências: saldos (mesma moeda e entre moedas), totais do mês inalterados, validações do form, isolamento, CRUD, conta com transferências não excluível, exclusão do usuário, telas em `en-gb`.
- [X] **13.6 Documentação**
  - [X] 13.6.1 Atualizar PRD (RF15, RF30, RF37, RF44–RF53, schema, URLs, design system, US18–US19, R16–R17, backlog 12.1), `docs/` e `CLAUDE.md`.

### Sprint 14 — Redesign com modo claro e escuro (seção 9 / RF54–RF55 / US20)

- [X] **14.1 Tema no perfil**
  - [X] 14.1.1 Adicionar `Profile.theme` (`Theme`: `system`, `light`, `dark`; padrão `system`) e a migração `profiles.0004_profile_theme`.
  - [X] 14.1.2 `UserPreferencesMiddleware` põe o tema em `request.theme` (visitantes e usuários sem perfil: `system`); `base.html` escreve `<html data-theme>`.
  - [X] 14.1.3 Campo "Tema" na seção "Preferências" do `ProfileForm` (ausente no POST = `system`).
  - [X] 14.1.4 `ThemeUpdateView` (POST, `next` seguro) na rota `profile/theme/` (`theme_update`) e `components/_theme_switcher.html` na sidebar.
- [X] **14.2 Design system**
  - [X] 14.2.1 Tokens de cor como variáveis CSS por modo (`:root`, `[data-theme="dark"]`, `prefers-color-scheme` para `system`), expostos por `@theme inline`; contraste WCAG AA conferido nos dois modos.
  - [X] 14.2.2 Reescrever os componentes do `base.html`: botões em pílula, cards `rounded-[30px]` sem sombra, campos com foco verde, badges, avisos (`notice-*`), tabela, menu, seletores segmentados, títulos (`page-title`...), logo (`_logo.html`) e favicon verdes; Inter 900.
  - [X] 14.2.3 Trocar todas as cores fixas dos templates (e o checkbox do `StyledFormMixin`) pelos tokens; nenhum `slate-*`, `violet-*`, `emerald-*`, `rose-*`... restante.
  - [X] 14.2.4 Home com hero display alinhado à esquerda; card de saldo do dashboard em verde.
  - [X] 14.2.5 Compilar o bloco com o Tailwind v4 CLI (fora do projeto) e conferir que toda classe dos templates existe no CSS gerado.
- [X] **14.3 Traduções e testes**
  - [X] 14.3.1 `makemessages`/`compilemessages` (tema e classes dentro de textos traduzidos).
  - [X] 14.3.2 Testes do tema: padrão `system`, visitantes, troca pela sidebar, tema inválido, `next` inseguro, POST obrigatório, login, formulário do perfil.
- [X] **14.4 Documentação**
  - [X] 14.4.1 Reescrever a seção 9 do PRD e `docs/design-system.md`; RNF03, RF54–RF55, US20, R18, schema e URLs; `docs/` e `CLAUDE.md`.

### Sprint 15 — Tutorial de primeiro acesso em missões (RF56–RF58 / US21)

- [X] **15.1 Perfil**
  - [X] 15.1.1 Adicionar `Profile.onboarding_completed` (`BooleanField`, padrão `False`); a migração `profiles.0005_profile_onboarding_completed` marca os perfis existentes como `True` (só contas novas veem o tutorial).
  - [X] 15.1.2 `UserPreferencesMiddleware` põe `request.onboarding_active` (perfil com o tutorial pendente), sem consulta extra.
- [X] **15.2 Missões**
  - [X] 15.2.1 `profiles/onboarding.py`: missões (conta, categoria, transação), estado vindo dos dados do usuário e etapas da tela atual (destaque no dashboard, dica nos formulários, missão atual nas outras telas, recapitulação com "Próximo" quando tudo já foi cumprido).
  - [X] 15.2.2 `OnboardingUpdateView` (POST, `action` = `complete`/`skip`/`restart`, `next` seguro) na rota `profile/onboarding/` (`onboarding_update`), com mensagens de sucesso.
- [X] **15.3 Templates**
  - [X] 15.3.1 Classes `tour-spotlight`, `tour-popover` e `tour-arrow` no `base.html`.
  - [X] 15.3.2 `components/_onboarding.html` (etapas via `json_script` + JavaScript inline: destaque, balão com seta, reposiciona no scroll/resize, "Pular tutorial"), incluído no `base_app.html`.
  - [X] 15.3.3 Atributos `data-tour` nos alvos (atalhos e card de saldo do dashboard, botões de criação no cabeçalho das listagens) e "Refazer tutorial" no perfil.
- [X] **15.4 Traduções**
  - [X] 15.4.1 `makemessages -l en_GB`, traduzir os textos novos e `compilemessages`.
- [X] **15.5 Testes**
  - [X] 15.5.1 Migração/padrões, etapas por estado e por tela, view (POST, login, ações, `next` inseguro, isolamento), tutorial ausente para quem concluiu, telas em `en-gb`.
- [X] **15.6 Documentação**
  - [X] 15.6.1 Marcar US21 e as tarefas; atualizar `docs/` e o `CLAUDE.md`.

### Sprint 16 — Missão bônus e dicas contextuais (RF59–RF61 / US22–US23)

- [X] **16.1 Perfil**
  - [X] 16.1.1 Adicionar `Profile.onboarding_bonus` (`BooleanField`, padrão `False`) e `Profile.seen_tips` (`JSONField`, padrão `[]`); a migração `profiles.0006` marca todas as dicas como vistas nos perfis existentes.
  - [X] 16.1.2 `UserPreferencesMiddleware` põe `request.pending_tips` (dicas ainda não vistas), sem consulta extra.
- [X] **16.2 Missão bônus e dicas**
  - [X] 16.2.1 `profiles/onboarding.py`: missões com verificação própria (`is_done`), missão bônus (segunda conta, primeira transferência), oferta no balão final (só se a bônus ainda não estiver cumprida) e destaque final em "Minhas contas".
  - [X] 16.2.2 Dicas (`TIPS`: ocultar saldos, idioma e tema, conta principal, filtros de transações) com página e alvo; etapas `tip` só depois do tutorial.
  - [X] 16.2.3 `OnboardingUpdateView`: ações `bonus`, `tip` e `tips_off`; `restart` também zera as dicas e a missão bônus.
- [X] **16.3 Templates**
  - [X] 16.3.1 Classe `tour-spotlight-soft` no `base.html`; `_onboarding.html` com o modo `tip` (primeira dica com alvo visível, "Entendi", "Não mostrar dicas") e o botão "Missão bônus".
  - [X] 16.3.2 Atributos `data-tour` novos: `transfer-create` (dashboard e listagem de transferências), `accounts` (dashboard), `balance-toggle`, `preferences` (rodapé da sidebar e botão do menu no mobile), `main-account` e `transaction-filters`.
- [X] **16.4 Traduções**
  - [X] 16.4.1 `makemessages -l en_GB`, traduzir os textos novos e `compilemessages`.
- [X] **16.5 Testes**
  - [X] 16.5.1 Migração, oferta e etapas da missão bônus, dicas por página e por estado, ações da view, isolamento, telas em `en-gb`.
- [X] **16.6 Documentação**
  - [X] 16.6.1 Marcar US22–US23 (e as US01–US20 já implementadas) e as tarefas; atualizar `docs/` e o `CLAUDE.md`.

### Sprint 17 — Confirmação de e-mail e boas-vindas (RF62–RF67 / US24–US25)

- [X] **17.1 Configuração de e-mail**
  - [X] 17.1.1 Ler `EMAIL_BACKEND` (padrão console), `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL` e `SITE_URL` de variáveis de ambiente (RNF24, seção 8.5) e documentá-las no `.env.example`.
- [X] **17.2 Modelo**
  - [X] 17.2.1 Adicionar `User.email_verified` (`BooleanField`, padrão `False`), `email_verified_at` e `verification_sent_at` (`DateTimeField`, nulos); a migração marca os usuários existentes como confirmados (RF67).
  - [X] 17.2.2 Exibir `email_verified` em `list_display` e `list_filter` do admin de usuários.
- [X] **17.3 Token e envio**
  - [X] 17.3.1 `users/tokens.py`: token do link com validade de 3 dias e uso único (o hash inclui `email_verified`).
  - [X] 17.3.2 `users/emails.py`: `send_verification_email(user, request)` e `send_welcome_email(user, request)`, com `EmailMultiAlternatives` (texto + HTML), assunto e corpo no idioma do perfil (`translation.override`), `try/except` com log da falha; retornam se o envio deu certo.
  - [X] 17.3.3 Templates `templates/emails/base_email.html`, `verify_email.*` e `welcome.*` (estilos inline, seção 9.10).
- [X] **17.4 Views**
  - [X] 17.4.1 `SignUpView.form_valid` envia o e-mail de confirmação e grava `verification_sent_at`; com falha, mensagem de aviso (RF66).
  - [X] 17.4.2 `EmailVerifyView` (GET, sem login, rota `verify-email/<uidb64>/<token>/`): confirma, envia as boas-vindas só na transição, mensagem e redireciona ao dashboard ou ao login; link inválido/expirado/usado renderiza `users/verify_email_invalid.html`.
  - [X] 17.4.3 `EmailVerificationResendView` (POST, login, rota `verify-email/resend/`): limite de 1 envio a cada 2 minutos, `next` seguro, mensagens; usuário já confirmado recebe mensagem informativa.
- [X] **17.5 Templates**
  - [X] 17.5.1 `components/_email_verification_notice.html` no `base_app.html` (só para usuário não confirmado), com "Reenviar link".
  - [X] 17.5.2 `users/verify_email_invalid.html` no layout público.
- [X] **17.6 Traduções**
  - [X] 17.6.1 `makemessages -l en_GB`, traduzir os textos novos (inclusive os e-mails) e `compilemessages`.
- [X] **17.7 Testes**
  - [X] 17.7.1 Cadastro envia um e-mail (`mail.outbox`) com link válido, no idioma ativo; falha de SMTP não impede o cadastro.
  - [X] 17.7.2 Link: confirma sem login e em outra sessão; expirado (3 dias), adulterado e reutilizado são recusados; boas-vindas enviadas uma única vez.
  - [X] 17.7.3 Reenvio: POST obrigatório, login, limite de 2 minutos, `next` inseguro, usuário já confirmado.
  - [X] 17.7.4 Aviso aparece só para não confirmados; migração marca existentes; e-mails em `en-gb`.
- [X] **17.8 Documentação**
  - [X] 17.8.1 Marcar US24–US25 e as tarefas; atualizar `docs/` (e-mail no desenvolvimento: backend de console) e o `CLAUDE.md`.

### Sprint 18 — Segurança da conta e privacidade (RF76–RF86 / RNF28 / US31–US36)

- [X] **18.1 Base**
  - [X] 18.1.1 `CACHES` com `DatabaseCache` (tabela `finanpy_cache`); documentar `createcachetable` em `docs/setup.md` (RNF28).
  - [X] 18.1.2 `core/ratelimit.py`: contador por chave e janela no cache, `client_ip(request)` com `BEHIND_PROXY` (padrão `False`, lido de variável de ambiente).
  - [X] 18.1.3 Adicionar `User.pending_email`, `email_change_sent_at`, `terms_version` e `terms_accepted_at`; rodar `makemigrations users` e `migrate` (usuários existentes com `terms_version` vazio).
  - [X] 18.1.4 `PASSWORD_RESET_TIMEOUT = 3600`, `TERMS_VERSION` e `CONTACT_EMAIL` (variável de ambiente) no `settings.py` e no `.env.example`.
- [X] **18.2 Recuperação de senha (RF76–RF77)**
  - [X] 18.2.1 Rotas e views nativas `PasswordReset*` com `StyledFormMixin`, templates no design system e link "Esqueci minha senha" no login.
  - [X] 18.2.2 E-mail `password_reset` (texto + HTML, idioma do perfil via `send_mail` sobrescrito no form) e resposta sempre igual.
  - [X] 18.2.3 Ao definir a nova senha: confirmar o e-mail (com boas-vindas, se ainda não confirmado), alerta de segurança e redirecionar ao login com mensagem.
- [X] **18.3 Troca de senha e de e-mail (RF78–RF79)**
  - [X] 18.3.1 `PasswordChangeView` em `profile/password/` (sessão atual mantida, mensagem, alerta).
  - [X] 18.3.2 `EmailChangeForm` (novo e-mail único + senha atual), `EmailChangeView`, `EmailChangeConfirmView` (token com `pending_email` e hash da senha, 3 dias) e `EmailChangeCancelView`.
  - [X] 18.3.3 E-mails `email_change` (ao novo endereço) e `email_changed` (alerta ao antigo, endereço novo mascarado).
- [X] **18.4 Proteção contra abuso (RF80–RF82)**
  - [X] 18.4.1 `users.backends.EmailBackend` (subclasse do `ModelBackend`) com bloqueio por e-mail (5 em 15 min) e por IP (20 em 15 min), zerado no login certo; `AUTHENTICATION_BACKENDS`; mensagem de bloqueio no `LoginForm` e no admin; log das recusas.
  - [X] 18.4.2 Limites de recuperação de senha (2 min por e-mail, 10/h por IP), cadastro (5/h por IP) e troca de e-mail (2 min por usuário).
  - [X] 18.4.3 E-mail `password_changed` com data e hora no fuso do perfil.
- [X] **18.5 Termos e privacidade (RF83–RF84)**
  - [X] 18.5.1 Templates `legal/terms.html` e `legal/privacy.html` com o conteúdo mínimo do RF83 (marcados para tradução), `TermsView` e `PrivacyView`.
  - [X] 18.5.2 `components/_footer_public.html` em home, login, cadastro, recuperação de senha e páginas legais; links no rodapé dos e-mails.
  - [X] 18.5.3 Caixa de aceite obrigatória no `SignUpForm`, gravando `terms_version` e `terms_accepted_at`.
  - [X] 18.5.4 `TermsAcceptanceMiddleware` (depois do `UserPreferencesMiddleware`) e `TermsAcceptView` em `terms/accept/`, com as rotas liberadas do RF84.
  - [X] 18.5.5 Ajustar os helpers dos testes existentes para criar usuários com os termos aceitos (senão o middleware redireciona).
- [X] **18.6 Exportação e exclusão (RF85–RF86)**
  - [X] 18.6.1 `users/export.py` (ZIP em memória com `zipfile` + `csv`, UTF-8 com BOM) e `DataExportView` (POST) em `profile/export/`.
  - [X] 18.6.2 `UserDeleteView` em `profile/delete/`: senha atual, bloqueio para `is_staff`, exclusão, logout, mensagem na home e e-mail `account_deleted` (dados do e-mail lidos antes de excluir).
  - [X] 18.6.3 Seção "Segurança e privacidade" no perfil (alterar senha, alterar e-mail, troca pendente, exportar, termos, zona de perigo).
- [X] **18.7 Traduções**
  - [X] 18.7.1 `makemessages -l en_GB`, traduzir os textos novos (inclusive termos, política e e-mails) e `compilemessages`.
- [X] **18.8 Testes**
  - [X] 18.8.1 Recuperação: resposta igual com e sem conta, e-mail no idioma do perfil, link de 1 hora e de uso único, sessões antigas encerradas, e-mail não confirmado passa a confirmado, alerta enviado.
  - [X] 18.8.2 Troca de senha (sessão mantida, alerta) e de e-mail (senha errada, e-mail em uso, confirmação, cancelamento, token inválido após troca de senha, alerta ao antigo, login com o novo).
  - [X] 18.8.3 Bloqueio do login por e-mail e por IP (site e admin), desbloqueio após a janela, mensagem igual para e-mail inexistente, `X-Forwarded-For` forjado sem `BEHIND_PROXY`; limites de recuperação, cadastro e troca de e-mail.
  - [X] 18.8.4 Termos: aceite obrigatório no cadastro, redirecionamento por versão antiga, rotas liberadas, páginas públicas em `en-gb`.
  - [X] 18.8.5 Exportação: conteúdo, isolamento e POST obrigatório. Exclusão: senha errada, `is_staff`, todos os dados apagados (inclusive com transferências; o caso "com avaliação" fica para a Sprint 19, quando o app `reviews` existir), logout, e-mail.
- [ ] **18.9 Validação manual**
  - [ ] 18.9.1 Fluxos de recuperação, troca de senha e e-mail, aceite de termos, exportação (abrir os CSV no Excel) e exclusão, a 375/768/1280px, nos modos claro e escuro. (Smoke funcional feito via Django test client — 11/11 ok; falta a passada visual e o Excel.)
- [X] **18.10 Documentação**
  - [X] 18.10.1 Marcar US31–US36 e as tarefas; atualizar `docs/` e o `CLAUDE.md` (cache, termos, novas rotas e e-mails).

### Sprint 19 — Avaliações do Finanpy (RF68–RF75 / US26–US29)

- [X] **19.1 App e modelo**
  - [X] 19.1.1 Criar o app `reviews` e o model `Review` (`user` OneToOne `CASCADE`, `rating` 1–5 com `CheckConstraint`, `comment`, `allow_publish`, `status` em `TextChoices`, `moderated_at`, campos de auditoria).
  - [X] 19.1.2 Adicionar `Profile.review_prompt_snoozed_until`, `review_prompt_dismissed` e `review_request_sent_at`; rodar `makemigrations` e `migrate`.
  - [X] 19.1.3 Admin: `list_display`, filtros por situação/nota/autorização, busca por e-mail e ações "Aprovar" e "Rejeitar" (gravam `moderated_at`).
- [X] **19.2 Regras**
  - [X] 19.2.1 `reviews/eligibility.py`: constantes (7 dias, 5 transações, 30 dias de adiamento, 14 dias para o e-mail, 3 avaliações mínimas na home) e funções `can_review`, `should_show_prompt` e `users_for_review_request`.
- [X] **19.3 Formulário e views**
  - [X] 19.3.1 `ReviewForm` (`StyledFormMixin`): nota em `RadioSelect` 1–5, comentário de 10 a 500 caracteres, autorização desmarcada.
  - [X] 19.3.2 `ReviewView` (login, rota `review/`): cria ou edita a própria avaliação; edição volta para `pending`; sem e-mail confirmado, mostra o aviso sem o formulário.
  - [X] 19.3.3 `ReviewDeleteView` (rota `review/delete/`) com confirmação e mensagem.
  - [X] 19.3.4 `ReviewPromptUpdateView` (POST, rota `review/prompt/`, `action` = `snooze` ou `dismiss`, `next` seguro).
  - [X] 19.3.5 Link "Minha avaliação" no perfil, quando houver avaliação ou o usuário puder avaliar.
- [X] **19.4 Pedido por e-mail**
  - [X] 19.4.1 Comando `send_review_requests` (com `--dry-run`): envia um único e-mail por usuário elegível (14 dias), grava `review_request_sent_at`, usa `SITE_URL` e o idioma do perfil; falhas não interrompem o lote.
  - [X] 19.4.2 Templates `templates/emails/review_request.*`.
- [X] **19.5 Templates**
  - [X] 19.5.1 Classes `rating-stars` e `rating-input` no `base.html`; `components/_rating_stars.html`.
  - [X] 19.5.2 `components/_review_prompt.html` no dashboard (fora do tutorial).
  - [X] 19.5.3 `reviews/review_form.html` e `review_confirm_delete.html`.
  - [X] 19.5.4 Seção "O que dizem nossos usuários" na `home.html` (`HomeView` com média, quantidade e até 6 avaliações publicáveis; mínimo de 3).
- [X] **19.6 Traduções**
  - [X] 19.6.1 `makemessages -l en_GB`, traduzir os textos novos e `compilemessages`.
- [X] **19.7 Testes**
  - [X] 19.7.1 Elegibilidade (cada critério isolado), card no dashboard, adiamento e "não perguntar mais".
  - [X] 19.7.2 Formulário: validações, uma avaliação por usuário, edição volta a pendente, exclusão, e-mail não confirmado, isolamento.
  - [X] 19.7.3 Comando: envia uma vez, respeita `dismissed`, quem já avaliou e `--dry-run`; links com `SITE_URL`; idioma.
  - [X] 19.7.4 Admin: ações aprovar/rejeitar. Home: só aprovadas e autorizadas, mínimo de 3, média, limite de 6, `en-gb`.
- [ ] **19.8 Validação manual**
  - [ ] 19.8.1 Card, formulário (teclado e leitor de tela nas estrelas) e seção da home a 375/768/1280px, nos modos claro e escuro. (Estrelas via RadioSelect + CSS :has(), sem JS — teclado nativo; falta a passada visual no navegador.)
- [X] **19.9 Documentação**
  - [X] 19.9.1 Marcar US26–US29 e as tarefas; atualizar `docs/` (moderação no admin, comando agendado) e o `CLAUDE.md`.

### Sprint 20 — Produção (RNF20–RNF27 / US30)

- [X] **20.1 Dependências e configurações**
  - [X] 20.1.1 Adicionar `gunicorn`, `whitenoise` e `psycopg[binary]` ao `requirements.txt` (mantido em UTF-8 agora; item do CLAUDE.md atualizado).
  - [X] 20.1.2 `DATABASES`: PostgreSQL quando `POSTGRES_DB` estiver definido; senão, SQLite (RNF22).
  - [X] 20.1.3 Segurança com `DEBUG=False` (RNF21): SSL redirect, `SECURE_PROXY_SSL_HEADER`, HSTS, cookies `Secure`, `CSRF_TRUSTED_ORIGINS`, `ADMIN_URL`, recusa da `SECRET_KEY` de desenvolvimento.
  - [X] 20.1.4 CSP nativa (`ContentSecurityPolicyMiddleware`, `SECURE_CSP`) com nonce em todos os `<script>` e `<style>` inline (sidebar, tutorial, `json_script`).
  - [X] 20.1.5 `whitenoise` no `MIDDLEWARE` e `STORAGES` com `CompressedManifestStaticFilesStorage`.
  - [X] 20.1.6 `LOGGING` em stdout (`LOG_LEVEL`) e `ADMINS` por variável de ambiente.
  - [X] 20.1.7 Atualizar o `.env.example` com todas as variáveis da seção 8.5.
- [X] **20.2 CSS e fontes**
  - [X] 20.2.1 Mover tokens e componentes do `<style type="text/tailwindcss">` para `static/src/app.css`; compilar com o Tailwind standalone CLI em `static/css/app.css` (versionado) e trocar o CDN por `{% static %}` no `base.html`. (Compilado pelo Hermes: v4.3.5, 60 KB minificado, classes-chave conferidas.)
  - [X] 20.2.2 Servir a Inter de `static/fonts/` (woff2, pesos 400–900) e remover o Google Fonts.
  - [ ] 20.2.3 Conferir que toda classe usada nos templates existe no CSS compilado e que as telas ficam iguais nos dois modos; documentar o CLI em `docs/setup.md`. (CLI documentado; falta a passada visual completa.)
- [X] **20.3 Operação**
  - [X] 20.3.1 `HealthView` em `/health/` (200 com banco, 503 sem banco).
  - [X] 20.3.2 Templates `400.html`, `403.html`, `404.html` e `500.html` no design system.
  - [X] 20.3.3 `robots.txt` (libera home, termos e privacidade) e `meta description` + Open Graph na home.
- [X] **20.4 Docker**
  - [X] 20.4.1 `Dockerfile`: `CMD` com `migrate` + `createcachetable` + `gunicorn` (`WEB_CONCURRENCY`), usuário não root e `HEALTHCHECK` em `/health/`.
  - [X] 20.4.2 `docker-compose.yml` (desenvolvimento) continua com `runserver`, `DEBUG=True` e SQLite (sobrescreve o comando).
  - [X] 20.4.3 `docker-compose.prod.yml` com `web`, `db` (`postgres:17`, volume, healthcheck) e `caddy` (portas 80/443, volumes de dados e certificados); `Caddyfile` com `DOMAIN` e proxy para `web:8000`; `BEHIND_PROXY=True` no serviço `web`. (Validado com `compose config`; subida completa em 20.7.)
- [X] **20.5 Integração contínua**
  - [X] 20.5.1 `.github/workflows/ci.yml`: `ruff check .`, `makemigrations --check`, testes com cobertura em serviço PostgreSQL, `check --deploy` com variáveis de produção, CSS e `.mo` atualizados, build da imagem.
  - [X] 20.5.2 `fail_under = 80` no `.coveragerc`.
- [X] **20.6 Testes**
  - [X] 20.6.1 Settings: PostgreSQL vs SQLite pelas variáveis, recusa da chave de desenvolvimento com `DEBUG=False`, `ADMIN_URL`.
  - [X] 20.6.2 `/health/` (200 e 503), páginas de erro renderizadas, nonce da CSP presente nos scripts inline.
  - [X] 20.6.3 Suíte completa passando em PostgreSQL. (Validada em três frentes: CI no GitHub (verde), suite local SQLite e a suite completa DENTRO da imagem de produção — 761 testes, DEBUG=False, PostgreSQL 17 — após o test runner normalizar SECURE_SSL_REDIRECT/BEHIND_PROXY, os mesmos toggles que ele já normalizava para o storage.)
- [X] **20.7 Deploy e validação**
  - [X] 20.7.1 `docs/deploy.md`: servidor, DNS, `.env` de produção, SMTP com SPF/DKIM/DMARC, subida, `createsuperuser`, cron (`send_review_requests` e backup), migração de dados do SQLite (`dumpdata`/`loaddata`, conferência de saldos), backup e restauração.
  - [ ] 20.7.2 Subir em produção e validar: HTTPS, `check --deploy` sem avisos, cadastro com e-mail real recebido (confirmação e boas-vindas), recuperação de senha com e-mail real, bloqueio do login com o IP real atrás do Caddy, tutorial e sidebar com a CSP ativa, admin na URL própria, `/health/` e monitor de disponibilidade externo configurado. (Exige servidor e domínio — momento do deploy real.)
  - [ ] 20.7.3 Executar um backup e restaurá-lo em ambiente separado.
- [X] **20.8 Documentação**
  - [X] 20.8.1 Marcar US30 e as tarefas; atualizar `README.md`, `docs/` e o `CLAUDE.md` (stack de produção, novas dependências, comandos).
