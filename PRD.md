# PRD — Finanpy

> Sistema de gestão de finanças pessoais
> Versão do documento: 1.1 • Data: 19/12/2026 (1.0: 03/11/2026)
>
> **Novidades da versão 1.1:** verificação de e-mail e e-mail de boas-vindas (RF62–RF67), avaliações do Finanpy com solicitação aos usuários, moderação e exibição na home (RF68–RF75), segurança da conta (recuperação e troca de senha, troca de e-mail, proteção contra força bruta e alertas por e-mail, RF76–RF82), privacidade e LGPD (termos de uso, política de privacidade, exportação e exclusão dos dados, RF83–RF86) e preparação para produção (RNF20–RNF28, seção 8.5). Tarefas nas Sprints 17 a 20 do `TASKS.md`.

---

## 1. Visão geral

O **Finanpy** é uma aplicação web de gestão de finanças pessoais, construída em **Python + Django full stack**, com frontend renderizado pelo **Django Template Language (DTL)** e estilizado com **TailwindCSS**. O usuário cadastra suas contas bancárias, organiza categorias de lançamentos, registra transações de entrada e saída e transfere dinheiro entre as próprias contas, acompanhando tudo em um dashboard consolidado.

O projeto segue a premissa de **simplicidade e ausência de over engineering**: recursos nativos do Django, Class Based Views, SQLite no desenvolvimento, PostgreSQL em produção e nenhuma funcionalidade além do escopo descrito neste documento.

---

## 2. Sobre o produto

| Item | Descrição |
|---|---|
| Nome | Finanpy |
| Tipo | Aplicação web (SSR — server side rendering) |
| Plataforma | Navegador (desktop, tablet e mobile — responsivo) |
| Idioma da interface | Português brasileiro |
| Idioma do código | Inglês |
| Autenticação | Sistema nativo do Django, login por **e-mail**, com confirmação do e-mail por link |
| Banco de dados | SQLite no desenvolvimento e nos testes locais; PostgreSQL em produção |
| E-mail | Envio por SMTP com o backend nativo do Django (confirmação, boas-vindas, recuperação de senha, alertas de segurança e pedido de avaliação) |

**Módulos do produto:**

1. **Site público** — página de apresentação com chamadas para "Cadastre-se" e "Entrar", as avaliações dos usuários, os termos de uso e a política de privacidade.
2. **Autenticação** — cadastro, confirmação de e-mail, e-mail de boas-vindas, login (por e-mail), logout, recuperação de senha e proteção contra tentativas abusivas.
3. **Perfil** — dados complementares do usuário.
4. **Contas bancárias** — cadastro e acompanhamento de saldo das contas.
5. **Categorias** — classificação de transações em categorias de entrada ou saída.
6. **Transações** — registro de entradas e saídas vinculadas a uma conta e uma categoria.
7. **Transferências** — movimentação de dinheiro entre as contas do próprio usuário (ex.: da conta principal para a reserva do aluguel ou para a poupança).
8. **Dashboard** — visão consolidada após o login.
9. **Avaliações** — o usuário avalia o Finanpy (nota e comentário) quando solicitado; as avaliações aprovadas aparecem na home.
10. **Segurança e privacidade da conta** — troca de senha e de e-mail, exportação dos próprios dados e exclusão da conta.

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
9. Garantir que o e-mail do usuário é real (confirmação por link) e recebê-lo com um **e-mail de boas-vindas**.
10. Coletar **avaliações** dos usuários e exibir as aprovadas na home como prova social.
11. Rodar em **produção** com segurança (HTTPS, `DEBUG=False`), PostgreSQL, servidor de aplicação, CSS compilado, integração contínua e backups.
12. Dar ao usuário **autonomia sobre a própria conta** (recuperar e trocar a senha, trocar o e-mail) e cumprir a **LGPD** (termos e política de privacidade, exportação e exclusão dos dados).

---

## 6. Requisitos funcionais

### 6.1 Site público

| ID | Requisito |
|---|---|
| RF01 | O sistema deve ter uma página inicial pública de apresentação do produto. |
| RF02 | A página inicial deve exibir os botões "Cadastre-se" e "Entrar". |
| RF03 | Usuário já autenticado que acessar a página inicial deve ver o botão "Ir para o dashboard". |
| RF75 | A página inicial tem a seção "O que dizem nossos usuários", com a nota média (uma casa decimal, ex.: "4,7 de 5") e a quantidade de avaliações aprovadas, e até 6 avaliações aprovadas e autorizadas para publicação (RF71), das mais recentes para as mais antigas: estrelas, comentário, nome no formato "Maria S." e mês/ano. A seção só aparece com pelo menos 3 avaliações publicáveis. Os comentários são dados do usuário e nunca são traduzidos (RF43). |

### 6.2 Autenticação (app `users`)

| ID | Requisito |
|---|---|
| RF04 | O usuário deve se cadastrar informando nome, sobrenome, e-mail, senha e confirmação de senha, e marcando o aceite dos Termos de uso e da Política de privacidade (RF84). |
| RF05 | O e-mail deve ser único no sistema. |
| RF06 | O login deve ser feito com **e-mail e senha** (sem username). |
| RF07 | Após o cadastro, o usuário deve ser autenticado automaticamente e redirecionado ao dashboard. |
| RF08 | Após o login, o usuário deve ser redirecionado ao dashboard. |
| RF09 | O usuário deve poder sair do sistema (logout), sendo redirecionado à página inicial. |
| RF10 | Páginas internas devem exigir autenticação; usuários anônimos são redirecionados ao login. |

**Confirmação de e-mail e boas-vindas.** O formato do e-mail já é validado no cadastro (`EmailField`); a confirmação por link prova que o endereço existe e pertence ao usuário. Ela não bloqueia o uso: o cadastro continua levando direto ao dashboard e ao tutorial (RF07, RF56).

| ID | Requisito |
|---|---|
| RF62 | Ao concluir o cadastro, o sistema envia ao e-mail informado uma mensagem de confirmação com um link único. O link vale **3 dias** e só pode ser usado uma vez (o token deixa de valer quando o e-mail é confirmado). |
| RF63 | Enquanto o e-mail não for confirmado, o usuário usa o sistema normalmente, e todas as páginas autenticadas mostram um aviso (`notice-warning`) "Confirme seu e-mail: enviamos um link para maria@exemplo.com" com a ação "Reenviar link". O reenvio é aceito no máximo uma vez a cada **2 minutos**; antes disso, o sistema informa quanto falta. Sem e-mail confirmado, o usuário não pode avaliar o Finanpy (RF68). |
| RF64 | Ao abrir o link, o e-mail é marcado como confirmado (`User.email_verified`, `email_verified_at`), mesmo sem estar logado ou em outro dispositivo, e o usuário vê a mensagem "E-mail confirmado. Boas-vindas ao Finanpy!" (no dashboard, se logado; senão, no login). Link expirado, inválido ou já usado mostra uma página explicando o motivo, com "Reenviar link" (logado) ou "Entrar" (visitante). |
| RF65 | Ao confirmar o e-mail, o sistema envia **uma única vez** o e-mail de boas-vindas: saudação pelo primeiro nome, os três primeiros passos (criar conta, categoria e transação) e um link para o dashboard. |
| RF66 | Todo e-mail do sistema (confirmação, boas-vindas, recuperação de senha, alertas de segurança, exclusão de conta e pedido de avaliação) é enviado no idioma do perfil do usuário (RF38), em texto puro e HTML, com o remetente `DEFAULT_FROM_EMAIL`. Uma falha de envio nunca desfaz a ação do usuário: o cadastro é concluído, o erro é registrado no log e o usuário vê "Não conseguimos enviar o e-mail de confirmação. Use 'Reenviar link'." |
| RF67 | Usuários cadastrados antes desta funcionalidade são marcados como confirmados pela migração e não recebem o e-mail de boas-vindas. |

**Recuperação e segurança da conta.** Tudo com as views e os tokens nativos do Django (`PasswordResetView`, `PasswordResetConfirmView`, `PasswordChangeView`), estilizados no design system. Os limites de tentativas usam o cache do Django (RNF28).

| ID | Requisito |
|---|---|
| RF76 | A tela de login tem o link "Esqueci minha senha", que leva a um formulário com o e-mail. Depois do envio, a resposta é **sempre a mesma**, exista ou não uma conta com aquele e-mail: "Se houver uma conta com este e-mail, enviamos um link para criar uma nova senha." (sem revelar quem é cadastrado). O e-mail sai no idioma do perfil, com um link que vale **1 hora** e serve uma única vez (`PASSWORD_RESET_TIMEOUT = 3600`; o token nativo deixa de valer quando a senha muda). |
| RF77 | O link abre o formulário "Nova senha" + "Confirmação", validado pelos `AUTH_PASSWORD_VALIDATORS`. Ao salvar: a senha é trocada, todas as sessões abertas em outros dispositivos são encerradas (comportamento nativo: o hash da sessão depende da senha), o usuário é levado ao login com "Senha alterada. Entre com a nova senha." e recebe o alerta de segurança (RF82). Como o link prova a posse do e-mail, um e-mail ainda não confirmado passa a confirmado, com as boas-vindas (RF64–RF65). Link inválido, expirado ou usado mostra a explicação e o atalho "Pedir novo link". |
| RF78 | No perfil, em "Segurança e privacidade", o usuário pode **alterar a senha** informando a senha atual, a nova e a confirmação. A sessão atual continua ativa (`update_session_auth_hash`), as demais são encerradas, o usuário vê "Senha alterada com sucesso." e recebe o alerta de segurança (RF82). |
| RF79 | No perfil, o usuário pode **alterar o e-mail** informando o novo endereço e a senha atual. O novo e-mail precisa ser único; o sistema envia um link de confirmação **para o novo endereço** (válido por 3 dias, uso único) e, até a confirmação, o login continua com o e-mail antigo e o perfil mostra "Aguardando confirmação de novo@exemplo.com" com "Cancelar troca". Ao confirmar, o e-mail muda (já confirmado), a unicidade é conferida de novo e o endereço **antigo** recebe o alerta de segurança (RF82). Só existe uma troca pendente por vez; um pedido novo substitui o anterior. |
| RF80 | **Proteção contra força bruta** no login do site e do admin: após **5 tentativas erradas** para o mesmo e-mail em 15 minutos, ou **20** do mesmo IP, novas tentativas são recusadas por **15 minutos** com "Muitas tentativas de acesso. Tente novamente em alguns minutos ou use 'Esqueci minha senha'." A mensagem é a mesma para e-mails cadastrados ou não. Um login certo zera o contador daquele e-mail. As tentativas recusadas são registradas no log com e-mail e IP. |
| RF81 | **Limites de envio**, para que o Finanpy não seja usado para mandar e-mails em massa: recuperação de senha, 1 pedido a cada 2 minutos por e-mail (os excedentes recebem a mesma resposta do RF76, sem novo envio) e 10 por hora por IP; cadastro, 5 por hora por IP; troca de e-mail, 1 pedido a cada 2 minutos por usuário; reenvio da confirmação, como no RF63. Acima do limite, a ação é recusada com mensagem de "tente novamente em alguns minutos". |
| RF82 | **Alertas de segurança** por e-mail (idioma do perfil, sem link de ação além de "Esqueci minha senha"): senha alterada (RF77, RF78) e e-mail alterado (enviado ao endereço antigo, mostrando o novo parcialmente, como `no***@exemplo.com`, RF79). Todos dizem data e hora (no fuso do perfil) e o que fazer se não foi o usuário. |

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

    D --> D1[Preenche nome, sobrenome, e-mail e senha e aceita os termos]
    D1 --> D2{Dados válidos?}
    D2 -- Não --> D1
    D2 -- Sim --> D3[Usuário e perfil criados]
    D3 --> V1[E-mail de confirmação enviado]
    V1 --> T[Tutorial de primeiro acesso: conta, categoria e transação]
    T --> F
    V1 -.-> V2[Usuário abre o link do e-mail]
    V2 --> V3{Link válido?}
    V3 -- Sim --> V4[E-mail confirmado + e-mail de boas-vindas]
    V3 -- Não --> V5[Página de link inválido: reenviar link]

    E --> E1[Informa e-mail e senha]
    E1 --> E2{Credenciais válidas?}
    E2 -- Não --> E3{5 erros em 15 min?}
    E3 -- Não --> E1
    E3 -- Sim --> E4[Bloqueio por 15 minutos] --> E1
    E2 -- Sim --> F[Dashboard]
    E1 --> P1[Esqueci minha senha]
    P1 --> P2[Informa o e-mail: resposta sempre igual]
    P2 -.-> P3[Abre o link do e-mail, válido por 1 hora]
    P3 --> P4[Define a nova senha] --> E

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
    J --> J2[Segurança e privacidade]
    J2 --> J3[Alterar senha]
    J2 --> J4[Alterar e-mail: confirma no novo endereço]
    J2 --> J5[Exportar meus dados: arquivo ZIP]
    J2 --> J6[Excluir minha conta: senha + confirmação] --> B
    K --> B

    F --> R0{Apto a avaliar?}
    R0 -- Sim --> R1[Card 'Está gostando do Finanpy?']
    R1 --> R2[Avaliar: nota + comentário + autorização]
    R1 --> R3[Agora não: volta em 30 dias]
    R1 --> R4[Não perguntar mais]
    R2 --> R5[Avaliação pendente de moderação]
    R5 --> R6{Aprovada no admin e autorizada?}
    R6 -- Sim --> B
```

### 6.10 Avaliações (app `reviews`)

**Apto a avaliar:** e-mail confirmado (RF64), tutorial concluído ou pulado (`Profile.onboarding_completed`), cadastro há pelo menos **7 dias**, pelo menos **5 transações** registradas, nenhuma avaliação enviada e "Não perguntar mais" não escolhido. Os limites ficam em constantes de `reviews/eligibility.py`.

| ID | Requisito |
|---|---|
| RF68 | Quando o usuário estiver apto e não houver adiamento ativo, o dashboard mostra o card "Está gostando do Finanpy?" com as ações "Avaliar" (abre o formulário), "Agora não" e "Não perguntar mais". O card não aparece enquanto o tutorial estiver ativo (RF56) e nunca cobre o conteúdo (fica no fluxo da página, abaixo dos cards de resumo). |
| RF69 | "Agora não" adia o card por **30 dias** (`Profile.review_prompt_snoozed_until`); "Não perguntar mais" o desliga de vez e também impede o e-mail de pedido (`Profile.review_prompt_dismissed`). As duas ações voltam à página atual com mensagem de sucesso. |
| RF70 | Um comando agendado (`python manage.py send_review_requests`, uma vez por dia via cron) envia **um único** e-mail de pedido de avaliação a quem está apto, tem cadastro há pelo menos **14 dias**, ainda não avaliou, não escolheu "Não perguntar mais" e nunca recebeu esse e-mail (`Profile.review_request_sent_at`). O e-mail traz um link para o formulário de avaliação (que pede login, se necessário, e volta ao formulário) e explica como deixar de receber o pedido. O comando aceita `--dry-run` (lista sem enviar) e usa `SITE_URL` para montar os links. |
| RF71 | O formulário de avaliação (`/review/`) tem: nota de 1 a 5 estrelas (obrigatória), comentário (obrigatório, de 10 a 500 caracteres) e a caixa "Autorizo exibir minha avaliação, com meu primeiro nome e a inicial do sobrenome, na página inicial do Finanpy" (desmarcada por padrão). Sem e-mail confirmado, a página mostra o aviso para confirmar o e-mail e não exibe o formulário. Cada usuário tem no máximo uma avaliação. |
| RF72 | O usuário pode ver, editar e excluir a própria avaliação em `/review/` (exclusão com página de confirmação). Ao editar uma avaliação já moderada, ela volta a ficar pendente. Ao enviar, o usuário vê "Obrigado pela sua avaliação! Ela será analisada antes de aparecer no site." |
| RF73 | Toda avaliação começa como **pendente** e só fica pública depois de **aprovada** no Django admin. O admin lista as avaliações com filtros por situação, nota e autorização, e tem as ações "Aprovar" e "Rejeitar", que gravam a data da moderação (`moderated_at`). Avaliações rejeitadas nunca aparecem no site. |
| RF74 | Aparecem na home (RF75) apenas avaliações aprovadas **e** autorizadas pelo usuário. A nota média e a quantidade consideram todas as aprovadas. Excluir o usuário exclui sua avaliação. |

### 6.11 Privacidade e LGPD

O Finanpy guarda dados financeiros pessoais: o usuário precisa saber o que é coletado e poder levar ou apagar seus dados sem pedir a ninguém (LGPD, art. 18). O Finanpy usa só cookies essenciais (sessão, CSRF e idioma) e nenhum rastreador ou analytics de terceiros, por isso não há banner de cookies.

| ID | Requisito |
|---|---|
| RF83 | Páginas públicas **Termos de uso** (`/terms/`) e **Política de privacidade** (`/privacy/`), nos dois idiomas, linkadas no rodapé público (home, login, cadastro, recuperação de senha), no cadastro, na seção "Segurança e privacidade" do perfil e no rodapé dos e-mails. A política informa, no mínimo: quais dados são coletados (cadastro, perfil, dados financeiros digitados, avaliações, IP nos logs), para quê e com que base legal, com quem são compartilhados (provedor de e-mail e de hospedagem), por quanto tempo são guardados (inclusive os backups de 7 dias, RNF27), os direitos do titular e como exercê-los (exportação RF85, exclusão RF86) e o e-mail de contato (`CONTACT_EMAIL`). Cada documento mostra a data da última atualização. O texto final deve ser revisado pelo responsável pelo Finanpy (R33). |
| RF84 | O cadastro exige marcar "Li e aceito os Termos de uso e a Política de privacidade" (com links que abrem em nova aba). O sistema grava a versão aceita e a data (`User.terms_version`, `terms_accepted_at`). A versão vigente fica em `settings.TERMS_VERSION`; quando ela muda (ou para usuários anteriores a esta funcionalidade), o próximo acesso autenticado leva à página "Atualizamos nossos termos" (`/terms/accept/`), que resume a mudança e pede o aceite antes de seguir. Essa página, logout, termos, privacidade, confirmação de e-mail, exportação e exclusão de conta continuam acessíveis sem o aceite. |
| RF85 | Em "Segurança e privacidade", **Exportar meus dados** baixa um arquivo `finanpy-dados-AAAA-MM-DD.zip` com um CSV por tipo de dado: perfil, contas, categorias, transações, transferências e avaliação. Os CSV são UTF-8 com BOM (abrem certo no Excel), com valores em formato neutro (`1234.56`, datas `AAAA-MM-DD`, moeda ISO) e cabeçalhos em inglês, iguais aos campos do schema (8.4). O arquivo contém só dados do próprio usuário e é gerado na hora (nada fica salvo no servidor). |
| RF86 | Em "Segurança e privacidade", **Excluir minha conta** abre uma página de confirmação que lista o que será apagado (contas, categorias, transações, transferências, perfil e avaliação), avisa que a ação é **irreversível** e sugere exportar os dados antes. A exclusão exige a senha atual. Confirmada, o usuário e todos os seus dados são excluídos (as FKs já permitem: `CASCADE` e `RESTRICT`, 8.4), a sessão é encerrada, a home mostra "Sua conta foi excluída." e o e-mail recebe a confirmação da exclusão. Usuários da equipe (`is_staff`) não podem se excluir por essa página (a exclusão deles é feita no admin). |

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
| RNF09 | Banco de dados SQLite no desenvolvimento e nos testes locais; PostgreSQL em produção (RNF22). O código não usa recursos exclusivos de um dos bancos. |
| RNF10 | Todo model deve possuir `created_at` (`auto_now_add=True`) e `updated_at` (`auto_now=True`). |
| RNF11 | Signals devem ficar em `signals.py` dentro do app correspondente. |
| RNF12 | Isolamento de dados: toda consulta de dados do usuário deve ser filtrada por `request.user`. |
| RNF13 | Proteção CSRF em todos os formulários (nativo do Django). |
| RNF14 | Senhas validadas pelos `AUTH_PASSWORD_VALIDATORS` nativos. |
| RNF15 | Valores monetários com `DecimalField` (nunca `float`). |
| RNF16 | Formatação de datas e valores no padrão do idioma ativo e datas calculadas no fuso horário do usuário (RF41–RF42). Os padrões continuam `pt-br` e `America/Sao_Paulo`. |
| RNF17 | Docker e testes automatizados somente nas sprints finais. O desenvolvimento continua com `.venv` + `runserver` (o `docker-compose.yml` de desenvolvimento segue opcional e roda o `runserver` com SQLite). Produção usa a mesma imagem, com o servidor de aplicação e o `docker-compose.prod.yml` (RNF20). |
| RNF18 | Não adicionar dependências ou funcionalidades fora do escopo deste documento. As únicas dependências de execução novas permitidas são `gunicorn`, `whitenoise` e `psycopg[binary]` (seção 8.1). |
| RNF19 | Internacionalização somente com recursos nativos do Django (`gettext`, `LocaleMiddleware`, `zoneinfo` da biblioteca padrão com o `tzdata` já listado), sem bibliotecas novas. Os catálogos `.po` **e** `.mo` ficam versionados em `locale/`, para o sistema rodar sem o gettext instalado; o gettext é ferramenta de desenvolvimento, necessária só para atualizar traduções (`makemessages` / `compilemessages`). As URLs não têm prefixo de idioma (sem `i18n_patterns`). |
| RNF20 | **Servidor de produção:** a imagem Docker roda o `gunicorn` (`core.wsgi`, número de workers por `WEB_CONCURRENCY`, padrão 3) atrás de um proxy reverso com HTTPS automático (Caddy, serviço do `docker-compose.prod.yml`, configurado no `Caddyfile`). Os estáticos são servidos pelo `whitenoise` (`CompressedManifestStaticFilesStorage`), sem servidor separado. As migrations e o `createcachetable` (RNF28) rodam ao subir o container, antes do `gunicorn`. O `robots.txt` libera só a home, os termos e a política de privacidade, e a home tem `meta description` e tags Open Graph. Com `DEBUG=False`, `python manage.py check --deploy` não pode ter avisos. |
| RNF21 | **Segurança em produção** (ativada quando `DEBUG=False`): HTTPS obrigatório (`SECURE_SSL_REDIRECT`, `SECURE_PROXY_SSL_HEADER` para o proxy), HSTS de 1 ano com subdomínios, cookies de sessão e CSRF `Secure`, `CSRF_TRUSTED_ORIGINS` por variável de ambiente, Content Security Policy nativa do Django (`SECURE_CSP`, com nonce nos `<script>` e `<style>` inline e só recursos do próprio domínio), admin em URL configurável (`ADMIN_URL`) e o sistema se recusa a subir com a `SECRET_KEY` de desenvolvimento (`ImproperlyConfigured`). |
| RNF22 | **Banco de produção:** PostgreSQL (imagem oficial `postgres:17`, volume próprio), configurado por `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` e `POSTGRES_PORT` lidos com `os.environ` (sem `dj-database-url`). Com `POSTGRES_DB` vazio, o sistema usa o SQLite (`SQLITE_PATH`), como hoje. Os dados de um SQLite existente são levados com `dumpdata`/`loaddata` (passo a passo em `docs/deploy.md`). |
| RNF23 | **CSS compilado:** o Tailwind deixa de vir do CDN. As classes e os tokens do `<style type="text/tailwindcss">` do `base.html` passam para `static/src/app.css`, compilado pelo Tailwind standalone CLI (binário, ferramenta de desenvolvimento como o gettext, fora do `requirements.txt` e sem Node) em `static/css/app.css`, que fica **versionado** (como os `.mo`, RNF19) para o sistema rodar sem o CLI. A fonte Inter passa a ser servida do próprio projeto (`static/fonts/`, woff2), sem Google Fonts. O CI confere que o CSS versionado está atualizado. |
| RNF24 | **E-mail:** backend SMTP nativo do Django, configurado por `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` e `DEFAULT_FROM_EMAIL`; no desenvolvimento, o padrão é o backend de console (o e-mail aparece no terminal) e os testes usam o `locmem` nativo. O envio é síncrono, sem fila nem Celery; falhas são capturadas e registradas no log (RF66). Os templates de e-mail ficam em `templates/emails/` (`.txt` e `.html`), com estilos inline. |
| RNF25 | **Observabilidade:** logs em stdout (`LOGGING`, nível por `LOG_LEVEL`), e-mail aos `ADMINS` em erro 500 (`mail_admins` nativo), endpoint `/health/` (200 com o banco respondendo, 503 sem banco; sem login e sem dados) para o healthcheck do Docker e de um monitor de disponibilidade externo (configurado no deploy, sem dependência no código), e páginas de erro 400, 403, 404 e 500 no design system. |
| RNF26 | **Integração contínua:** GitHub Actions (`.github/workflows/ci.yml`) a cada push e pull request: `ruff check .`, `makemigrations --check`, testes com cobertura mínima de 80% (`fail_under` no `.coveragerc`) em PostgreSQL, `check --deploy` com variáveis de produção, CSS compilado atualizado (RNF23), `.mo` atualizado e build da imagem Docker. Um merge na `main` só acontece com o CI verde. |
| RNF27 | **Backups:** `pg_dump` diário (cron no servidor) com retenção de 7 dias, guardado fora do servidor, e restauração testada uma vez por mês; os comandos de backup, restauração e do agendamento (inclusive o `send_review_requests`, RF70) ficam em `docs/deploy.md`. |
| RNF28 | **Limites de tentativas e cache:** os limites do RF63, RF80 e RF81 usam o framework de cache nativo do Django com `DatabaseCache` (tabela `finanpy_cache`, criada por `createcachetable`, que roda junto com o `migrate` ao subir o container), compartilhado entre os workers do `gunicorn` e funcional tanto no SQLite quanto no PostgreSQL; sem dependência nova (sem `django-axes`/`django-ratelimit`). A lógica fica em `core/ratelimit.py`. O IP do cliente é o `REMOTE_ADDR`, ou o último IP do `X-Forwarded-For` posto pelo Caddy somente quando `BEHIND_PROXY=True` (evita falsificação do cabeçalho). O bloqueio do login é feito num backend de autenticação próprio (`users.backends.EmailBackend`, subclasse do `ModelBackend`), para valer também no admin. |

---

## 8. Arquitetura técnica

### 8.1 Stack

| Camada | Tecnologia |
|---|---|
| Linguagem | Python 3.14 (mesma versão no `.venv` e na imagem Docker) |
| Framework | Django 6.x |
| Frontend | Django Template Language |
| Estilo | TailwindCSS v4, compilado pelo standalone CLI em `static/css/app.css` (RNF23); até a Sprint 20, via CDN `@tailwindcss/browser@4` |
| Fonte | Inter, servida de `static/fonts/` (até a Sprint 20, Google Fonts) |
| Banco de dados | SQLite no desenvolvimento; PostgreSQL 17 em produção (`psycopg[binary]`) |
| E-mail | `django.core.mail` com backend SMTP (console no desenvolvimento) |
| Servidor de produção | `gunicorn` atrás do Caddy (HTTPS automático); estáticos pelo `whitenoise` |
| CI | GitHub Actions |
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
│   ├── middleware.py   # UserPreferencesMiddleware (idioma e fuso do perfil) e TermsAcceptanceMiddleware (RF84)
│   ├── ratelimit.py    # limites de tentativas com o cache do Django (RNF28)
│   ├── settings.py
│   ├── urls.py
│   └── views.py        # HomeView, DashboardView, HealthView, termos, privacidade e robots.txt
├── profiles            # perfis de usuários
│   ├── forms.py
│   ├── models.py
│   ├── signals.py      # cria Profile ao criar User
│   ├── urls.py
│   └── views.py
├── reviews             # avaliações do Finanpy
│   ├── admin.py        # moderação (aprovar / rejeitar)
│   ├── eligibility.py  # regras de "apto a avaliar" (RF68–RF70)
│   ├── forms.py
│   ├── management
│   │   └── commands
│   │       └── send_review_requests.py   # e-mail de pedido (cron diário)
│   ├── models.py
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
├── users               # usuário customizado (login por e-mail), segurança e privacidade da conta
│   ├── backends.py     # EmailBackend com bloqueio por tentativas (RF80)
│   ├── emails.py       # e-mails de confirmação, boas-vindas, alertas de segurança e exclusão
│   ├── export.py       # ZIP com os CSV dos dados do usuário (RF85)
│   ├── forms.py
│   ├── managers.py
│   ├── models.py
│   ├── tokens.py       # tokens dos links de confirmação e de troca de e-mail (3 dias, uso único)
│   ├── urls.py
│   └── views.py
├── static
│   ├── src/app.css     # fonte do Tailwind: tokens e componentes (RNF23)
│   ├── css/app.css     # CSS compilado (versionado)
│   └── fonts/          # Inter (woff2)
├── templates
│   ├── base.html               # layout base (head, CSS, fontes)
│   ├── base_app.html           # layout autenticado (sidebar + topbar)
│   ├── 400.html, 403.html, 404.html, 500.html
│   ├── components
│   │   ├── _form_field.html
│   │   ├── _messages.html
│   │   ├── _navbar_public.html
│   │   ├── _sidebar.html
│   │   ├── _empty_state.html
│   │   ├── _pagination.html
│   │   ├── _email_verification_notice.html   # aviso "Confirme seu e-mail"
│   │   ├── _review_prompt.html               # card "Está gostando do Finanpy?"
│   │   ├── _footer_public.html               # rodapé público: termos, privacidade, contato
│   │   └── _rating_stars.html                # estrelas (somente leitura)
│   ├── emails
│   │   ├── base_email.html                   # layout dos e-mails (estilos inline)
│   │   ├── verify_email.txt / .html / _subject.txt
│   │   ├── welcome.txt / .html / _subject.txt
│   │   ├── review_request.txt / .html / _subject.txt
│   │   ├── password_reset.txt / .html / _subject.txt
│   │   ├── password_changed.txt / .html / _subject.txt
│   │   ├── email_change.txt / .html / _subject.txt      # link para o novo endereço
│   │   ├── email_changed.txt / .html / _subject.txt     # alerta ao endereço antigo
│   │   └── account_deleted.txt / .html / _subject.txt
│   ├── home.html
│   ├── dashboard.html
│   ├── legal/ ...              # terms.html, privacy.html, terms_accept.html
│   ├── users/ ...              # verify_email_invalid, password_reset_*, password_change, email_change, user_confirm_delete
│   ├── profiles/ ...
│   ├── accounts/ ...
│   ├── categories/ ...
│   ├── transactions/ ...
│   ├── transfers/ ...
│   └── reviews/ ...            # review_form.html, review_confirm_delete.html
├── locale
│   └── en_GB
│       └── LC_MESSAGES
│           ├── django.po   # traduções para inglês (versionado)
│           └── django.mo   # compilado (versionado, RNF19)
├── .github/workflows/ci.yml    # integração contínua (RNF26)
├── Caddyfile                   # proxy reverso com HTTPS (RNF20)
├── Dockerfile                  # imagem única: gunicorn (produção)
├── docker-compose.yml          # desenvolvimento opcional: runserver + SQLite
├── docker-compose.prod.yml     # produção: web (gunicorn) + db (PostgreSQL) + caddy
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
| `/verify-email/<uidb64>/<token>/` | `EmailVerifyView` (GET; sem login; confirma o e-mail e envia as boas-vindas, RF64–RF65) | `verify_email` |
| `/verify-email/resend/` | `EmailVerificationResendView` (POST; login; 1 envio a cada 2 minutos, volta para `next`) | `verify_email_resend` |
| `/password-reset/` | `PasswordResetView` nativo (formulário do e-mail; limites do RF81) | `password_reset` |
| `/password-reset/done/` | `PasswordResetDoneView` nativo (resposta sempre igual, RF76) | `password_reset_done` |
| `/reset/<uidb64>/<token>/` | `PasswordResetConfirmView` nativo (nova senha, RF77) | `password_reset_confirm` |
| `/reset/done/` | redireciona ao login com mensagem (RF77) | `password_reset_complete` |
| `/profile/password/` | `PasswordChangeView` nativo (login; volta ao perfil com mensagem, RF78) | `password_change` |
| `/profile/email/` | `EmailChangeView` (login; novo e-mail + senha atual, RF79) | `email_change` |
| `/profile/email/confirm/<token>/` | `EmailChangeConfirmView` (GET; sem login; confirma o novo endereço) | `email_change_confirm` |
| `/profile/email/cancel/` | `EmailChangeCancelView` (POST; login) | `email_change_cancel` |
| `/profile/export/` | `DataExportView` (POST; login; devolve o ZIP, RF85) | `data_export` |
| `/profile/delete/` | `UserDeleteView` (login; senha atual + confirmação, RF86) | `user_delete` |
| `/terms/` | `TermsView` (TemplateView, pública) | `terms` |
| `/privacy/` | `PrivacyView` (TemplateView, pública) | `privacy` |
| `/terms/accept/` | `TermsAcceptView` (login; aceite de nova versão dos termos, RF84) | `terms_accept` |
| `/robots.txt` | `TemplateView` com `content_type='text/plain'` (RNF20) | `robots_txt` |
| `/review/` | `ReviewView` (login; cria ou edita a própria avaliação, RF71–RF72) | `review` |
| `/review/delete/` | `ReviewDeleteView` (login; confirmação) | `review_delete` |
| `/review/prompt/` | `ReviewPromptUpdateView` (POST; `action` = `snooze` ou `dismiss`, volta para `next`, RF69) | `review_prompt_update` |
| `/health/` | `HealthView` (GET; sem login; 200/503 conforme o banco, RNF25) | `health` |
| `/<ADMIN_URL>/` | Django admin (padrão `admin/` no desenvolvimento; caminho próprio em produção, RNF21) | `admin:*` |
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
    USER ||--o| REVIEW : avalia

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
        boolean email_verified "padrão False"
        datetime email_verified_at "nulo até confirmar"
        datetime verification_sent_at "último envio do link, controla o reenvio"
        string pending_email "novo e-mail aguardando confirmação, vazio"
        datetime email_change_sent_at "último pedido de troca, controla o limite"
        string terms_version "versão dos termos aceita, vazio"
        datetime terms_accepted_at "data do aceite, nulo"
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
        date review_prompt_snoozed_until "card de avaliação adiado até, nulo"
        boolean review_prompt_dismissed "não perguntar mais, padrão False"
        datetime review_request_sent_at "e-mail de pedido enviado, nulo"
        datetime created_at
        datetime updated_at
    }

    REVIEW {
        int id PK
        int user_id FK "OneToOne, on_delete=CASCADE"
        int rating "1 a 5"
        string comment "10 a 500 caracteres"
        boolean allow_publish "autoriza exibir na home, padrão False"
        string status "pending | approved | rejected, padrão pending"
        datetime moderated_at "nulo até moderar"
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
- `User.email` só muda pela confirmação do link enviado a `pending_email` (RF79), que é limpo em seguida; a unicidade é conferida contra `email` de todos os usuários no pedido e na confirmação. O token do link inclui o `pending_email` e o hash da senha, então perde a validade se o pedido for trocado ou cancelado, ou se a senha mudar.
- `User.terms_version` vazio ou diferente de `settings.TERMS_VERSION` leva ao aceite dos termos (RF84); usuários anteriores ficam vazios pela migração.
- `User.email_verified` só passa de `False` para `True` pelo link (RF64) ou por uma redefinição de senha (RF77); é nessa transição, que acontece uma única vez, que o e-mail de boas-vindas é enviado (RF65). A migração marca os usuários existentes como confirmados (RF67).
- `Review` tem `CheckConstraint` `1 <= rating <= 5` e ordenação padrão `['-created_at']`; `user` é `OneToOneField` (uma avaliação por usuário). Salvar uma edição feita pelo usuário volta `status` para `pending` e limpa `moderated_at` (RF72). A home lê só `status=approved` e `allow_publish=True` (RF74).

### 8.5 Configuração de produção

Variáveis de ambiente lidas com `os.environ` em `core/settings.py` (sem python-dotenv; o Docker Compose lê o `.env`). Todas ficam documentadas no `.env.example`; os padrões valem para o desenvolvimento.

| Variável | Uso | Padrão (desenvolvimento) |
|---|---|---|
| `SECRET_KEY` | Chave secreta; com `DEBUG=False`, a chave de desenvolvimento é recusada (RNF21) | chave insegura de desenvolvimento |
| `DEBUG` | Liga o modo de desenvolvimento | `True` |
| `ALLOWED_HOSTS` | Hosts aceitos, separados por vírgula | `localhost,127.0.0.1` |
| `CSRF_TRUSTED_ORIGINS` | Origens HTTPS aceitas no CSRF (ex.: `https://finanpy.exemplo.com`) | vazio |
| `SITE_URL` | Endereço público, para links em e-mails enviados fora de uma requisição (RF70) | `http://localhost:8000` |
| `ADMIN_URL` | Caminho do admin | `admin/` |
| `SQLITE_PATH` | Caminho do SQLite (usado quando `POSTGRES_DB` está vazio) | `db.sqlite3` na raiz |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, `POSTGRES_PORT` | Conexão com o PostgreSQL (RNF22) | vazio (usa SQLite); porta `5432` |
| `EMAIL_BACKEND` | Backend de e-mail | `django.core.mail.backends.console.EmailBackend` |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` | Servidor SMTP (RNF24) | vazio; `587`; `True` |
| `DEFAULT_FROM_EMAIL` | Remetente dos e-mails | `Finanpy <nao-responda@localhost>` |
| `ADMINS` | Quem recebe os erros 500, no formato `Nome:email,Nome:email` | vazio |
| `LOG_LEVEL` | Nível dos logs em stdout | `INFO` |
| `WEB_CONCURRENCY` | Workers do `gunicorn` | `3` |
| `CONTACT_EMAIL` | E-mail de contato exibido na política de privacidade, no rodapé público e nos e-mails (RF83) | `contato@localhost` |
| `BEHIND_PROXY` | `True` quando há proxy reverso: o IP do cliente vem do `X-Forwarded-For` (RNF28) | `False` (`True` no `docker-compose.prod.yml`) |
| `DOMAIN` | Domínio do Caddy (certificado HTTPS) — usado só pelo `docker-compose.prod.yml` | — |

**Configurações fixas no `settings.py`** (não variam por ambiente): `PASSWORD_RESET_TIMEOUT = 3600` (RF76), `TERMS_VERSION` (data da versão vigente dos termos, ex.: `'2026-12-19'`, RF84), `CACHES` com `DatabaseCache` na tabela `finanpy_cache` (RNF28), `AUTHENTICATION_BACKENDS = ['users.backends.EmailBackend']` (RF80) e `LOGIN_URL`/`LOGIN_REDIRECT_URL` como hoje.

**Deploy (resumo; detalhes em `docs/deploy.md`):** servidor Linux com Docker; DNS do domínio apontando para ele; `.env` de produção (com `DEBUG=False`, `SECRET_KEY` nova, PostgreSQL, SMTP, `CONTACT_EMAIL` e `BEHIND_PROXY=True`); `docker compose -f docker-compose.prod.yml up -d --build`; `createsuperuser` para a moderação; cron diário para `send_review_requests` e para o backup (RNF27).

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

O `<style type="text/tailwindcss">` do `base.html` é a fonte da verdade (a partir da Sprint 20, o `static/src/app.css`, compilado em `static/css/app.css`, RNF23); a tabela resume. No Tailwind v4, `@apply` só aceita utilitários registrados: por isso as bases reaproveitadas (`btn`, `badge`, `nav-link`, `segmented-item`) são `@utility` e o resto fica em `@layer components`. O foco usa `outline-hidden` (e não `outline-none`, que no v4 remove o contorno também no alto contraste).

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
| Aviso de confirmação de e-mail (RF63) | `components/_email_verification_notice.html` | `notice-warning` no topo do conteúdo do `base_app.html`, acima das mensagens, com o e-mail do usuário e "Reenviar link" como botão `link` (form POST), para não disputar com o `btn-primary` da tela. Não é dispensável: some quando o e-mail é confirmado. |
| Card de avaliação (RF68) | `components/_review_prompt.html` | `card-accent` no dashboard, abaixo dos cards de resumo: título "Está gostando do Finanpy?", texto curto, "Avaliar" (`btn-secondary`, já que o dashboard tem o seu `btn-primary`), "Agora não" e "Não perguntar mais" (`btn-ghost`, forms POST). |
| Estrelas | `rating-stars` (`components/_rating_stars.html`) | Cinco ícones de estrela em linha: preenchidas em `text-ink`, vazias em `text-ink/20` (contraste nos dois modos; o `brand` não tem contraste sobre o claro). O grupo tem `role="img"` e `aria-label` "4 de 5 estrelas". |
| Entrada de nota (RF71) | `rating-input` | `fieldset` com `legend` "Nota" e cinco `radio` reais (navegáveis por teclado), cada um com rótulo visível de estrela e `sr-only` "1 estrela"... "5 estrelas"; as estrelas até a escolhida ficam preenchidas (`peer-checked` / `has-checked`, sem JavaScript); foco com `ring-focus`. |
| Rodapé público (RF83) | `components/_footer_public.html` | `border-t border-line`, `text-sm text-ink-2`: "© Finanpy", links `link` para Termos de uso, Política de privacidade e o `CONTACT_EMAIL` (`mailto:`). Em home, login, cadastro, recuperação de senha, termos e privacidade. |
| Segurança e privacidade (perfil, RF78–RF86) | `card` + utilitários | Card próprio abaixo das preferências, com `section-title` "Segurança e privacidade" e uma lista de linhas (rótulo + descrição curta em `text-ink-2` + ação à direita): "Alterar senha" e "Alterar e-mail" (`btn-ghost`), "Exportar meus dados" (`btn-ghost`, form POST), links para termos e privacidade. Troca de e-mail pendente em `notice-info` com "Cancelar troca" (`link`). Por último, separada por `border-t border-line`, a "Zona de perigo" com "Excluir minha conta" (`btn-ghost` com `text-danger-ink`; o `btn-danger` fica só na página de confirmação). O `btn-primary` do perfil continua sendo o "Salvar". |
| Páginas legais (RF83) | `legal/*.html` | Layout público, coluna de leitura `max-w-3xl`, `page-title`, "Última atualização" em `eyebrow`, seções com `section-title` e texto `text-ink-2 leading-relaxed space-y-4`, índice de âncoras no topo. Sem `btn-primary`. |
| Avaliações na home (RF75) | utilitários + `card` | Seção com `section-title`, nota média em destaque (`text-4xl font-black tabular-nums`) com `rating-stars` e "baseado em N avaliações"; grid `grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4 md:gap-6` de `card` com estrelas, comentário (`break-words`) e "Maria S. · dez. de 2026" em `text-ink-2`. Sem `btn-primary` novo. |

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
- **Formulários de conta** (recuperação, nova senha, troca de senha e de e-mail, aceite dos termos): `card` `max-w-md` centralizado, como o login, com um único `btn-primary` (Enviar link / Salvar nova senha / Alterar senha / Enviar confirmação / Aceitar e continuar) e "Voltar" em `btn-secondary` ou `link`. Mensagens de limite atingido (RF80–RF81) em `notice-warning` no topo do form.
- **Exclusão da conta** (RF86): mesmo padrão das confirmações de exclusão, com `notice-danger` listando o que será apagado, sugestão de exportar antes (`link`), campo de senha e `btn-danger` "Excluir minha conta definitivamente".
- **Páginas de erro** (400, 403, 404, 500): layout público (`base.html` com a navbar pública), `feature-icon`, título `page-title`, texto curto e um `btn-secondary` para a home (ou o dashboard, se logado). A 500 não depende de banco nem de contexto de usuário.

### 9.10 E-mails

- Clientes de e-mail não leem Tailwind nem variáveis CSS: os templates `templates/emails/*.html` usam **estilos inline** e tabelas para o layout, sempre no modo claro, com os valores dos tokens do claro (`canvas` `#ffffff`, `ink` `#0e0f0c`, `ink-2` `#454745`, botão em pílula `#9fe870` com texto `#163300`).
- Estrutura comum (`base_email.html`): logo (quadrado verde com "F" e "Finanpy", em HTML, sem imagem externa), título, texto, um único botão de ação, link em texto puro abaixo do botão (para clientes que bloqueiam botões) e rodapé com o motivo do e-mail.
- Todo e-mail HTML tem a versão `.txt` equivalente. Assunto, textos e botões são traduzidos e renderizados com `translation.override(profile.language)`.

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

**US24** — Como usuário recém-cadastrado, quero confirmar meu e-mail para provar que ele é meu e não perder comunicações do Finanpy.
- [X] Ao me cadastrar, recebo um e-mail com o link de confirmação, no meu idioma, e continuo indo direto ao dashboard.
- [X] Enquanto não confirmo, vejo o aviso "Confirme seu e-mail" em todas as páginas, com "Reenviar link".
- [X] Reenviar mais de uma vez em 2 minutos mostra quanto tempo falta.
- [X] Ao abrir o link (mesmo em outro dispositivo, sem estar logado), meu e-mail é confirmado e o aviso some.
- [X] Um link expirado (mais de 3 dias), inválido ou já usado mostra uma página explicando e oferece um novo link.
- [X] Se o envio falhar, meu cadastro é concluído mesmo assim e vejo como reenviar.

**US25** — Como usuário que confirmou o e-mail, quero receber boas-vindas com os primeiros passos.
- [X] Logo após confirmar, recebo um único e-mail de boas-vindas com meu primeiro nome, os três primeiros passos e um link para o dashboard.
- [X] O e-mail chega no idioma do meu perfil, em HTML e em texto puro.
- [X] Usuários antigos não recebem esse e-mail.

**US31** — Como usuário que esqueceu a senha, quero criar uma nova pelo meu e-mail.
- [X] No login, "Esqueci minha senha" pede meu e-mail e mostra sempre a mesma resposta, exista a conta ou não.
- [X] Recebo um link no meu idioma que vale 1 hora e funciona uma vez.
- [X] Defino a nova senha (com as regras de senha forte) e entro com ela; as sessões em outros dispositivos são encerradas.
- [X] Recebo um alerta de que a senha foi alterada.
- [X] Um link vencido ou usado me explica o motivo e oferece pedir outro.

**US32** — Como usuário, quero trocar minha senha e meu e-mail com segurança.
- [X] Em "Segurança e privacidade", altero a senha informando a atual; continuo logado neste dispositivo e saio dos outros.
- [X] Altero o e-mail informando o novo e minha senha; o novo só vale depois que confirmo pelo link enviado a ele.
- [X] Enquanto não confirmo, entro com o e-mail antigo e posso cancelar a troca.
- [X] O endereço antigo recebe um alerta quando o e-mail muda; um e-mail já usado por outra conta é recusado.

**US33** — Como usuário, quero que ninguém consiga adivinhar minha senha por tentativa e erro.
- [X] Depois de 5 senhas erradas para o meu e-mail em 15 minutos, o login fica bloqueado por 15 minutos, inclusive no admin.
- [X] A mensagem de bloqueio não revela se o e-mail tem conta e sugere "Esqueci minha senha".
- [X] Pedidos repetidos de recuperação de senha ou de cadastro do mesmo lugar são limitados.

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

### Épico 7 — Avaliações

**US26** — Como usuário que já usa o Finanpy há algum tempo, quero ser convidado a avaliá-lo sem ser incomodado.
- [X] Depois de 7 dias de cadastro e 5 transações, com o e-mail confirmado e o tutorial encerrado, vejo no dashboard o card "Está gostando do Finanpy?".
- [X] "Agora não" esconde o card por 30 dias; "Não perguntar mais" o esconde para sempre e impede o e-mail de pedido.
- [X] Se eu não avaliar em 14 dias, recebo um único e-mail de pedido, no meu idioma, com link para o formulário.
- [X] O card não aparece durante o tutorial nem depois que eu avalio.

**US27** — Como usuário, quero dar uma nota e um comentário e decidir se eles aparecem no site.
- [X] Escolho de 1 a 5 estrelas (também pelo teclado) e escrevo um comentário de 10 a 500 caracteres.
- [X] Só autorizando explicitamente minha avaliação aparece na home, com meu primeiro nome e a inicial do sobrenome.
- [X] Vejo, edito e excluo minha avaliação; ao editar, ela volta para análise.
- [X] Sem o e-mail confirmado, sou orientado a confirmá-lo antes de avaliar.

**US28** — Como administrador, quero moderar as avaliações antes que apareçam no site.
- [X] No admin, filtro por situação, nota e autorização e aprovo ou rejeito em lote.
- [X] Só avaliações aprovadas e autorizadas aparecem na home; rejeitadas nunca aparecem.

**US29** — Como visitante, quero ver o que outros usuários acham do Finanpy antes de me cadastrar.
- [X] Na home, vejo a nota média, a quantidade de avaliações e até 6 avaliações recentes.
- [X] A seção só aparece quando há pelo menos 3 avaliações publicáveis.
- [ ] A seção funciona nos modos claro e escuro, nos dois idiomas e no celular, e as estrelas são lidas por leitores de tela. (Pendente da validação visual 19.8.1.)

### Épico 8 — Privacidade e LGPD

**US34** — Como visitante, quero saber o que o Finanpy faz com meus dados antes de me cadastrar.
- [X] Os Termos de uso e a Política de privacidade estão no rodapé público, nos dois idiomas, com a data da última atualização.
- [X] No cadastro, só consigo criar a conta marcando o aceite dos termos.
- [X] Quando os termos mudam, no próximo acesso vejo o resumo da mudança e aceito antes de continuar.

**US35** — Como usuário, quero levar meus dados comigo.
- [X] "Exportar meus dados" baixa um ZIP com CSV de perfil, contas, categorias, transações, transferências e avaliação.
- [X] Os CSV abrem corretamente no Excel e contêm só os meus dados.

**US36** — Como usuário, quero excluir minha conta e todos os meus dados.
- [X] A página de exclusão lista tudo o que será apagado, avisa que é irreversível e sugere exportar antes.
- [X] Confirmo com minha senha; sou deslogado, vejo "Sua conta foi excluída." e recebo um e-mail de confirmação.
- [X] Depois disso, não consigo mais entrar com aquele e-mail e nada meu aparece no sistema (nem a avaliação na home, quando ela existir).

### Épico 9 — Operação em produção

**US30** — Como responsável pelo Finanpy, quero colocá-lo em produção com segurança e sem perder dados.
- [ ] `docker compose -f docker-compose.prod.yml up -d --build` sobe web (`gunicorn`), PostgreSQL e Caddy com HTTPS. (Serviços validados com `compose config`; subida completa pendente do deploy real.)
- [X] Com `DEBUG=False`, `check --deploy` não tem avisos, HTTP redireciona para HTTPS e a `SECRET_KEY` de desenvolvimento é recusada.
- [X] O CSS é compilado e servido pelo próprio sistema, sem CDN; a fonte também.
- [X] `/health/` responde 200 e o container é marcado como saudável; erros 500 chegam por e-mail aos administradores.
- [X] O CI roda lint, migrations, testes com cobertura em PostgreSQL e `check --deploy` a cada push e pull request.
- [X] O backup diário existe e uma restauração foi testada seguindo o `docs/deploy.md`. (pg_dump custom de 53 KB restaurado em projeto compose separado (`finanpy-restore`); schema (85 tabelas) e contagens conferidos contra o original.)
- [ ] Os limites de tentativas funcionam com vários workers do gunicorn e atrás do Caddy (IP real do cliente).

---

## 11. Métricas de sucesso

### 11.1 KPIs de produto

| KPI | Meta |
|---|---|
| Taxa de conversão visitante → cadastro | ≥ 15% |
| Taxa de ativação (usuário cria 1 conta + 1 transação em até 24h) | ≥ 60% |
| Tempo médio para registrar uma transação | ≤ 30 segundos |
| Telas seguindo 100% do design system | 100% |
| Usuários que confirmam o e-mail em até 7 dias | ≥ 70% |
| Usuários aptos que respondem à solicitação de avaliação (card ou e-mail) | ≥ 15% |
| Nota média das avaliações aprovadas | ≥ 4,5 |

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
| Cobertura de testes (sprint de testes) | ≥ 80% (barrada no CI, RNF26) |
| Disponibilidade mensal em produção (`/health/`) | ≥ 99,5% |
| Avisos do `check --deploy` | 0 |
| Restauração de backup testada | 1 vez por mês |
| E-mails de confirmação com falha de envio | ≤ 1% |

---

## 12. Riscos e mitigações

| # | Risco | Impacto | Mitigação |
|---|---|---|---|
| R1 | Trocar o model de usuário após a primeira migration | Alto | Criar `users.User` e definir `AUTH_USER_MODEL` **antes** do primeiro `migrate`. |
| R2 | Usuário acessar dados de outro usuário | Alto | Sobrescrever `get_queryset()` em todas as views filtrando por `request.user`; mixin `UserQuerySetMixin`. |
| R3 | Erros de arredondamento em valores | Médio | Usar `DecimalField` e `Sum` do ORM; nunca `float`. |
| R4 | Tailwind via CDN não é otimizado para produção | Médio | Resolvido na Sprint 20: CSS compilado pelo Tailwind standalone CLI e versionado (RNF23); o CI barra CSS desatualizado. |
| R5 | Inconsistência visual entre telas | Médio | Componentes centralizados em `base.html` e partials; revisão visual ao fim de cada sprint. |
| R6 | Saldo incorreto por dados duplicados | Médio | Saldo calculado dinamicamente (sem campo persistido). |
| R7 | Exclusão acidental de dados | Médio | Páginas de confirmação; `RESTRICT` em categorias. |
| R8 | Limitação de concorrência do SQLite | Baixo | Resolvido em produção com PostgreSQL (RNF22); SQLite fica no desenvolvimento. O CI roda os testes em PostgreSQL para pegar diferenças entre os bancos. |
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
| R21 | E-mails caem no spam ou não chegam | Alto | SMTP de um provedor transacional com SPF, DKIM e DMARC configurados no domínio (`docs/deploy.md`); versão em texto puro; "Reenviar link" (RF63); falhas no log (RF66). |
| R22 | Falha do SMTP derruba o cadastro | Médio | Envio dentro de `try/except`: o cadastro é concluído e o usuário vê como reenviar (RF66); teste com backend que lança erro. |
| R23 | Abuso do reenvio de confirmação (spam para um endereço) | Médio | Um reenvio a cada 2 minutos por usuário (`verification_sent_at`), só para usuário logado e só para o próprio e-mail (RF63). |
| R24 | Avaliações falsas, ofensivas ou com dados pessoais na home | Médio | Moderação obrigatória no admin (RF73); só usuários com e-mail confirmado e uso real avaliam (RF68); comentário escapado pelo autoescape do Django. |
| R25 | Publicar o nome do usuário sem consentimento (LGPD) | Alto | Autorização explícita, desmarcada por padrão (RF71); nome reduzido ("Maria S."); excluir a avaliação ou o usuário a tira da home na hora (RF72, RF74). |
| R26 | Pedido de avaliação vira incômodo | Baixo | Só para quem usa de verdade; "Agora não" (30 dias), "Não perguntar mais" e um único e-mail na vida (RF69–RF70). |
| R27 | Configuração insegura ou segredo vazado em produção | Alto | `check --deploy` sem avisos no CI; `SECRET_KEY` de desenvolvimento recusada; segredos só no `.env` do servidor (nunca versionado); admin em URL própria (RNF21). |
| R28 | Perda de dados no servidor | Alto | Volume do PostgreSQL, `pg_dump` diário fora do servidor e restauração testada mensalmente (RNF27). |
| R29 | CSP bloqueia os scripts inline (sidebar, tutorial) | Médio | Nonce nos `<script>` e `<style>` inline (RNF21); teste que confere o nonce nas páginas e validação manual do tutorial e da sidebar em produção. |
| R30 | Migração de dados do SQLite para o PostgreSQL com perdas | Médio | `dumpdata`/`loaddata` com conferência de contagens e saldos por usuário antes de abrir o sistema (`docs/deploy.md`). |
| R31 | Descobrir quem tem conta pelo cadastro, login ou recuperação de senha (enumeração) | Médio | Respostas iguais na recuperação (RF76) e no bloqueio (RF80); o cadastro continua dizendo que o e-mail já existe (RF05), mas é limitado por IP (RF81). |
| R32 | Ataque de força bruta ou de credenciais vazadas no login | Alto | Bloqueio por e-mail e por IP, inclusive no admin (RF80); validadores de senha nativos (RNF14); alertas de troca de senha (RF82). |
| R33 | Termos e política de privacidade incompletos ou em desacordo com a LGPD | Alto | Conteúdo mínimo definido no RF83; revisão do texto pelo responsável pelo Finanpy (idealmente com apoio jurídico) antes do lançamento; versão controlada com novo aceite (RF84). |
| R34 | Exclusão de conta por engano ou por quem pegou o celular desbloqueado | Médio | Senha atual obrigatória, aviso de irreversibilidade e sugestão de exportar antes (RF86); e-mail de confirmação da exclusão. |
| R35 | Sequestro da conta pela troca de e-mail | Alto | Troca exige a senha atual e confirmação no novo endereço; o antigo é avisado e o token cai se a senha mudar (RF79, RF82). |
| R36 | Limites de tentativas ineficazes com vários workers ou falsificáveis pelo cabeçalho | Médio | Cache compartilhado em banco (`DatabaseCache`) e `X-Forwarded-For` só com `BEHIND_PROXY=True` (RNF28); teste de bloqueio com o cabeçalho forjado. |
| R37 | Dados excluídos continuam nos backups | Baixo | Retenção de 7 dias informada na política de privacidade (RF83); depois disso, somem dos backups. |

### 12.1 Backlog futuro — multimoeda e idioma

A moeda por conta (RF34–RF37) é a etapa 1 de um plano maior. As etapas 2 e 3 já estão detalhadas neste PRD; a etapa 4 **não faz parte do escopo atual** e só entra após serem detalhadas aqui:

| Etapa | Entrega |
|---|---|
| 2 | **Detalhada:** idioma da interface e fuso horário no perfil (RF38–RF43, RNF19, US16–US17; Sprint 12 no `TASKS.md`). Decisão: o português continua sendo o idioma de origem dos textos, e o inglês é uma tradução. |
| 3 | **Detalhada:** conta principal e transferências entre contas, inclusive entre moedas (valor enviado e valor recebido), sem contar como entrada ou saída (RF44–RF48, US18–US19; Sprint 13 no `TASKS.md`). |
| 4 | Moeda principal no perfil, cotações de câmbio por data e consolidado convertido ("≈ € 3.190,45"), sempre como informação secundária. |

### 12.2 Backlog futuro — conta e e-mail

Ideias que **não fazem parte do escopo atual** e só entram após serem detalhadas aqui (recuperação e troca de senha, troca de e-mail e limite de tentativas já entraram na versão 1.1, RF76–RF82):

- Autenticação em dois fatores (TOTP), ao menos para a equipe do admin (exigiria dependência nova).
- Login com Google ou Apple.
- "Lembrar de mim" e lista de sessões ativas com "Sair de todos os dispositivos".
- Alerta por e-mail de login em dispositivo novo.
- Fila para o envio de e-mails (hoje síncrono, RNF24), se o volume crescer.
- Exclusão automática de contas nunca confirmadas após um prazo.

---
