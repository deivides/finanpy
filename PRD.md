# PRD — Finanpy

> Sistema de gestão de finanças pessoais
> Versão do documento: 1.0 • Data: 03/11/2026

---

## 1. Visão geral

O **Finanpy** é uma aplicação web de gestão de finanças pessoais, construída em **Python + Django full stack**, com frontend renderizado pelo **Django Template Language (DTL)** e estilizado com **TailwindCSS**. O usuário cadastra suas contas bancárias, organiza categorias de lançamentos, registra transações de entrada e saída e transfere dinheiro entre as próprias contas, acompanhando tudo em um dashboard consolidado.

O projeto segue a premissa de **simplicidade e ausência de over engineering**: recursos nativos do Django, Class Based Views, banco SQLite padrão e nenhuma funcionalidade além do escopo descrito neste documento.

---

## 2. Sobre o produto

| Item | Descrição |
|---|---|
| Nome | Finanpy |
| Tipo | Aplicação web (SSR — server side rendering) |
| Plataforma | Navegador (desktop, tablet e mobile — responsivo) |
| Idioma da interface | Português brasileiro |
| Idioma do código | Inglês |
| Autenticação | Sistema nativo do Django, login por **e-mail** |
| Banco de dados | SQLite padrão do Django |

**Módulos do produto:**

1. **Site público** — página de apresentação com chamadas para "Cadastre-se" e "Entrar".
2. **Autenticação** — cadastro, login (por e-mail) e logout.
3. **Perfil** — dados complementares do usuário.
4. **Contas bancárias** — cadastro e acompanhamento de saldo das contas.
5. **Categorias** — classificação de transações em categorias de entrada ou saída.
6. **Transações** — registro de entradas e saídas vinculadas a uma conta e uma categoria.
7. **Transferências** — movimentação de dinheiro entre as contas do próprio usuário (ex.: da conta principal para a reserva do aluguel ou para a poupança).
8. **Dashboard** — visão consolidada após o login.

---

## 3. Propósito

Oferecer uma forma **simples, rápida e visualmente agradável** de controlar as finanças pessoais, permitindo que o usuário saiba quanto tem, quanto entrou, quanto saiu e para onde foi o seu dinheiro, sem a complexidade de ferramentas financeiras robustas.

---

## 4. Público alvo

- Pessoas físicas que desejam organizar receitas e despesas pessoais.
- Usuários que possuem uma ou mais contas bancárias e querem uma visão consolidada.
- Pessoas que hoje controlam finanças em planilhas e buscam uma ferramenta mais organizada.
- Perfil técnico: usuários comuns de internet, sem necessidade de conhecimento financeiro avançado.

---

## 5. Objetivos

1. Permitir o cadastro e login do usuário usando **e-mail e senha**.
2. Permitir o gerenciamento (CRUD) de **contas bancárias**.
3. Permitir o gerenciamento (CRUD) de **categorias** de entrada e saída.
4. Permitir o gerenciamento (CRUD) de **transações** de entrada e saída.
5. Exibir um **dashboard** com saldo total, entradas e saídas do mês e últimas transações.
6. Garantir que cada usuário acesse **somente os próprios dados**.
7. Entregar uma interface **moderna, escura, responsiva e consistente**, baseada em um design system único.
8. Manter um código **simples, legível, PEP 8, com aspas simples** e baseado em recursos nativos do Django.

---

## 6. Requisitos funcionais

### 6.1 Site público

| ID | Requisito |
|---|---|
| RF01 | O sistema deve ter uma página inicial pública de apresentação do produto. |
| RF02 | A página inicial deve exibir os botões "Cadastre-se" e "Entrar". |
| RF03 | Usuário já autenticado que acessar a página inicial deve ver o botão "Ir para o dashboard". |

### 6.2 Autenticação (app `users`)

| ID | Requisito |
|---|---|
| RF04 | O usuário deve se cadastrar informando nome, sobrenome, e-mail, senha e confirmação de senha. |
| RF05 | O e-mail deve ser único no sistema. |
| RF06 | O login deve ser feito com **e-mail e senha** (sem username). |
| RF07 | Após o cadastro, o usuário deve ser autenticado automaticamente e redirecionado ao dashboard. |
| RF08 | Após o login, o usuário deve ser redirecionado ao dashboard. |
| RF09 | O usuário deve poder sair do sistema (logout), sendo redirecionado à página inicial. |
| RF10 | Páginas internas devem exigir autenticação; usuários anônimos são redirecionados ao login. |

### 6.3 Perfil (app `profiles`)

| ID | Requisito |
|---|---|
| RF11 | Um perfil deve ser criado automaticamente ao cadastrar um usuário (via signal). |
| RF12 | O usuário deve poder visualizar e editar seu perfil (nome, sobrenome, telefone e data de nascimento). |
| RF33 | O usuário deve poder ocultar ou exibir os saldos das contas (saldo total e saldo de cada conta) e os totais do mês (entradas, saídas e resultado) no dashboard e na listagem de contas. A preferência fica salva no perfil (`hide_balances`) e vale até ser alterada de novo. |
| RF38 | O usuário deve poder escolher o idioma da interface: Português (Brasil) (`pt-br`, padrão e idioma de origem dos textos) ou English (UK) (`en-gb`). A preferência fica salva no perfil (`language`) e vale em todas as páginas autenticadas, em qualquer dispositivo, até ser alterada de novo. |
| RF39 | A sidebar deve ter um seletor rápido de idioma ("PT" / "EN") que troca o idioma na hora e volta para a mesma página. O idioma também pode ser alterado no formulário de perfil. |
| RF40 | Visitantes (home, login e cadastro) veem a interface no idioma do navegador (`Accept-Language`), com `pt-br` quando o navegador não pedir um idioma suportado, e podem trocá-lo por um seletor na navbar pública (guardado em cookie). No cadastro, o idioma ativo vira o idioma inicial do perfil. Ao entrar, vale o idioma salvo no perfil. |
| RF41 | O usuário deve poder escolher seu fuso horário no perfil (nome IANA, por exemplo `Europe/Dublin`; padrão `America/Sao_Paulo`). Ele define o que é "hoje" e o "mês corrente": totais do mês no dashboard e data padrão de uma nova transação. |
| RF42 | Datas e números seguem o formato do idioma ativo: em `pt-br`, `02/12/2026` e `1.234,56`; em `en-gb`, também `02/12/2026` (dia primeiro) e `1,234.56`. O idioma nunca muda a moeda: o símbolo continua vindo da conta (RF34–RF35), por exemplo `€ 1.234,56` em português e `€ 1,234.56` em inglês. |
| RF43 | Todo texto da interface é traduzido: menus, títulos, botões, rótulos e ajudas de formulário, mensagens de sucesso, erros de validação, estados vazios, nomes de tipos de conta, categoria e transação e nomes de moedas. Os dados digitados pelo usuário (nomes de contas e categorias, descrições, banco) nunca são traduzidos. |

### 6.4 Contas bancárias (app `accounts`)

| ID | Requisito |
|---|---|
| RF13 | O usuário deve poder cadastrar contas bancárias com nome, banco, tipo e saldo inicial. |
| RF14 | O usuário deve poder listar, editar e excluir suas contas. |
| RF15 | O saldo atual de cada conta deve ser calculado como: saldo inicial + entradas − saídas − transferências enviadas + transferências recebidas (RF51). |
| RF16 | Tipos de conta: Conta corrente, Poupança, Carteira, Investimento. |
| RF34 | Cada conta tem uma moeda (código ISO 4217), escolhida no cadastro: Real brasileiro (BRL, padrão), Euro (EUR), Dólar americano (USD) ou Libra esterlina (GBP). O saldo inicial, o saldo atual e todas as transações da conta estão nessa moeda; a transação não tem moeda própria. |
| RF35 | Todo valor é exibido com o símbolo da moeda da sua conta (`R$`, `€`, `US$`, `£`) e no formato numérico pt-BR (`€ 1.234,56`). |
| RF36 | Totais nunca somam valores de moedas diferentes: o dashboard (saldo total, entradas, saídas e resultado do mês) e os totais filtrados da listagem de transações exibem uma linha por moeda das contas do usuário, sem conversão de câmbio. Sem contas, aparece uma linha em BRL zerada. |
| RF37 | A moeda de uma conta pode ser trocada. Se a conta já tiver transações ou transferências, a troca exige marcar a confirmação "Confirmo a troca de moeda": os valores não são convertidos, apenas passam a ser lidos na nova moeda (uso: corrigir uma conta cadastrada com a moeda errada). |

**Conta principal.** Inspirada nos apps de banco que separam o dinheiro em subcontas (ex.: Principal / Savings / Rent): a renda cai na conta principal, o usuário distribui parte dela para as outras contas e paga o dia a dia pela principal. Gastar de outra conta é possível, mas precisa ser escolhido explicitamente.

| ID | Requisito |
|---|---|
| RF44 | Cada usuário tem **exatamente uma** conta principal enquanto tiver contas (`Account.is_main`, garantido por constraint única condicional). A primeira conta cadastrada é a principal, e o campo vem marcado e bloqueado. |
| RF45 | Para trocar a conta principal, o usuário marca "Conta principal" em outra conta; a anterior deixa de ser principal na mesma operação. A conta principal não pode ser desmarcada diretamente (o campo fica bloqueado nela). |
| RF46 | A conta principal vem pré-selecionada como conta de uma nova transação e como conta de origem de uma nova transferência. Para gastar ou transferir de outra conta, o usuário escolhe essa conta no formulário. |
| RF47 | A conta principal não pode ser excluída enquanto o usuário tiver outras contas: a tela de exclusão explica que é preciso marcar outra conta como principal antes. Sendo a única conta, pode ser excluída normalmente. |
| RF48 | A conta principal aparece primeiro e com o badge "Principal" (`badge-main`) na listagem de contas e no dashboard. |

### 6.5 Categorias (app `categories`)

| ID | Requisito |
|---|---|
| RF17 | O usuário deve poder cadastrar categorias com nome e tipo (Entrada ou Saída). |
| RF18 | O usuário deve poder listar, editar e excluir suas categorias. |
| RF19 | Não deve ser possível excluir uma categoria vinculada a transações (proteção de integridade). |

### 6.6 Transações (app `transactions`)

| ID | Requisito |
|---|---|
| RF20 | O usuário deve poder registrar transações com descrição, valor, tipo, data, conta e categoria. |
| RF21 | O tipo da transação deve ser compatível com o tipo da categoria selecionada. |
| RF22 | O usuário deve poder listar, editar e excluir suas transações. |
| RF23 | A listagem deve ser ordenada da data mais recente para a mais antiga e paginada. |
| RF24 | A listagem deve permitir filtro simples por mês/ano e por tipo (Entrada/Saída). |
| RF25 | Nos formulários, só devem aparecer contas e categorias do próprio usuário. |

### 6.6.1 Transferências (app `transfers`)

| ID | Requisito |
|---|---|
| RF49 | O usuário deve poder transferir dinheiro entre duas contas suas, informando conta de origem ("De"), conta de destino ("Para"), valor, data e descrição opcional. A origem vem preenchida com a conta principal (RF46). |
| RF50 | Origem e destino devem ser contas diferentes e do próprio usuário; o valor deve ser maior que zero. Entre contas da mesma moeda, o destino recebe exatamente o valor enviado. Entre moedas diferentes, o usuário informa também o "Valor recebido", na moeda da conta de destino (sem cotação automática). |
| RF51 | A transferência reduz o saldo da origem pelo valor enviado e aumenta o do destino pelo valor recebido. Ela **não** é entrada nem saída: não entra nos totais do mês do dashboard nem nos totais da listagem de transações, e não tem categoria. |
| RF52 | O usuário deve poder listar (data decrescente, paginado, 20 por página), editar e excluir suas transferências, com mensagens de sucesso e página de confirmação de exclusão. Valores em cor neutra (nem emerald nem rose); entre moedas, mostra o valor enviado e o recebido. |
| RF53 | Uma conta com transferências não pode ser excluída (`RESTRICT`): excluir a conta apagaria a transferência e mudaria em silêncio o saldo da outra conta. O usuário exclui as transferências antes. Na listagem de contas, cada conta tem a ação "Transferir", que abre o formulário com ela como origem. |

### 6.7 Dashboard

| ID | Requisito |
|---|---|
| RF26 | Exibir o saldo total consolidado de todas as contas, por moeda (RF36). |
| RF27 | Exibir o total de entradas e o total de saídas do mês corrente, por moeda (RF36). |
| RF28 | Exibir o saldo de cada conta. |
| RF29 | Exibir as 5 últimas transações. |
| RF30 | Exibir atalhos para "Nova transação", "Nova transferência", "Nova conta" e "Nova categoria". |

### 6.8 Feedback ao usuário

| ID | Requisito |
|---|---|
| RF31 | Ações de criação, edição e exclusão devem exibir mensagens de sucesso (Django messages framework). |
| RF32 | Exclusões devem passar por uma página de confirmação. |

### 6.9 Flowchart de UX

```mermaid
flowchart TD
    A([Visitante acessa o site]) --> B[Página inicial pública]
    B --> C{Possui conta?}
    C -- Não --> D[Cadastre-se]
    C -- Sim --> E[Entrar]

    D --> D1[Preenche nome, sobrenome, e-mail e senha]
    D1 --> D2{Dados válidos?}
    D2 -- Não --> D1
    D2 -- Sim --> D3[Usuário e perfil criados]
    D3 --> F

    E --> E1[Informa e-mail e senha]
    E1 --> E2{Credenciais válidas?}
    E2 -- Não --> E1
    E2 -- Sim --> F[Dashboard]

    F --> G[Contas bancárias]
    F --> H[Categorias]
    F --> I[Transações]
    F --> J[Perfil]
    F --> K[Sair]

    G --> G1[Listar contas]
    G1 --> G2[Nova conta]
    G1 --> G3[Editar conta]
    G1 --> G4[Excluir conta]
    G4 --> G5{Confirma?}
    G5 -- Sim --> G1
    G5 -- Não --> G1
    G2 --> G1
    G3 --> G1

    H --> H1[Listar categorias]
    H1 --> H2[Nova categoria]
    H1 --> H3[Editar categoria]
    H1 --> H4[Excluir categoria]
    H4 --> H5{Possui transações?}
    H5 -- Sim --> H6[Exibe erro e bloqueia exclusão] --> H1
    H5 -- Não --> H1
    H2 --> H1
    H3 --> H1

    I --> I1[Listar transações com filtros]
    I1 --> I2[Nova transação]
    I1 --> I3[Editar transação]
    I1 --> I4[Excluir transação]
    I2 --> I5{Tipo compatível com categoria?}
    I5 -- Não --> I2
    I5 -- Sim --> I1
    I3 --> I1
    I4 --> I1

    J --> J1[Editar perfil] --> F
    K --> B
```

---

## 7. Requisitos não-funcionais

| ID | Requisito |
|---|---|
| RNF01 | Utilizar Django full stack com templates DTL; sem frameworks JavaScript de frontend. |
| RNF02 | Estilização exclusivamente com TailwindCSS. |
| RNF03 | Interface responsiva (mobile first), com fundo escuro, gradientes e paleta harmônica. |
| RNF04 | Todas as telas devem seguir o mesmo design system e componentes. |
| RNF05 | Todo texto visível ao usuário é escrito em português brasileiro, que é o idioma de origem, e marcado para tradução (`gettext` / `{% translate %}`). A tradução para inglês britânico (`en-gb`) fica nos catálogos de `locale/` (RNF19). |
| RNF06 | Todo o código (variáveis, classes, funções, models, URLs) em inglês. |
| RNF07 | Código seguindo PEP 8 e utilizando aspas simples sempre que possível. |
| RNF08 | Priorizar Class Based Views e recursos nativos do Django. |
| RNF09 | Banco de dados SQLite padrão do Django. |
| RNF10 | Todo model deve possuir `created_at` (`auto_now_add=True`) e `updated_at` (`auto_now=True`). |
| RNF11 | Signals devem ficar em `signals.py` dentro do app correspondente. |
| RNF12 | Isolamento de dados: toda consulta de dados do usuário deve ser filtrada por `request.user`. |
| RNF13 | Proteção CSRF em todos os formulários (nativo do Django). |
| RNF14 | Senhas validadas pelos `AUTH_PASSWORD_VALIDATORS` nativos. |
| RNF15 | Valores monetários com `DecimalField` (nunca `float`). |
| RNF16 | Formatação de datas e valores no padrão do idioma ativo e datas calculadas no fuso horário do usuário (RF41–RF42). Os padrões continuam `pt-br` e `America/Sao_Paulo`. |
| RNF17 | Docker e testes automatizados somente nas sprints finais. |
| RNF18 | Não adicionar dependências ou funcionalidades fora do escopo deste documento. |
| RNF19 | Internacionalização somente com recursos nativos do Django (`gettext`, `LocaleMiddleware`, `zoneinfo` da biblioteca padrão com o `tzdata` já listado), sem bibliotecas novas. Os catálogos `.po` **e** `.mo` ficam versionados em `locale/`, para o sistema rodar sem o gettext instalado; o gettext é ferramenta de desenvolvimento, necessária só para atualizar traduções (`makemessages` / `compilemessages`). As URLs não têm prefixo de idioma (sem `i18n_patterns`). |

---

## 8. Arquitetura técnica

### 8.1 Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.12+ |
| Framework | Django 5.x |
| Frontend | Django Template Language |
| Estilo | TailwindCSS (via CDN `@tailwindcss/browser@4` no template base) |
| Fonte | Inter (Google Fonts) |
| Banco de dados | SQLite (padrão do Django) |
| Autenticação | `django.contrib.auth` com model de usuário customizado (login por e-mail) |
| Mensagens | `django.contrib.messages` |
| Idioma e fuso | i18n/l10n nativos do Django: `LocaleMiddleware` + `core.middleware.UserPreferencesMiddleware` (ativa o idioma e o fuso do perfil), catálogos em `locale/`; gettext como ferramenta de desenvolvimento |
| Admin | `django.contrib.admin` |

### 8.2 Estrutura de diretórios

```
finanpy
├── accounts            # contas bancárias
│   ├── forms.py
│   ├── models.py
│   ├── templatetags
│   │   └── money.py    # filtros money e currency_symbol
│   ├── urls.py
│   └── views.py
├── categories          # categorias de transações
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── core                # configurações globais
│   ├── currency.py     # totais agrupados por moeda
│   ├── forms.py        # StyledFormMixin (classes Tailwind nos widgets)
│   ├── middleware.py   # UserPreferencesMiddleware (idioma e fuso do perfil)
│   ├── settings.py
│   ├── urls.py
│   └── views.py        # HomeView e DashboardView
├── profiles            # perfis de usuários
│   ├── forms.py
│   ├── models.py
│   ├── signals.py      # cria Profile ao criar User
│   ├── urls.py
│   └── views.py
├── transactions        # entradas e saídas
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── transfers           # transferências entre contas do usuário
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── users               # usuário customizado (login por e-mail)
│   ├── forms.py
│   ├── managers.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── templates
│   ├── base.html               # layout base (head, Tailwind, fontes, componentes)
│   ├── base_app.html           # layout autenticado (sidebar + topbar)
│   ├── components
│   │   ├── _form_field.html
│   │   ├── _messages.html
│   │   ├── _navbar_public.html
│   │   ├── _sidebar.html
│   │   ├── _empty_state.html
│   │   └── _pagination.html
│   ├── home.html
│   ├── dashboard.html
│   ├── users/ ...
│   ├── profiles/ ...
│   ├── accounts/ ...
│   ├── categories/ ...
│   ├── transactions/ ...
│   └── transfers/ ...
├── locale
│   └── en_GB
│       └── LC_MESSAGES
│           ├── django.po   # traduções para inglês (versionado)
│           └── django.mo   # compilado (versionado, RNF19)
├── db.sqlite3
└── manage.py
```

### 8.3 Mapa de URLs

| URL | View | Nome |
|---|---|---|
| `/` | `HomeView` (TemplateView) | `home` |
| `/dashboard/` | `DashboardView` | `dashboard` |
| `/signup/` | `SignUpView` (CreateView) | `signup` |
| `/login/` | `UserLoginView` (LoginView) | `login` |
| `/logout/` | `LogoutView` (POST) | `logout` |
| `/profile/` | `ProfileUpdateView` | `profile` |
| `/profile/toggle-balances/` | `BalanceVisibilityToggleView` (POST) | `toggle_balances` |
| `/profile/language/` | `LanguageUpdateView` (POST; salva `Profile.language`, grava o cookie de idioma e volta para `next`) | `language_update` |
| `/i18n/setlang/` | `set_language` nativo do Django (POST; só cookie, usado na navbar pública) | `set_language` |
| `/accounts/` | `AccountListView` | `account_list` |
| `/accounts/new/` | `AccountCreateView` | `account_create` |
| `/accounts/<pk>/edit/` | `AccountUpdateView` | `account_update` |
| `/accounts/<pk>/delete/` | `AccountDeleteView` | `account_delete` |
| `/categories/` ... | mesmo padrão CRUD | `category_*` |
| `/transactions/` ... | mesmo padrão CRUD | `transaction_*` |
| `/transfers/` ... | mesmo padrão CRUD (`/transfers/new/?from_account=<pk>` pré-seleciona a origem) | `transfer_*` |

### 8.4 Estrutura de dados (schemas)

```mermaid
erDiagram
    USER ||--|| PROFILE : possui
    USER ||--o{ ACCOUNT : possui
    USER ||--o{ CATEGORY : possui
    USER ||--o{ TRANSACTION : possui
    ACCOUNT ||--o{ TRANSACTION : registra
    CATEGORY ||--o{ TRANSACTION : classifica
    USER ||--o{ TRANSFER : possui
    ACCOUNT ||--o{ TRANSFER : "envia (from_account)"
    ACCOUNT ||--o{ TRANSFER : "recebe (to_account)"

    USER {
        int id PK
        string email UK "USERNAME_FIELD"
        string first_name
        string last_name
        string password
        boolean is_active
        boolean is_staff
        boolean is_superuser
        datetime last_login
        datetime date_joined
        datetime created_at
        datetime updated_at
    }

    PROFILE {
        int id PK
        int user_id FK "OneToOne"
        string phone "opcional"
        date birth_date "opcional"
        boolean hide_balances "padrão False"
        string language "pt-br | en-gb, padrão pt-br"
        string timezone "nome IANA, padrão America/Sao_Paulo"
        datetime created_at
        datetime updated_at
    }

    ACCOUNT {
        int id PK
        int user_id FK
        string name
        string bank_name
        string account_type "checking | savings | wallet | investment"
        string currency "BRL | EUR | USD | GBP (ISO 4217), padrão BRL"
        decimal initial_balance "max_digits=12, decimal_places=2"
        boolean is_main "padrão False; uma por usuário"
        datetime created_at
        datetime updated_at
    }

    CATEGORY {
        int id PK
        int user_id FK
        string name
        string category_type "income | expense"
        datetime created_at
        datetime updated_at
    }

    TRANSACTION {
        int id PK
        int user_id FK
        int account_id FK "on_delete=CASCADE"
        int category_id FK "on_delete=RESTRICT"
        string description
        decimal amount "max_digits=12, decimal_places=2, > 0"
        string transaction_type "income | expense"
        date date
        datetime created_at
        datetime updated_at
    }

    TRANSFER {
        int id PK
        int user_id FK
        int from_account_id FK "on_delete=RESTRICT"
        int to_account_id FK "on_delete=RESTRICT, diferente da origem"
        decimal amount "valor enviado, moeda da origem, > 0"
        decimal received_amount "valor recebido, moeda do destino, > 0"
        string description "opcional"
        date date
        datetime created_at
        datetime updated_at
    }
```

**Regras de dados:**

- `User.email` é único e é o `USERNAME_FIELD`; o campo `username` é removido (`username = None`) com manager customizado em `users/managers.py`.
- `Category` possui `unique_together` (`user`, `name`, `category_type`).
- `Account.balance` é uma **propriedade calculada** (`initial_balance + soma(entradas) − soma(saídas) − soma(transferências enviadas.amount) + soma(transferências recebidas.received_amount)`), sem campo persistido e sem signals.
- `Account.is_main`: no máximo uma por usuário (`UniqueConstraint(fields=['user'], condition=Q(is_main=True))`); a ordenação padrão das contas é `['-is_main', 'name']`. A migração marca a conta mais antiga de cada usuário como principal.
- `Transfer` tem `CheckConstraint` `from_account != to_account`. `received_amount` é igual a `amount` quando as moedas são iguais (preenchido pelo formulário). Transferências não têm categoria nem tipo e nunca entram nos totais de entradas/saídas.
- `Transaction.amount` é sempre positivo; o sinal é dado por `transaction_type`.
- Exclusão de conta exclui suas transações (`CASCADE`); exclusão de categoria com transações é bloqueada (`RESTRICT`; ao contrário de `PROTECT`, permite excluir o usuário junto com todos os seus dados). Pelo mesmo motivo, as duas contas de uma transferência usam `RESTRICT`: uma conta com transferências não pode ser excluída, mas o usuário pode.

---

## 9. Design system

### 9.1 Princípios

- **Escuro por padrão**: fundo quase preto azulado, superfícies em camadas.
- **Gradiente como identidade**: violeta → índigo → ciano em elementos de destaque (logo, botões primários, títulos, cards de saldo).
- **Semântica de cor**: verde-esmeralda para entradas, rosa para saídas.
- **Consistência**: todos os componentes definidos uma única vez como classes em `base.html` e reutilizados em todas as telas.

### 9.2 Paleta de cores

| Token | Uso | Classe Tailwind | Hex |
|---|---|---|---|
| `bg-app` | Fundo da aplicação | `bg-slate-950` | `#020617` |
| `bg-surface` | Cards, sidebar, modais | `bg-slate-900` | `#0F172A` |
| `bg-surface-2` | Inputs, hover de linhas | `bg-slate-800` | `#1E293B` |
| `border` | Bordas sutis | `border-slate-800` | `#1E293B` |
| `primary` | Ações principais | `violet-500` / `violet-600` | `#8B5CF6` / `#7C3AED` |
| `secondary` | Destaques secundários | `indigo-500` | `#6366F1` |
| `accent` | Detalhes, links | `cyan-400` | `#22D3EE` |
| `success` / entrada | Valores positivos | `emerald-400` | `#34D399` |
| `danger` / saída | Valores negativos, exclusão | `rose-500` | `#F43F5E` |
| `warning` | Alertas | `amber-400` | `#FBBF24` |
| `text-primary` | Texto principal | `text-slate-100` | `#F1F5F9` |
| `text-secondary` | Texto de apoio | `text-slate-400` | `#94A3B8` |
| `text-muted` | Placeholders e texto desabilitado | `text-slate-500` | `#64748B` |

**Gradientes:**

| Nome | Classes |
|---|---|
| Gradiente principal | `bg-gradient-to-r from-violet-600 via-indigo-600 to-cyan-700` (termina em `cyan-700` para o texto branco do `btn-primary` manter contraste AA) |
| Gradiente de texto | `bg-gradient-to-r from-violet-400 to-cyan-400 bg-clip-text text-transparent` |
| Glow de fundo (hero) | `bg-gradient-to-br from-violet-600/20 via-slate-950 to-cyan-500/10` |
| Card de saldo | `bg-gradient-to-br from-violet-600 to-indigo-700` |

### 9.3 Tipografia

- Fonte: **Inter** (pesos 400, 500, 600, 700) via Google Fonts, aplicada em `body` com `font-['Inter']`.

| Elemento | Classes |
|---|---|
| H1 (página) | `text-2xl md:text-3xl font-bold text-slate-100` |
| H2 (seção) | `text-xl font-semibold text-slate-100` |
| H3 (card) | `text-sm font-medium text-slate-400 uppercase tracking-wide` |
| Corpo | `text-sm md:text-base text-slate-300` |
| Legenda | `text-xs text-slate-400` (`slate-500` não atinge o contraste AA sobre o fundo escuro) |
| Valor monetário grande | `text-3xl font-bold tabular-nums` |

### 9.4 Componentes (definidos em `base.html`)

Os componentes são declarados uma única vez em um bloco `<style type="text/tailwindcss">` no `base.html`, usando `@apply`.

No Tailwind v4, `@apply` só aceita utilitários registrados. Por isso, as classes-base reaproveitadas por outras (`btn`, `badge` e `nav-link`) são declaradas com `@utility`. As demais ficam em `@layer components`, que permite seletores aninhados como `.table th`. O v4 também não tem `placeholder-slate-500`; o equivalente é `placeholder:text-slate-500`. Para esconder o contorno padrão de foco usa-se `outline-hidden`, e não `outline-none`: no v4, `outline-none` remove o contorno também no modo de alto contraste (forced colors).

```html
<style type="text/tailwindcss">
  /* Bases reutilizadas */
  @utility btn {
    @apply inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition focus:outline-hidden focus-visible:ring-2 focus-visible:ring-violet-400 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-950 disabled:opacity-50;
  }

  @utility badge {
    @apply inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium;
  }

  @utility nav-link {
    @apply flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium text-slate-400 transition hover:bg-slate-800 hover:text-white focus:outline-hidden focus-visible:ring-2 focus-visible:ring-violet-400 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-900;
  }

  @layer components {
    /* Botões */
    .btn-primary { @apply btn bg-gradient-to-r from-violet-600 via-indigo-600 to-cyan-700 text-white shadow-lg shadow-violet-900/40 hover:brightness-110; }
    .btn-secondary { @apply btn border border-slate-700 bg-slate-800 text-slate-100 hover:bg-slate-700; }
    .btn-ghost { @apply btn text-slate-300 hover:bg-slate-800 hover:text-white; }
    .btn-danger { @apply btn bg-rose-600 text-white hover:bg-rose-500; }
    /* Dentro de cards, o offset do anel de foco acompanha a superfície (slate-900). */
    .card :is(.btn-primary, .btn-secondary, .btn-ghost, .btn-danger) { @apply focus-visible:ring-offset-slate-900; }

    /* Formulários */
    .form-label { @apply mb-1.5 block text-sm font-medium text-slate-300; }
    .form-input { @apply w-full rounded-xl border border-slate-700 bg-slate-800/70 px-4 py-2.5 text-slate-100 placeholder:text-slate-500 transition focus:border-violet-500 focus:outline-hidden focus:ring-2 focus:ring-violet-500/30 aria-[invalid=true]:border-rose-500 aria-[invalid=true]:focus:border-rose-500 aria-[invalid=true]:focus:ring-rose-500/30; }
    .form-error { @apply mt-1 text-xs text-rose-400; }
    .form-help { @apply mt-1 text-xs text-slate-400; }

    /* Cards */
    .card { @apply rounded-2xl border border-slate-800 bg-slate-900/80 p-5 md:p-6 shadow-xl shadow-black/20; }

    /* Badges */
    .badge-income { @apply badge bg-emerald-500/10 text-emerald-400 ring-1 ring-emerald-500/30; }
    .badge-expense { @apply badge bg-rose-500/10 text-rose-400 ring-1 ring-rose-500/30; }
    /* Neutro: rótulos que não são entrada nem saída (ex.: tipo de conta). */
    .badge-neutral { @apply badge bg-slate-800 text-slate-300 ring-1 ring-slate-700; }
    /* Conta principal: cor da marca, sem semântica de entrada/saída. */
    .badge-main { @apply badge shrink-0 whitespace-nowrap bg-violet-500/10 text-violet-300 ring-1 ring-violet-500/30; }

    /* Tabelas */
    .table { @apply w-full text-left text-sm; }
    .table th { @apply border-b border-slate-800 px-4 py-3 text-xs font-medium uppercase tracking-wide text-slate-400; }
    .table td { @apply border-b border-slate-800/60 px-4 py-3 text-slate-300; }
    .table tr:hover td { @apply bg-slate-800/40; }

    /* Menu lateral */
    .nav-link-active { @apply nav-link bg-gradient-to-r from-violet-600/20 to-cyan-500/10 text-white ring-1 ring-violet-500/30; }
  }
</style>
```

- **Badges**: `badge-income` e `badge-expense` para categorias/tipos de transação; `badge-neutral` para rótulos sem semântica de entrada/saída (por exemplo, o tipo de conta na listagem de contas); `badge-main` (violeta) só para marcar a conta principal. Não monte badges com utilitários soltos. Valores de transferências usam cor neutra (`text-slate-100`): não são entrada nem saída.
- **Campo inválido**: o `form-input` fica com borda e anel de foco `rose` quando o widget tem `aria-invalid="true"`, que o próprio Django adiciona aos campos com erro. O Tailwind v4 não tem a variante `aria-invalid` embutida (só `aria-busy`, `aria-checked`, `aria-disabled`, `aria-expanded`, `aria-hidden`, `aria-pressed`, `aria-readonly`, `aria-required` e `aria-selected`), por isso usa-se a forma arbitrária `aria-[invalid=true]:`. O foco do campo inválido também fica `rose` (`aria-[invalid=true]:focus:border-rose-500 aria-[invalid=true]:focus:ring-rose-500/30`), com especificidade maior que o foco violeta padrão.
- **Favicon**: definido no `<head>` do `base.html` como SVG inline em data URI (`<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,...">`, com `<`, `>`, `#` e espaços codificados): quadrado arredondado com o gradiente principal (`violet-600` → `indigo-600` → `cyan-700`) e um "F" branco desenhado como `path` (não depende de fonte). Sem arquivo estático nem dependência nova.

### 9.5 Padrões de botões

| Variante | Uso |
|---|---|
| `btn-primary` | Ação principal da tela (Salvar, Nova transação, Entrar, Cadastre-se) |
| `btn-secondary` | Ações secundárias (Cancelar, Voltar, Filtrar) |
| `btn-ghost` | Ações discretas em tabelas (Editar) e itens de menu |
| `btn-danger` | Ações destrutivas (Excluir, Confirmar exclusão) |

Regra: no máximo **um** `btn-primary` por tela/formulário. Barras de navegação (navbar pública e sidebar) nunca usam `btn-primary`, para não competir com a ação principal da página. Nas listagens, o `btn-primary` de criação ("Nova conta", "Nova transação"...) fica no cabeçalho da página e é sempre visível, inclusive com a lista vazia; o estado vazio nunca usa `btn-primary` (ver 9.9).

Foco: todo elemento interativo tem anel de foco visível pelo teclado: `focus-visible:ring-2 focus-visible:ring-violet-400` sólido, com `ring-offset-2` na cor do fundo (`ring-offset-slate-950` na página, `ring-offset-slate-900` na sidebar e dentro de cards), o que garante contraste ≥ 3:1 inclusive sobre o `btn-primary`, o `btn-danger` e o `nav-link-active`. `btn` e `nav-link` já o incluem (o `nav-link` com offset `slate-900`, pois só existe na sidebar; o botão de fechar da sidebar acrescenta `focus-visible:ring-offset-slate-900`). Links soltos (logos, links de rodapé de login/cadastro) usam `rounded-lg focus:outline-hidden` + o mesmo anel. O `form-input` mantém o seu foco próprio (`focus:border-violet-500 focus:ring-2 focus:ring-violet-500/30`). Com a sidebar aberta no mobile, o conteúdo recebe `inert`, então o Tab não sai do menu.

### 9.6 Inputs e forms

- Todos os campos recebem a classe `form-input` automaticamente via `StyledFormMixin` (`core/forms.py`), que percorre `self.fields` no `__init__` e acrescenta a classe `form-input` às classes já existentes do widget. Exceções: `CheckboxInput` recebe `h-4 w-4 accent-violet-500`, e todo `DateInput` passa a usar `type='date'` com formato `%Y-%m-%d` (quando não há formato explícito), já que o input de data do navegador não aceita `dd/mm/aaaa`.
- Cada campo é renderizado pelo partial `components/_form_field.html` (label + input + help text + erros).
- Formulários ficam dentro de um `card`, com largura máxima `max-w-xl` e espaçamento `space-y-5`.
- Rodapé do formulário: `flex justify-end gap-3` com `btn-secondary` (Cancelar) e `btn-primary` (Salvar).
- Erros gerais (`non_field_errors`) exibidos no topo do form em caixa `rounded-xl bg-rose-500/10 text-rose-300 p-3`.
- Campos com erro: o Django renderiza o widget com `aria-invalid="true"` e `aria-describedby` apontando para `<auto_id>_error`; o `form-input` pinta a borda e o anel de foco em `rose` (ver 9.4).
- Pré-requisitos: se um select obrigatório não tem opções (por exemplo, "Nova transação" sem nenhuma conta ou categoria), o formulário mostra no topo um aviso `rounded-xl bg-amber-500/10 p-3 text-sm text-amber-300 ring-1 ring-amber-500/30` com links simples (sublinhados, com anel de foco) para "Nova conta"/"Nova categoria". Links, e não botões, para manter um único `btn-primary`.

### 9.7 Grids e layout

| Contexto | Classes |
|---|---|
| Container de página | `mx-auto w-full max-w-7xl px-4 md:px-8 py-6 md:py-8` |
| Cards de resumo (dashboard) | `grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-6` |
| Conteúdo dois blocos | `grid grid-cols-1 lg:grid-cols-3 gap-6` (principal `lg:col-span-2`) |
| Cabeçalho de página | `flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6` |
| Listas em mobile | Tabela com `overflow-x-auto` dentro de `card` |
| Texto do usuário (nomes, descrições) | `wrap-anywhere`, nunca `truncate` nem `whitespace-nowrap` (em tabelas, `break-words` não reduz a largura mínima da célula) |

### 9.8 Menus

- **Área pública** (`_navbar_public.html`): barra superior fixa, `backdrop-blur bg-slate-950/70 border-b border-slate-800`, logo em gradiente à esquerda e botões "Entrar" (`btn-ghost`) e "Cadastre-se" (`btn-secondary`) à direita. Usuário autenticado vê apenas "Ir para o dashboard" (`btn-secondary`). A navbar não usa `btn-primary` porque a home, o login e o cadastro já têm o seu próprio botão principal.
- **Área autenticada** (`_sidebar.html`): sidebar fixa à esquerda em `lg` (`w-64 bg-slate-900 border-r border-slate-800`), com itens: Dashboard, Transações, Contas, Categorias, Perfil e, no rodapé, Sair (form POST). Em telas menores, a sidebar fica oculta e é aberta por um botão "menu" na topbar (toggle simples com poucas linhas de JavaScript inline).
- Item ativo usa `nav-link-active` (comparação com `request.resolver_match.url_name`).
- **Seletor de idioma** (`components/_language_switcher.html`): controle segmentado compacto com dois botões, "PT" e "EN", dentro de um form POST com `next` (URL atual). Fica no rodapé da sidebar, acima de "Sair", e envia para `language_update`; na navbar pública fica à esquerda de "Entrar" e envia para `set_language`; o login e o cadastro, que não têm a navbar pública, mostram o seletor centralizado abaixo do card (também para `set_language`). O idioma ativo usa `bg-slate-800 text-white` e `aria-current="true"`; o outro usa `text-slate-400 hover:text-white`. Cada botão tem `lang` e `aria-label` com o nome completo do idioma ("Português (Brasil)", "English (UK)"). Não usa `btn-primary`.
- O `<html lang>` do `base.html` acompanha o idioma ativo (`{{ LANGUAGE_CODE }}`), em vez do `pt-br` fixo.

### 9.9 Feedback e estados

- **Mensagens** (`_messages.html`): alertas no topo do conteúdo; sucesso `bg-emerald-500/10 text-emerald-300 ring-1 ring-emerald-500/30`, erro `bg-rose-500/10 text-rose-300 ring-1 ring-rose-500/30`, aviso `bg-amber-500/10 text-amber-300 ring-1 ring-amber-500/30` e informação `bg-cyan-500/10 text-cyan-300 ring-1 ring-cyan-500/30`. A cor segue `message.level_tag`.
- **Estado vazio** (`_empty_state.html`): ícone, texto explicativo e, opcionalmente (`button_label` + `button_url`), um botão `btn-secondary` para criar o primeiro registro. Não é `btn-primary` porque a ação principal da tela já está no cabeçalho; nas listagens, em que o cabeçalho já tem a mesma ação, o estado vazio fica sem botão. O rótulo do botão é o mesmo da ação no cabeçalho/atalhos: "Nova conta", "Nova categoria", "Nova transação". No dashboard, sem transações: com conta e categoria, "Nova transação"; com conta mas sem categoria, "Nova categoria" (o formulário de transação seria inutilizável); sem conta, só o texto (o bloco "Minhas contas" já oferece "Nova conta").
- **Valores**: entradas em `text-emerald-400` com prefixo `+`, saídas em `text-rose-400` com prefixo `−`, sempre `tabular-nums`. Valor exatamente zero em totais (entradas/saídas do mês, totais filtrados, resultado do mês) aparece neutro, `R$ 0,00` sem sinal, em `text-slate-100` (ou herdando a cor, no card de saldo). Todo valor passa pelo filtro `money` (`{% load money %}`, `{{ valor|money:conta.currency }}`), que aplica o símbolo da moeda, o formato pt-BR e o `−` em valores negativos (`−€ 50,00`); os prefixos `+`/`−` de entradas e saídas continuam no template. Totais com mais de uma moeda mostram uma linha por moeda no mesmo card.
- **Ação "Ver todas" no topo de uma tabela**: `btn-ghost` compacto (`px-3 py-1.5`) com `-mr-3`, para o texto alinhar com a borda direita da coluna "Valor" sem cortar o anel de foco.

---

## 10. User stories

### Épico 1 — Acesso e autenticação

**US01** — Como visitante, quero ver uma página de apresentação para entender o que é o Finanpy.
- [ ] A página `/` é acessível sem login.
- [ ] Exibe título, descrição do produto e botões "Cadastre-se" e "Entrar".
- [ ] É responsiva e segue o design system.

**US02** — Como visitante, quero me cadastrar com meu e-mail para começar a usar o sistema.
- [ ] Formulário com nome, sobrenome, e-mail, senha e confirmação de senha.
- [ ] E-mail duplicado exibe erro "Já existe um usuário com este e-mail."
- [ ] Senhas fracas ou divergentes exibem erros em português.
- [ ] Após cadastro, sou autenticado e levado ao dashboard.
- [ ] Um perfil é criado automaticamente.

**US03** — Como usuário, quero entrar com e-mail e senha.
- [ ] O campo de login é rotulado "E-mail".
- [ ] Credenciais inválidas exibem mensagem de erro sem revelar qual campo está errado.
- [ ] Após login, sou redirecionado ao dashboard.

**US04** — Como usuário, quero sair do sistema.
- [ ] O botão "Sair" encerra a sessão via POST.
- [ ] Sou redirecionado à página inicial.

### Épico 2 — Perfil

**US05** — Como usuário, quero editar meus dados pessoais.
- [ ] Posso alterar nome, sobrenome, telefone e data de nascimento.
- [ ] Vejo mensagem "Perfil atualizado com sucesso."

**US14** — Como usuário, quero ocultar meus saldos para ter privacidade ao usar o sistema perto de outras pessoas.
- [ ] No dashboard e na listagem de contas, há um botão "Ocultar saldos" / "Mostrar saldos".
- [ ] Com os saldos ocultos, o saldo total, o saldo de cada conta e as entradas, saídas e resultado do mês aparecem como "R$ ••••••", em cor neutra (sem revelar valor negativo).
- [ ] A preferência continua valendo depois de sair e entrar de novo.
- [ ] Os valores das transações (últimas transações e listagem) continuam visíveis.

**US16** — Como usuário que vive fora do Brasil, quero usar o sistema em português ou em inglês.
- [ ] No Perfil, há uma seção "Preferências" com "Idioma" (Português (Brasil) / English (UK)).
- [ ] Na sidebar, o seletor "PT" / "EN" troca o idioma na hora e me mantém na mesma página.
- [ ] Em inglês, menus, títulos, botões, formulários, mensagens, erros de validação, estados vazios e nomes de tipos e moedas aparecem em inglês.
- [ ] Meus dados (nomes de contas e categorias, descrições, banco) aparecem exatamente como digitei, em qualquer idioma.
- [ ] Em inglês e em português, as datas aparecem com o dia primeiro (`02/12/2026`); os números aparecem como `€ 1,234.56` em inglês e `€ 1.234,56` em português.
- [ ] A escolha continua valendo depois de sair e entrar de novo, inclusive em outro dispositivo.
- [ ] Na home, no login e no cadastro, o idioma segue o navegador e posso trocá-lo pela navbar; ao me cadastrar, esse idioma vira o do meu perfil.

**US17** — Como usuário que vive em outro fuso horário, quero que o "mês corrente" siga o meu relógio.
- [ ] No Perfil, em "Preferências", escolho o fuso horário (por exemplo `Europe/Dublin`); o padrão é `America/Sao_Paulo`.
- [ ] Os totais do mês no dashboard e a data padrão de uma nova transação usam o "hoje" do meu fuso.

### Épico 3 — Contas bancárias

**US06** — Como usuário, quero cadastrar minhas contas bancárias.
- [ ] Informo nome, banco, tipo e saldo inicial.
- [ ] A conta aparece na listagem com saldo atual calculado.

**US07** — Como usuário, quero editar e excluir minhas contas.
- [ ] Só vejo e altero contas minhas (acesso a conta de outro usuário retorna 404).
- [ ] A exclusão exige confirmação e avisa que as transações da conta também serão excluídas.

**US15** — Como usuário com contas em países diferentes, quero que cada conta tenha sua moeda.
- [ ] Escolho a moeda (BRL, EUR, USD ou GBP) ao cadastrar ou editar a conta; o padrão é BRL.
- [ ] A listagem de contas mostra a moeda (badge) e o saldo com o símbolo certo (`€ 1.234,56`).
- [ ] No formulário de transação, cada conta aparece com a moeda ("AIB (EUR)").
- [ ] Transações, saldos e totais aparecem com o símbolo da moeda da conta.
- [ ] O dashboard e os totais da listagem de transações mostram uma linha por moeda; reais e euros nunca são somados.
- [ ] Ao trocar a moeda de uma conta com transações, preciso confirmar, e vejo o aviso de que os valores não são convertidos.
- [ ] Com os saldos ocultos, cada valor mascarado mantém o símbolo da sua moeda (`€ ••••••`).

**US18** — Como usuário com várias contas, quero ter uma conta principal para o dia a dia.
- [X] A primeira conta que cadastro é a principal; só existe uma principal por vez.
- [X] Marco outra conta como principal na edição e ela substitui a anterior.
- [X] A conta principal aparece primeiro, com o badge "Principal", na listagem de contas e no dashboard.
- [X] Nova transação e nova transferência já vêm com a conta principal selecionada; para usar outra conta, escolho no formulário.
- [X] Não consigo excluir a conta principal enquanto tiver outras contas; vejo o que fazer antes.

**US19** — Como usuário, quero transferir dinheiro entre minhas contas (ex.: da principal para Rent e Savings).
- [X] Informo origem, destino, valor, data e, opcionalmente, uma descrição.
- [X] Só vejo minhas contas; origem e destino precisam ser diferentes.
- [X] Entre contas de moedas diferentes, informo também o valor recebido.
- [X] O saldo da origem diminui e o do destino aumenta; entradas e saídas do mês não mudam.
- [X] Listo, edito e excluo minhas transferências; a exclusão exige confirmação.
- [X] Uma conta com transferências não pode ser excluída enquanto elas existirem.

### Épico 4 — Categorias

**US08** — Como usuário, quero criar categorias de entrada e saída.
- [ ] Informo nome e tipo.
- [ ] Não posso ter duas categorias com mesmo nome e tipo.

**US09** — Como usuário, quero editar e excluir categorias.
- [ ] Categoria com transações não pode ser excluída; vejo mensagem explicativa.

### Épico 5 — Transações

**US10** — Como usuário, quero registrar uma entrada ou saída.
- [ ] Informo descrição, valor, tipo, data, conta e categoria.
- [ ] Só vejo minhas contas e categorias nos selects.
- [ ] Valor deve ser maior que zero.
- [ ] Categoria deve ser do mesmo tipo da transação.
- [ ] A data vem preenchida com o dia atual.

**US11** — Como usuário, quero ver e filtrar minhas transações.
- [ ] Lista ordenada por data decrescente, paginada (20 por página).
- [ ] Filtro por mês/ano e por tipo.
- [ ] Entradas em verde, saídas em rosa.

**US12** — Como usuário, quero editar e excluir transações.
- [ ] Alterações refletem imediatamente no saldo das contas e no dashboard.

### Épico 6 — Dashboard

**US13** — Como usuário, quero uma visão geral das minhas finanças.
- [ ] Vejo saldo total, entradas do mês e saídas do mês.
- [ ] Vejo saldo por conta.
- [ ] Vejo as 5 últimas transações.
- [ ] Vejo atalhos para criar transação, conta e categoria.
- [ ] Sem dados, vejo estados vazios com chamada para ação.

---

## 11. Métricas de sucesso

### 11.1 KPIs de produto

| KPI | Meta |
|---|---|
| Taxa de conversão visitante → cadastro | ≥ 15% |
| Taxa de ativação (usuário cria 1 conta + 1 transação em até 24h) | ≥ 60% |
| Tempo médio para registrar uma transação | ≤ 30 segundos |
| Telas seguindo 100% do design system | 100% |

### 11.2 KPIs de usuário

| KPI | Meta |
|---|---|
| Usuários ativos semanais (WAU) / total de usuários | ≥ 40% |
| Média de transações registradas por usuário ativo / semana | ≥ 5 |
| Retenção após 30 dias | ≥ 30% |
| Média de contas cadastradas por usuário | ≥ 2 |

### 11.3 KPIs técnicos

| KPI | Meta |
|---|---|
| Tempo de resposta das páginas (p95) | ≤ 500 ms |
| Erros 500 em produção | 0 por semana |
| Vazamento de dados entre usuários | 0 ocorrências |
| Conformidade PEP 8 (flake8/ruff) | 100% |
| Cobertura de testes (sprint de testes) | ≥ 80% |

---

## 12. Riscos e mitigações

| # | Risco | Impacto | Mitigação |
|---|---|---|---|
| R1 | Trocar o model de usuário após a primeira migration | Alto | Criar `users.User` e definir `AUTH_USER_MODEL` **antes** do primeiro `migrate`. |
| R2 | Usuário acessar dados de outro usuário | Alto | Sobrescrever `get_queryset()` em todas as views filtrando por `request.user`; mixin `UserQuerySetMixin`. |
| R3 | Erros de arredondamento em valores | Médio | Usar `DecimalField` e `Sum` do ORM; nunca `float`. |
| R4 | Tailwind via CDN não é otimizado para produção | Médio | Aceitável para o escopo inicial; reavaliar build com Tailwind CLI na sprint de Docker/deploy. |
| R5 | Inconsistência visual entre telas | Médio | Componentes centralizados em `base.html` e partials; revisão visual ao fim de cada sprint. |
| R6 | Saldo incorreto por dados duplicados | Médio | Saldo calculado dinamicamente (sem campo persistido). |
| R7 | Exclusão acidental de dados | Médio | Páginas de confirmação; `RESTRICT` em categorias. |
| R8 | Limitação de concorrência do SQLite | Baixo | Uso pessoal com baixa concorrência; adequado ao escopo. |
| R9 | Escopo crescer além do solicitado | Médio | Seguir estritamente este PRD; novas ideias vão para backlog futuro. |
| R10 | Ausência de testes nas sprints iniciais | Médio | Testes manuais com checklist ao fim de cada sprint; testes automatizados na sprint 9. |
| R11 | Somar valores de moedas diferentes | Alto | Totais sempre agrupados por moeda (`core/currency.py`); conversão de câmbio fica para o backlog (12.1). |
| R12 | Contas existentes migradas como BRL mesmo sendo de outra moeda | Médio | A migração usa BRL como padrão; o usuário corrige a moeda na edição da conta, com confirmação (RF37). |
| R13 | Texto sem marcação de tradução aparece em português no modo inglês | Médio | Marcar todo texto novo com `gettext` / `{% translate %}`; rodar `makemessages` a cada mudança de texto; testes que renderizam as telas principais em `en-gb` e conferem textos-chave. |
| R14 | Fuso horário errado muda o "mês corrente" e esconde transações dos totais do mês | Médio | Fuso salvo no perfil e ativado em toda requisição (RF41); padrão `America/Sao_Paulo`; testes na virada do mês em fusos diferentes. |
| R15 | Gettext indisponível no Windows impede compilar traduções | Baixo | `.mo` versionado (RNF19): o sistema roda sem gettext; só quem atualiza traduções precisa instalá-lo. |
| R16 | Transferência contada como renda ou gasto infla os totais do mês | Médio | Model próprio (`Transfer`), separado de `Transaction`; totais do mês só leem `Transaction` (RF51). |
| R17 | Excluir uma conta muda em silêncio o saldo de outra | Médio | `RESTRICT` nas duas contas da transferência (RF53); a conta principal só é excluída quando é a única (RF47). |

### 12.1 Backlog futuro — multimoeda e idioma

A moeda por conta (RF34–RF37) é a etapa 1 de um plano maior. As etapas 2 e 3 já estão detalhadas neste PRD; a etapa 4 **não faz parte do escopo atual** e só entra após serem detalhadas aqui:

| Etapa | Entrega |
|---|---|
| 2 | **Detalhada:** idioma da interface e fuso horário no perfil (RF38–RF43, RNF19, US16–US17; Sprint 12 no `TASKS.md`). Decisão: o português continua sendo o idioma de origem dos textos, e o inglês é uma tradução. |
| 3 | **Detalhada:** conta principal e transferências entre contas, inclusive entre moedas (valor enviado e valor recebido), sem contar como entrada ou saída (RF44–RF48, US18–US19; Sprint 13 no `TASKS.md`). |
| 4 | Moeda principal no perfil, cotações de câmbio por data e consolidado convertido ("≈ € 3.190,45"), sempre como informação secundária. |

---
