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
| RF54 | O usuário deve poder escolher o tema da interface no perfil (`Profile.theme`): "Sistema" (padrão, segue o modo claro/escuro do dispositivo via `prefers-color-scheme`), "Claro" ou "Escuro". A escolha vale em todas as páginas autenticadas, em qualquer dispositivo. |
| RF55 | A sidebar tem um seletor rápido de tema (Sistema / Claro / Escuro) que salva a escolha e volta à página atual. Visitantes (home, login e cadastro) sempre seguem o tema do dispositivo. |
| RF56 | No primeiro acesso, o usuário recém-cadastrado é guiado por um tutorial em três missões, na ordem: criar a primeira conta, a primeira categoria e a primeira transação. Na tela em que a próxima ação acontece, um destaque (*spotlight*) escurece o resto da página e um balão com seta aponta o elemento ("Crie sua primeira conta por aqui"); nos formulários, um balão fixo no canto explica o que preencher sem cobrir os campos; nas demais telas, o mesmo balão mostra a missão atual com um botão que leva até ela. O usuário faz cada ação de verdade: nada é criado pelo tutorial. |
| RF57 | O progresso das missões vem dos dados do usuário (ter conta, categoria e transação), então continua entre páginas e dispositivos sem nada salvo no navegador. Com as três missões cumpridas, o dashboard destaca o card de saldo e o botão "Concluir" encerra o tutorial. Quando o tutorial é refeito com as missões já cumpridas, o dashboard mostra as mesmas etapas como apresentação, com "Próximo". |
| RF58 | Todo balão tem "Pular tutorial", que o encerra. Concluído ou pulado, o tutorial não aparece mais (`Profile.onboarding_completed`) até o usuário escolher "Refazer tutorial" no perfil. Usuários cadastrados antes desta funcionalidade não veem o tutorial (a migração os marca como concluído). |
| RF59 | Com as três missões cumpridas, o balão final oferece, além de "Concluir", uma **missão bônus** opcional de transferência, em duas etapas: criar uma segunda conta e fazer a primeira transferência entre contas. Aceitá-la fica salvo no perfil (`onboarding_bonus`); o progresso vem dos dados (duas contas ou mais, alguma transferência), com o mesmo destaque, dica no formulário e balão no canto das missões. Cumprida, o dashboard destaca "Minhas contas" com "Concluir". Quem já tem duas contas e uma transferência não recebe a oferta. |
| RF60 | Depois do tutorial (concluído ou pulado), **dicas contextuais** aparecem uma única vez, na primeira visita a um recurso: ocultar saldos (dashboard e contas), idioma e tema (dashboard; no mobile, apontando o botão do menu), conta principal (listagem de contas) e filtros de transações (listagem de transações). A dica destaca o elemento com o anel verde, sem escurecer a página, e mostra uma por vez. Só aparece se o elemento estiver visível. |
| RF61 | "Entendi" marca a dica como vista (`Profile.seen_tips`); "Não mostrar dicas" marca todas. "Refazer tutorial" volta a mostrar as dicas e a oferta da missão bônus. Usuários cadastrados antes desta funcionalidade não veem as dicas (a migração as marca como vistas). |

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
    D3 --> T[Tutorial de primeiro acesso: conta, categoria e transação]
    T --> F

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
| RNF03 | Interface responsiva (mobile first), com modo claro e modo escuro completos (design system da seção 9). |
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
| RNF17 | Docker e testes automatizados somente nas sprints finais. O Docker é opcional: o desenvolvimento continua com `.venv` + `runserver`; o container serve para subir o sistema sem Python local e como base de deploy, rodando o próprio `runserver` (sem servidor de produção, que seria dependência nova). |
| RNF18 | Não adicionar dependências ou funcionalidades fora do escopo deste documento. |
| RNF19 | Internacionalização somente com recursos nativos do Django (`gettext`, `LocaleMiddleware`, `zoneinfo` da biblioteca padrão com o `tzdata` já listado), sem bibliotecas novas. Os catálogos `.po` **e** `.mo` ficam versionados em `locale/`, para o sistema rodar sem o gettext instalado; o gettext é ferramenta de desenvolvimento, necessária só para atualizar traduções (`makemessages` / `compilemessages`). As URLs não têm prefixo de idioma (sem `i18n_patterns`). |

---

## 8. Arquitetura técnica

### 8.1 Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.14 (mesma versão no `.venv` e na imagem Docker) |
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
| `/profile/theme/` | `ThemeUpdateView` (POST; salva `Profile.theme` e volta para `next`) | `theme_update` |
| `/profile/onboarding/` | `OnboardingUpdateView` (POST; `action` = `complete` ou `skip` encerra o tutorial e volta para `next`; `restart` o reinicia, com dicas e missão bônus, e vai ao dashboard; `bonus` aceita a missão bônus; `tip` (+ `tip`) marca uma dica como vista; `tips_off` marca todas) | `onboarding_update` |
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
        string theme "system | light | dark, padrão system"
        boolean onboarding_completed "tutorial concluído ou pulado, padrão False"
        boolean onboarding_bonus "missão bônus aceita, padrão False"
        json seen_tips "chaves das dicas já vistas, padrão []"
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

Linguagem visual inspirada no catálogo de tokens "Design System Inspired by Wise" (`design_system_lib/wise`, modos claro e escuro): verde de destaque, botões em pílula, cards com cantos amplos e bordas finas, sem sombras nem gradientes, títulos em peso 900. Só a linguagem visual é adotada: nome, logo e textos continuam sendo do Finanpy.

### 9.1 Princípios

- **Claro e escuro**: os dois modos são completos. O usuário escolhe no perfil ou na sidebar "Sistema" (padrão, segue o dispositivo), "Claro" ou "Escuro" (RF54–RF55). Visitantes seguem o dispositivo.
- **Tokens semânticos**: os templates só usam tokens (`bg-canvas`, `text-ink`, `bg-brand`...), nunca cores fixas do Tailwind nem a variante `dark:`. Cada token tem um valor em cada modo.
- **Verde como identidade**: o verde (`brand`) marca a ação principal, a conta principal, o card de saldo e o item ativo do menu (em `mint`).
- **Semântica de cor**: verde para entradas (`positive`), vermelho para saídas e exclusões (`danger-ink` / `danger`). Transferências são neutras (`ink`).
- **Acessibilidade**: contraste WCAG AA conferido nos dois modos (texto ≥ 4,5:1; bordas de campo e anel de foco ≥ 3:1).
- **Consistência**: componentes definidos uma única vez em `base.html` e reutilizados em todas as telas.

### 9.2 Tokens de cor

Definidos como variáveis CSS em `base.html` (`:root` = claro; `:root[data-theme="dark"]` e `@media (prefers-color-scheme: dark) :root[data-theme="system"]` = escuro) e expostos ao Tailwind por `@theme inline` como `--color-<token>`. Aceitam modificador de opacidade (`bg-ink/8`, `bg-danger/10`).

| Token | Uso | Claro | Escuro |
|---|---|---|---|
| `canvas` | Fundo da página | `#ffffff` | `#0e0f0c` |
| `surface` | Cards, sidebar, campos | `#ffffff` | `#161814` |
| `ink` | Texto principal | `#0e0f0c` | `#e8ebe6` |
| `ink-2` | Texto secundário (subtítulos, ajudas, células) | `#454745` | `#a0a39e` |
| `muted` | Placeholder e borda de campo (só onde 3:1 basta) | `#868685` | `#6a6a69` |
| `line` | Bordas e divisórias | `ink` a 12% | `ink` a 12% |
| `brand` | `btn-primary`, `badge-main`, card de saldo | `#9fe870` | `#9fe870` |
| `on-brand` | Texto sobre `brand` | `#163300` | `#163300` |
| `mint` / `mint-ink` | Superfície verde suave e seu texto (item ativo, ícones, sucesso, badge de entrada) | `#e2f6d5` / `#163300` | `#1a2e10` / `#9fe870` |
| `positive` | Valores de entrada | `#054d28` | `#9fe870` |
| `danger` | Fundo do `btn-danger`, borda de campo inválido | `#d03238` | `#d03238` |
| `danger-ink` | Texto de saídas e erros | `#b4262c` | `#ff7a7f` |
| `warning` / `warning-ink` | Avisos | `#ffd11a` / `#4a3c00` | `#ffd11a` / `#ffd11a` |
| `focus` | Anel de foco | `#163300` | `#9fe870` |

O verde `#9fe870` tem contraste 1,5:1 sobre branco: por isso, no claro, o anel de foco é verde-escuro e o nome em destaque da home usa `mint-ink`. O `#d03238` tem 3,6:1 sobre o fundo escuro: por isso o texto de saídas usa `danger-ink`. O `<html>` recebe `data-theme` (`request.theme`, ver 8.4) e a propriedade `color-scheme` acompanha o modo, para os controles nativos (datas, selects).

### 9.3 Tipografia

Fonte **Inter** (Google Fonts, pesos 400, 500, 600, 700 e 900), com `font-feature-settings: "calt"`.

| Elemento | Classe |
|---|---|
| Display (home) | `text-5xl md:text-7xl lg:text-8xl font-black leading-[0.85] tracking-tight` |
| H1 (página) | `page-title` = `text-3xl md:text-4xl font-black leading-[0.95] tracking-tight text-ink` |
| Subtítulo da página | `page-subtitle` = `mt-2 text-sm md:text-base text-ink-2` |
| H2 (seção) | `section-title` = `text-xl font-semibold tracking-tight text-ink` |
| Título de card | `card-title` = `text-[22px] font-semibold leading-tight tracking-tight` |
| Rótulo de valor (cards de resumo) | `stat-label` = `text-sm font-semibold text-ink-2` |
| Sobretítulo | `eyebrow` = `text-xs font-semibold uppercase tracking-wide text-ink-2` |
| Valores em destaque | `text-2xl md:text-3xl font-black tracking-tight tabular-nums` (saldo total: `text-4xl`) |

### 9.4 Componentes (definidos em `base.html`)

O `<style type="text/tailwindcss">` do `base.html` é a fonte da verdade; a tabela resume. No Tailwind v4, `@apply` só aceita utilitários registrados: por isso as bases reaproveitadas (`btn`, `badge`, `nav-link`, `segmented-item`) são `@utility` e o resto fica em `@layer components`. O foco usa `outline-hidden` (e não `outline-none`, que no v4 remove o contorno também no alto contraste).

| Componente | Classes | Visual |
|---|---|---|
| Botões | `btn-primary`, `btn-secondary`, `btn-ghost`, `btn-danger` | Pílulas (`rounded-full`, `font-semibold`). Primário: `bg-brand text-on-brand`. Secundário: `bg-ink/8 text-ink`. Os dois crescem no hover (`scale-105`) e encolhem no clique (`scale-95`), só com `motion-safe`. Ghost: transparente, `text-ink-2`. Danger: `bg-danger text-white`. |
| Card | `card`, `card-accent` | `rounded-3xl md:rounded-[30px] border border-line bg-surface`, sem sombra. `card-accent`: `bg-mint` com borda `brand`. |
| Card de saldo (dashboard) | utilitários | `rounded-3xl md:rounded-[30px] bg-brand text-on-brand`; o resultado do mês fica em `on-brand` (as cores de entrada/saída não têm contraste sobre o verde). |
| Formulários | `form-label`, `form-input`, `form-help`, `form-error` | Campo `rounded-[10px] border-muted bg-surface px-4 py-3 text-base`; foco: borda `ink` + `ring-2 ring-focus`; inválido (`aria-[invalid=true]:`, o Django marca o widget): borda e anel `danger`. |
| Badges | `badge-income`, `badge-expense`, `badge-neutral`, `badge-main` | Pílulas `text-xs font-semibold`. Entrada: `bg-mint text-positive`. Saída: `bg-danger/10 text-danger-ink`. Neutro (tipo de conta, moeda): `bg-ink/6 text-ink-2`. Conta principal: `bg-brand text-on-brand`, `shrink-0 whitespace-nowrap`, sempre ao lado do nome da conta. |
| Avisos | `notice-success`, `notice-info`, `notice-warning`, `notice-danger`, `link` | `rounded-2xl p-3 text-sm`. Sucesso: `bg-mint text-mint-ink`. Info: `bg-ink/6`. Aviso: `bg-warning/15 text-warning-ink`. Perigo: `bg-danger/10 text-danger-ink`. `link`: link sublinhado com anel de foco, usado dentro dos avisos. |
| Tabela | `table` | Cabeçalho `text-xs font-semibold uppercase text-ink-2`, linhas com `border-line` (a última sem borda), hover `bg-ink/3`. |
| Menu lateral | `nav-link`, `nav-link-active` | Pílulas `font-semibold text-ink-2`; ativo: `bg-mint text-mint-ink`. |
| Seletores | `segmented`, `segmented-item`, `segmented-item-active` | Controle segmentado em pílula (`bg-ink/6`); item ativo `bg-surface text-ink ring-1 ring-line`. Usado pelos seletores de idioma e de tema. |
| Logo | `components/_logo.html` (`brand-logo`, `brand-mark`) | Quadrado verde `rounded-[10px]` com "F" `font-black` em `on-brand`, seguido de "Finanpy" `font-black text-ink`. |
| Tutorial (RF56) | `tour-spotlight`, `tour-popover`, `tour-arrow` | `tour-spotlight`: recorte `rounded-3xl` com anel `brand` sobre o elemento-alvo e o resto da página escurecido (`box-shadow` de `black/60`), sem bloquear cliques (`pointer-events-none`). `tour-popover`: balão `card` com borda `brand` e `max-w-sm`, ao lado do alvo ou fixo no canto inferior (largura total no mobile). `tour-arrow`: seta `text-brand` que pula (`animate-bounce`, só com `motion-safe`) apontando o alvo. `tour-spotlight-soft`: variante das dicas (RF60), só o anel, sem escurecer. |
| Ícone de destaque | `feature-icon` | `size-12 rounded-2xl bg-mint text-mint-ink` (home, estado vazio). |

- **Favicon**: SVG inline em data URI no `<head>`: quadrado `rx=10` em `#9fe870` com o "F" em `#163300` desenhado como `path`. `<meta name="theme-color">` em branco (claro) e `#0e0f0c` (escuro).
- **Checkbox**: o `StyledFormMixin` aplica `size-5 accent-mint-ink`.

### 9.5 Padrões de botões

| Variante | Uso |
|---|---|
| `btn-primary` | Ação principal da tela (Salvar, Nova transação, Entrar, Cadastre-se, Transferir) |
| `btn-secondary` | Ações secundárias (Cancelar, Voltar, Filtrar, atalhos) |
| `btn-ghost` | Ações discretas em tabelas e cards (Editar, Transferir, Ver todas) |
| `btn-danger` | Ações destrutivas (Excluir, Confirmar exclusão) |

Regra: no máximo **um** `btn-primary` por tela/formulário. Barras de navegação (navbar pública e sidebar) nunca usam `btn-primary`. Nas listagens, o `btn-primary` de criação fica no cabeçalho e é sempre visível, inclusive com a lista vazia; o estado vazio nunca usa `btn-primary` (ver 9.9).

Foco: todo elemento interativo tem anel de foco visível pelo teclado, `focus-visible:ring-2 ring-focus` com `ring-offset-2` na cor do fundo (`ring-offset-canvas` na página; `ring-offset-surface` na sidebar e dentro de cards, já aplicado pelo `.card` aos botões). `btn`, `nav-link`, `segmented-item`, `brand-logo` e `link` já o incluem. O `form-input` tem foco próprio (borda `ink` + anel `focus`). Com a sidebar aberta no mobile, o conteúdo recebe `inert`.

### 9.6 Inputs e forms

- Todos os campos recebem `form-input` automaticamente via `StyledFormMixin` (`core/forms.py`). Exceções: `CheckboxInput` recebe `size-5 accent-mint-ink`, e todo `DateInput` usa `type='date'` com formato `%Y-%m-%d`.
- Cada campo é renderizado por `components/_form_field.html` (label + input + ajuda + erros).
- Formulários ficam dentro de um `card`, com `max-w-xl` e `space-y-5`; rodapé `flex justify-end gap-3` com `btn-secondary` (Cancelar) e `btn-primary` (Salvar).
- Erros gerais (`non_field_errors`) no topo do form em `notice-danger`.
- Campos com erro: o Django renderiza `aria-invalid="true"` e `aria-describedby` para `<auto_id>_error`; o `form-input` pinta borda e anel em `danger`.
- Pré-requisitos (select obrigatório sem opções): aviso `notice-warning` no topo com links `link` para "Nova conta"/"Nova categoria" (links, não botões, para manter um único `btn-primary`).

### 9.7 Grids e layout

| Contexto | Classes |
|---|---|
| Container de página | `mx-auto w-full max-w-7xl px-4 md:px-8 py-6 md:py-8` |
| Cards de resumo (dashboard) | `grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4 md:gap-6` (saldo total `sm:col-span-2 xl:col-span-1`) |
| Conteúdo dois blocos | `grid grid-cols-1 xl:grid-cols-3 gap-6` (principal `xl:col-span-2`). Grids de 3 colunas só a partir de `xl`: em `lg` a sidebar fixa deixa ~700px |
| Cabeçalho de página | `flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6` |
| Listas em mobile | Tabela com `overflow-x-auto` dentro de `card` |
| Texto do usuário (nomes, descrições) | `wrap-anywhere` em células de tabela; `break-words` em cards e badges de categoria (só quebra palavras maiores que a linha, nunca no meio de "Principal" ou "Supermercado"); nunca `truncate` |
| Listagem de contas | `grid-cols-1 sm:grid-cols-2 xl:grid-cols-3` (com a sidebar fixa, `lg` deixa ~700px, estreito para 3 cards); nome em largura total com o `badge-main` ao lado e tipo/moeda numa linha própria |
| Cabeçalho do dashboard | Título em cima; atalhos e "Ocultar saldos" numa linha própria (`justify-between`) |
| Hero da home | Alinhado à esquerda, título display, CTAs em pílula |

### 9.8 Menus

- **Área pública** (`_navbar_public.html`): barra superior fixa, `backdrop-blur bg-canvas/80 border-b border-line`, logo à esquerda (abaixo de `sm` só a marca "F"; o nome fica `sr-only`; abaixo de 360px "Entrar" sai da barra, pois a home e o cadastro já levam ao login) e, à direita, o seletor de idioma, "Entrar" (`btn-ghost`) e "Cadastre-se" (`btn-secondary`). Usuário autenticado vê só "Ir para o dashboard" (`btn-secondary`).
- **Área autenticada** (`_sidebar.html`): sidebar fixa à esquerda em `lg` (`w-64 bg-surface border-r border-line`), com Dashboard, Transações, Transferências, Contas, Categorias e Perfil; no rodapé, os seletores de idioma e de tema e "Sair" (form POST). Abaixo de `lg`, abre pelo botão "menu" da topbar (`bg-canvas/80 backdrop-blur`), com fundo `bg-black/40`.
- Item ativo usa `nav-link-active` (comparação com `request.resolver_match.url_name`).
- **Seletor de idioma** (`components/_language_switcher.html`): `segmented` com "PT" e "EN", form POST com `next`. Na sidebar envia para `language_update`; na navbar pública, no login e no cadastro, para `set_language`. O ativo usa `segmented-item-active` e `aria-current="true"`; cada botão tem `lang` e `aria-label` com o nome do idioma.
- **Seletor de tema** (`components/_theme_switcher.html`): `segmented` com três botões de ícone (monitor = Sistema, sol = Claro, lua = Escuro), cada um com `title` e `aria-label`; form POST com `next` para `theme_update`. Só na sidebar (usuário logado).
- O `<html>` do `base.html` tem `lang="{{ LANGUAGE_CODE }}"` e `data-theme="{{ request.theme }}"`.

### 9.9 Feedback e estados

- **Mensagens** (`_messages.html`): sucesso `notice-success`, erro `notice-danger`, aviso `notice-warning`, informação `notice-info`, conforme `message.level_tag`.
- **Estado vazio** (`_empty_state.html`): `feature-icon`, texto e, opcionalmente (`button_label` + `button_url`), um `btn-secondary`. Nas listagens, em que o cabeçalho já tem a mesma ação, fica sem botão. No dashboard, sem transações: com conta e categoria, "Nova transação"; com conta mas sem categoria, "Nova categoria"; sem conta, só o texto.
- **Valores**: entradas em `text-positive` com `+`, saídas em `text-danger-ink` com `−`, sempre `tabular-nums`. Zero em totais aparece neutro (`text-ink`, sem sinal; `on-brand` no card de saldo). Transferências em `text-ink`, sem sinal; entre moedas, o valor enviado e, abaixo, `→` o recebido. Todo valor passa pelo filtro `money`. Totais com mais de uma moeda mostram uma linha por moeda.
- **Ação "Ver todas" no topo de uma tabela**: `btn-ghost` compacto (`px-3 py-1.5`) com `-mr-3`.

---

## 10. User stories

### Épico 1 — Acesso e autenticação

**US01** — Como visitante, quero ver uma página de apresentação para entender o que é o Finanpy.
- [X] A página `/` é acessível sem login.
- [X] Exibe título, descrição do produto e botões "Cadastre-se" e "Entrar".
- [X] É responsiva e segue o design system.

**US02** — Como visitante, quero me cadastrar com meu e-mail para começar a usar o sistema.
- [X] Formulário com nome, sobrenome, e-mail, senha e confirmação de senha.
- [X] E-mail duplicado exibe erro "Já existe um usuário com este e-mail."
- [X] Senhas fracas ou divergentes exibem erros em português.
- [X] Após cadastro, sou autenticado e levado ao dashboard.
- [X] Um perfil é criado automaticamente.

**US03** — Como usuário, quero entrar com e-mail e senha.
- [X] O campo de login é rotulado "E-mail".
- [X] Credenciais inválidas exibem mensagem de erro sem revelar qual campo está errado.
- [X] Após login, sou redirecionado ao dashboard.

**US04** — Como usuário, quero sair do sistema.
- [X] O botão "Sair" encerra a sessão via POST.
- [X] Sou redirecionado à página inicial.

### Épico 2 — Perfil

**US05** — Como usuário, quero editar meus dados pessoais.
- [X] Posso alterar nome, sobrenome, telefone e data de nascimento.
- [X] Vejo mensagem "Perfil atualizado com sucesso."

**US14** — Como usuário, quero ocultar meus saldos para ter privacidade ao usar o sistema perto de outras pessoas.
- [X] No dashboard e na listagem de contas, há um botão "Ocultar saldos" / "Mostrar saldos".
- [X] Com os saldos ocultos, o saldo total, o saldo de cada conta e as entradas, saídas e resultado do mês aparecem como "R$ ••••••", em cor neutra (sem revelar valor negativo).
- [X] A preferência continua valendo depois de sair e entrar de novo.
- [X] Os valores das transações (últimas transações e listagem) continuam visíveis.

**US16** — Como usuário que vive fora do Brasil, quero usar o sistema em português ou em inglês.
- [X] No Perfil, há uma seção "Preferências" com "Idioma" (Português (Brasil) / English (UK)).
- [X] Na sidebar, o seletor "PT" / "EN" troca o idioma na hora e me mantém na mesma página.
- [X] Em inglês, menus, títulos, botões, formulários, mensagens, erros de validação, estados vazios e nomes de tipos e moedas aparecem em inglês.
- [X] Meus dados (nomes de contas e categorias, descrições, banco) aparecem exatamente como digitei, em qualquer idioma.
- [X] Em inglês e em português, as datas aparecem com o dia primeiro (`02/12/2026`); os números aparecem como `€ 1,234.56` em inglês e `€ 1.234,56` em português.
- [X] A escolha continua valendo depois de sair e entrar de novo, inclusive em outro dispositivo.
- [X] Na home, no login e no cadastro, o idioma segue o navegador e posso trocá-lo pela navbar; ao me cadastrar, esse idioma vira o do meu perfil.

**US17** — Como usuário que vive em outro fuso horário, quero que o "mês corrente" siga o meu relógio.
- [X] No Perfil, em "Preferências", escolho o fuso horário (por exemplo `Europe/Dublin`); o padrão é `America/Sao_Paulo`.
- [X] Os totais do mês no dashboard e a data padrão de uma nova transação usam o "hoje" do meu fuso.

### Épico 3 — Contas bancárias

**US06** — Como usuário, quero cadastrar minhas contas bancárias.
- [X] Informo nome, banco, tipo e saldo inicial.
- [X] A conta aparece na listagem com saldo atual calculado.

**US07** — Como usuário, quero editar e excluir minhas contas.
- [X] Só vejo e altero contas minhas (acesso a conta de outro usuário retorna 404).
- [X] A exclusão exige confirmação e avisa que as transações da conta também serão excluídas.

**US15** — Como usuário com contas em países diferentes, quero que cada conta tenha sua moeda.
- [X] Escolho a moeda (BRL, EUR, USD ou GBP) ao cadastrar ou editar a conta; o padrão é BRL.
- [X] A listagem de contas mostra a moeda (badge) e o saldo com o símbolo certo (`€ 1.234,56`).
- [X] No formulário de transação, cada conta aparece com a moeda ("AIB (EUR)").
- [X] Transações, saldos e totais aparecem com o símbolo da moeda da conta.
- [X] O dashboard e os totais da listagem de transações mostram uma linha por moeda; reais e euros nunca são somados.
- [X] Ao trocar a moeda de uma conta com transações, preciso confirmar, e vejo o aviso de que os valores não são convertidos.
- [X] Com os saldos ocultos, cada valor mascarado mantém o símbolo da sua moeda (`€ ••••••`).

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

**US20** — Como usuário, quero usar o Finanpy no modo claro ou no escuro.
- [X] Por padrão, o tema segue o modo do meu dispositivo.
- [X] Escolho "Sistema", "Claro" ou "Escuro" no perfil ou pelo seletor da sidebar, e a escolha vale em todas as páginas.
- [X] Nos dois modos, textos, valores, badges, avisos e foco do teclado têm contraste adequado.

**US21** — Como usuário novo, quero ser guiado no primeiro acesso para começar a usar o Finanpy sem me perder.
- [X] Logo após o cadastro, o dashboard me mostra onde criar minha primeira conta.
- [X] Depois de cada missão, o tutorial me leva à próxima: categoria e, por fim, transação.
- [X] Ao terminar, vejo meu saldo atualizado e concluo o tutorial.
- [X] Posso pular o tutorial a qualquer momento e refazê-lo pelo perfil.
- [X] Funciona no celular, no modo claro e no escuro e nos dois idiomas.

**US22** — Como usuário que terminou o tutorial, quero uma missão bônus para aprender a transferir entre contas.
- [X] Ao terminar as três missões, posso aceitar a missão bônus ou concluir o tutorial.
- [X] A missão bônus me guia para criar uma segunda conta e fazer minha primeira transferência.
- [X] Ao terminar, vejo os saldos das duas contas e concluo o tutorial.

**US23** — Como usuário, quero dicas rápidas na primeira vez que encontro um recurso menos óbvio.
- [X] Vejo uma dica de cada vez, sem a tela escurecer: ocultar saldos, idioma e tema, conta principal e filtros de transações.
- [X] Cada dica aparece uma única vez; "Entendi" a dispensa e "Não mostrar dicas" dispensa todas.
- [X] Refazer o tutorial volta a mostrar as dicas.

### Épico 4 — Categorias

**US08** — Como usuário, quero criar categorias de entrada e saída.
- [X] Informo nome e tipo.
- [X] Não posso ter duas categorias com mesmo nome e tipo.

**US09** — Como usuário, quero editar e excluir categorias.
- [X] Categoria com transações não pode ser excluída; vejo mensagem explicativa.

### Épico 5 — Transações

**US10** — Como usuário, quero registrar uma entrada ou saída.
- [X] Informo descrição, valor, tipo, data, conta e categoria.
- [X] Só vejo minhas contas e categorias nos selects.
- [X] Valor deve ser maior que zero.
- [X] Categoria deve ser do mesmo tipo da transação.
- [X] A data vem preenchida com o dia atual.

**US11** — Como usuário, quero ver e filtrar minhas transações.
- [X] Lista ordenada por data decrescente, paginada (20 por página).
- [X] Filtro por mês/ano e por tipo.
- [X] Entradas em verde, saídas em rosa.

**US12** — Como usuário, quero editar e excluir transações.
- [X] Alterações refletem imediatamente no saldo das contas e no dashboard.

### Épico 6 — Dashboard

**US13** — Como usuário, quero uma visão geral das minhas finanças.
- [X] Vejo saldo total, entradas do mês e saídas do mês.
- [X] Vejo saldo por conta.
- [X] Vejo as 5 últimas transações.
- [X] Vejo atalhos para criar transação, conta e categoria.
- [X] Sem dados, vejo estados vazios com chamada para ação.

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
| R18 | Cor fixa em um template quebra um dos modos (texto escuro no escuro) | Médio | Templates só usam tokens semânticos (9.2), nunca cores do Tailwind nem `dark:`; contraste conferido nos dois modos. |
| R19 | Tutorial atrapalha quem já sabe usar o sistema ou trava a tela | Baixo | Sempre dá para pular; o destaque não bloqueia cliques; nos formulários o balão fica no canto; usuários antigos não o veem (RF58). |
| R20 | Dicas em excesso viram ruído | Baixo | Uma dica por vez, uma única vez cada, sem escurecer a tela, só depois do tutorial; "Não mostrar dicas" desliga todas (RF60–RF61). |

### 12.1 Backlog futuro — multimoeda e idioma

A moeda por conta (RF34–RF37) é a etapa 1 de um plano maior. As etapas 2 e 3 já estão detalhadas neste PRD; a etapa 4 **não faz parte do escopo atual** e só entra após serem detalhadas aqui:

| Etapa | Entrega |
|---|---|
| 2 | **Detalhada:** idioma da interface e fuso horário no perfil (RF38–RF43, RNF19, US16–US17; Sprint 12 no `TASKS.md`). Decisão: o português continua sendo o idioma de origem dos textos, e o inglês é uma tradução. |
| 3 | **Detalhada:** conta principal e transferências entre contas, inclusive entre moedas (valor enviado e valor recebido), sem contar como entrada ou saída (RF44–RF48, US18–US19; Sprint 13 no `TASKS.md`). |
| 4 | Moeda principal no perfil, cotações de câmbio por data e consolidado convertido ("≈ € 3.190,45"), sempre como informação secundária. |

---
