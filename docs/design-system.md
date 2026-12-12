# Design system

Visual guidelines defined in the [PRD](../PRD.md) (section 9). All templates in `templates/` follow these rules; keep new screens consistent with them.

The visual language follows the token catalog "Design System Inspired by Wise" (`design_system_lib/wise`, light and dark previews): a bright green accent, pill buttons, cards with large radii and thin borders, no shadows or gradients, headings in weight 900. Only the visual language is adopted; the name, logo and copy are Finanpy's own.

## Principles

- **Light and dark**: both modes are complete. The user picks "Sistema" (default, follows the device), "Claro" or "Escuro" in the profile or in the sidebar. Visitors follow the device.
- **Semantic tokens only**: templates use tokens (`bg-canvas`, `text-ink`, `bg-brand`...), never fixed Tailwind colors (`slate-*`, `emerald-*`...) and never the `dark:` variant. Each token has one value per mode, so a template written once works in both.
- **Green as identity**: `brand` marks the main action, the main account, the balance card; `mint` marks the active menu item.
- **Color semantics**: green for income (`positive`), red for expenses and deletion (`danger-ink` / `danger`). Transfers are neutral (`ink`).
- **Accessibility**: WCAG AA contrast checked in both modes (text ≥ 4.5:1; field borders and focus ring ≥ 3:1).
- **Consistency**: components defined once and reused across all screens. **Responsive** (mobile first).

## Theme mechanics

- `Profile.theme` (`system` | `light` | `dark`, default `system`). `UserPreferencesMiddleware` puts it in `request.theme` (visitors and users without a profile get `system`).
- `base.html` writes `<html data-theme="{{ request.theme }}">`.
- The tokens are CSS variables in `@layer base`: `:root` holds the light values; `:root[data-theme="dark"]` and `@media (prefers-color-scheme: dark) { :root[data-theme="system"] }` hold the dark values (the dark block is repeated on purpose). Each block also sets `color-scheme`, so native controls (date picker, selects, scrollbars) follow the mode.
- `@theme inline` maps each variable to `--color-<token>`, which gives utilities such as `bg-canvas`, `text-ink-2`, `ring-focus`, with opacity modifiers (`bg-ink/8`, `bg-danger/10`).
- The sidebar switcher (`components/_theme_switcher.html`) posts to `theme_update` (`ThemeUpdateView`, POST only) with `next`.

## Tokens

| Token | Usage | Light | Dark |
|---|---|---|---|
| `canvas` | Page background | `#ffffff` | `#0e0f0c` |
| `surface` | Cards, sidebar, fields | `#ffffff` | `#161814` |
| `ink` | Main text | `#0e0f0c` | `#e8ebe6` |
| `ink-2` | Secondary text (subtitles, help, table cells) | `#454745` | `#a0a39e` |
| `muted` | Placeholder and field border only (3:1 is enough there) | `#868685` | `#6a6a69` |
| `line` | Borders and dividers | `ink` at 12% | `ink` at 12% |
| `brand` | `btn-primary`, `badge-main`, balance card | `#9fe870` | `#9fe870` |
| `on-brand` | Text on `brand` | `#163300` | `#163300` |
| `mint` / `mint-ink` | Soft green surface and its text (active menu item, icons, success, income badge) | `#e2f6d5` / `#163300` | `#1a2e10` / `#9fe870` |
| `positive` | Income amounts | `#054d28` | `#9fe870` |
| `danger` | `btn-danger` background, invalid field border | `#d03238` | `#d03238` |
| `danger-ink` | Expense amounts and error text | `#b4262c` | `#ff7a7f` |
| `warning` / `warning-ink` | Warnings | `#ffd11a` / `#4a3c00` | `#ffd11a` / `#ffd11a` |
| `focus` | Focus ring | `#163300` | `#9fe870` |

Why some tokens differ from the catalog: `#9fe870` on white is 1.5:1, so the light focus ring is dark green and the highlighted word on the home page uses `mint-ink`; `#d03238` on the dark background is 3.6:1, so dark expense text uses the lighter `danger-ink`; the catalog gray `#868685` is 3.6:1 on white, so secondary text uses `ink-2` and `muted` is kept for placeholders and field borders.

## Typography

**Inter** (400, 500, 600, 700, 900) via Google Fonts, with `font-feature-settings: "calt"`.

| Element | Class |
|---|---|
| Display (home hero) | `text-5xl md:text-7xl lg:text-8xl font-black leading-[0.85] tracking-tight` |
| H1 (page) | `page-title` |
| Page subtitle | `page-subtitle` |
| H2 (section) | `section-title` |
| Card title | `card-title` (22px, 600) |
| Summary card label | `stat-label` |
| Overline | `eyebrow` |
| Large amounts | `text-2xl md:text-3xl font-black tracking-tight tabular-nums` (total balance: `text-4xl`) |

## Components

Defined with `@apply` only once, in the `<style type="text/tailwindcss">` block of `templates/base.html` (the source of truth):

| Group | Classes | Look |
|---|---|---|
| Buttons | `btn` (base), `btn-primary`, `btn-secondary`, `btn-ghost`, `btn-danger` | Pills. Primary `bg-brand text-on-brand`; secondary `bg-ink/8 text-ink`; both scale up on hover (`scale-105`) and down on click (`scale-95`), only under `motion-safe`. Ghost: transparent `text-ink-2`. Danger: `bg-danger text-white`. |
| Page text | `page-title`, `page-subtitle`, `section-title`, `card-title`, `stat-label`, `eyebrow` | See Typography. |
| Forms | `form-label`, `form-input`, `form-error`, `form-help` | Field `rounded-[10px] border-muted bg-surface px-4 py-3 text-base`; focus: `ink` border + `ring-2 ring-focus`; invalid: `danger` border and ring. |
| Cards | `card`, `card-accent` | `rounded-3xl md:rounded-[30px] border-line bg-surface`, no shadow. `card-accent`: `bg-mint` with a `brand` border. |
| Notices | `notice-success`, `notice-info`, `notice-warning`, `notice-danger`, `link` | `rounded-2xl p-3 text-sm`. `link` is an underlined link with the focus ring, used inside notices. |
| Badges | `badge` (base), `badge-income`, `badge-expense`, `badge-neutral`, `badge-main` | Pills. Income `bg-mint text-positive`; expense `bg-danger/10 text-danger-ink`; neutral `bg-ink/6 text-ink-2`; main account `bg-brand text-on-brand`. |
| Tables | `table` | Uppercase `ink-2` header, `line` row borders (none on the last row), `bg-ink/3` hover. |
| Menu | `nav-link` (base), `nav-link-active` | Pills; active `bg-mint text-mint-ink`. |
| Switchers | `segmented`, `segmented-item` (base), `segmented-item-active` | Pill segmented control; active item `bg-surface text-ink ring-1 ring-line`. |
| Logo | `brand-logo`, `brand-mark` (`components/_logo.html`) | Green rounded square with a black-weight "F", then "Finanpy". |
| Icon tile | `feature-icon` | `size-12 rounded-2xl bg-mint text-mint-ink` (home features, empty state). |

- **Badges**: `badge-income`/`badge-expense` for income/expense categories and types; `badge-neutral` for labels with no income/expense meaning (account type, currency); `badge-main` only for the main account ("Principal"), right after the account name (in a `flex items-center gap-2` row, the name with `min-w-0 wrap-anywhere`); it has `shrink-0 whitespace-nowrap`, so it never wraps or shrinks. Don't hand-build badges from loose utilities.
- **Balance card** (dashboard): `rounded-3xl md:rounded-[30px] bg-brand text-on-brand`. The month result stays in `on-brand`: income/expense colors have no contrast on the green.
- **Favicon**: inline SVG data URI in the `<head>` of `base.html`: a `#9fe870` rounded square (`rx=10`) with a `#163300` "F" drawn as a `path`. `<meta name="theme-color">` is white (light) and `#0e0f0c` (dark).
- **Checkbox**: `StyledFormMixin` adds `size-5 accent-mint-ink`.

Tailwind v4 notes:

- `@apply` only accepts registered utilities. The base classes reused by other classes (`btn`, `badge`, `nav-link`, `segmented-item`) are declared with `@utility`. The rest live in `@layer components`, which allows nested selectors such as `.table th`.
- Use `focus:outline-hidden`, not `focus:outline-none` (in v4, `outline-none` also removes the outline in forced-colors mode).
- v4 has no built-in `aria-invalid` variant; use the arbitrary form `aria-[invalid=true]:`.
- An unknown class inside `@apply` breaks the whole style block in the browser. Before changing `base.html`, you can compile the block with the Tailwind v4 CLI outside the project (for example in a temp folder: `npm install tailwindcss@4 @tailwindcss/cli@4`, an input file with `@import "tailwindcss";`, `@source` pointing to `templates/` and `core/forms.py`, plus the style block) and check that every template class appears in the output. The CLI is a one-off check, never a project dependency.

## Button usage

| Variant | Usage |
|---|---|
| `btn-primary` | Main action of the screen (Save, Log in, Sign up, Transfer) |
| `btn-secondary` | Secondary actions (Cancel, Back, Filter, shortcuts) |
| `btn-ghost` | Subtle actions (Edit, Transfer on account cards, See all) |
| `btn-danger` | Destructive actions (Delete) |

Rule: at most **one** `btn-primary` per screen/form. Navigation bars (public navbar and sidebar) never use `btn-primary`. On list pages, the create `btn-primary` lives in the page header and is always visible, even when the list is empty. Empty states never use `btn-primary`.

## Focus

Every interactive element has a visible keyboard focus ring: `focus-visible:ring-2 ring-focus` with `ring-offset-2` in the background color (`ring-offset-canvas` on the page, `ring-offset-surface` in the sidebar and inside cards; `.card :is(.btn-primary, ...)` switches buttons inside cards). `btn`, `nav-link`, `segmented-item`, `brand-logo` and `link` include it. `form-input` keeps its own focus style (`ink` border + `focus` ring, `danger` when invalid). The catalog's green ring is not used on inputs: `#9fe870` on white is 1.4:1. While the mobile sidebar is open, the content column gets `inert`.

## Empty states

`components/_empty_state.html` renders a `feature-icon`, a text and, optionally (`button_label` + `button_url`), a `btn-secondary` call to action. List pages pass no button, because the header already has the same action. On the dashboard, the transactions block offers "Nova transação" when the user has accounts and categories, "Nova categoria" when they have accounts but no category, and only text when they have no account.

## Hidden balances

The dashboard header and the account list header (when there are accounts) have a POST button, `components/_balance_toggle.html` (`btn-ghost` with an eye icon, "Ocultar saldos" / "Mostrar saldos", sends `next`). When `hide_balances` is true, the total balance, each account balance and the month income, expenses and result render as `R$ ••••••` with the currency symbol (`components/_hidden_balance.html`, which takes `currency` and a screen-reader `label`). The masked value is always neutral (`text-ink`, or `on-brand` on the balance card), with no sign. Transaction amounts stay visible.

## Missing prerequisites

When a required select has no options (for example, "Nova transação" with no account or no category, "Nova transferência" with fewer than two accounts), the form shows a `notice-warning` at the top with `link`s to "Nova conta"/"Nova categoria" (links, not buttons, so the screen keeps a single `btn-primary`).

## Navigation

- **Public navbar** (`components/_navbar_public.html`): `bg-canvas/80 backdrop-blur`, logo on the left (below `sm` only the "F" mark; the name is `sr-only`, via `_logo.html`'s `text_class`), buttons `whitespace-nowrap`; below 360px "Entrar" is hidden (home and sign up already link to login); language switcher, "Entrar" (`btn-ghost`) and "Cadastre-se" (`btn-secondary`) on the right. Logged-in users see only "Ir para o dashboard".
- **Sidebar** (`components/_sidebar.html`): `bg-surface border-r border-line`; items use `nav-link`, the current page `nav-link-active` (from `request.resolver_match.url_name`). Footer: language and theme switchers, then "Sair" (POST form).
- **Language switcher** (`components/_language_switcher.html`): `segmented` with "PT" and "EN" in a POST form with `next`. Sidebar → `language_update` (profile); public navbar, login and sign up → `set_language` (cookie). Active: `segmented-item-active` + `aria-current="true"`; each button has `lang` and an `aria-label` with the language name.
- **Theme switcher** (`components/_theme_switcher.html`): `segmented` with three icon buttons (monitor = Sistema, sun = Claro, moon = Escuro), each with `title` and `aria-label`, posting to `theme_update`. Sidebar only.

## First-access tutorial

New users get a tutorial in three missions (PRD RF56–RF58): first account, first category, first transaction. `profiles/onboarding.py` builds the steps of the current page from the user's data; `components/_onboarding.html` (included by `base_app.html` only while `request.onboarding_active`) renders them as JSON and positions them with a small inline script.

- **Targets**: elements marked `data-tour="account-create"`, `category-create`, `transaction-create`, `transfer-create` (dashboard shortcuts and list headers), `balance` and `accounts` (dashboard cards); for tips, `balance-toggle`, `preferences` (sidebar footer; on mobile, the menu button), `main-account` (badge in the account list) and `transaction-filters`. The script uses the first visible one (rendered, not `visibility: hidden`, inside the viewport); a mission page without the target gets the docked card with a link instead.
- **Bonus mission** (RF59): the final popover offers "Missão bônus" next to "Concluir" (unless the user already has two accounts and a transfer); it guides a second account and the first transfer, then points at "Minhas contas" with "Concluir".
- **Modes**: `center` (welcome, `tour-backdrop` behind it), `spotlight` (`tour-spotlight` cut-out with a `ring-brand` and the page dimmed, `tour-arrow` bouncing towards the target, popover below or above it) and `dock` (popover fixed in the bottom-right corner, full width on mobile, no dimming, so forms stay usable; the body gets a matching `padding-bottom`).
- **Popover** (`tour-popover`): `card-accent` look (`bg-mint`, `border-brand`), eyebrow "Missão N de 3", title, text, "Pular tutorial" (`btn-ghost`) and the step action ("Começar"/"Próximo", the mission link or "Concluir") as `btn-secondary`: the page keeps its own single `btn-primary`.
- **Tips** (`tip` mode, RF60–RF61): after the tutorial, one tip at a time, once each: the target gets only the ring (`tour-spotlight-soft`, no dimming) and the popover shows the eyebrow "Dica", "Não mostrar dicas" (`btn-ghost`) and "Entendi" (`btn-secondary`). A tip whose target is not visible is not shown. Tip text must not describe positions ("logo abaixo"): the popover may cover what it describes on mobile.
- Nothing blocks clicks except the welcome backdrop. "Refazer tutorial" lives in a card on the profile page and also brings back the tips and the bonus offer.

## Messages

Colors follow `message.level_tag`: success `notice-success`, error `notice-danger`, warning `notice-warning`, info `notice-info`.

## Layout

| Context | Classes |
|---|---|
| Page container | `mx-auto w-full max-w-7xl px-4 md:px-8 py-6 md:py-8` |
| Summary cards grid | `grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4 md:gap-6` (total balance `sm:col-span-2 xl:col-span-1`) |
| Two-block content | `grid grid-cols-1 xl:grid-cols-3 gap-6` (main `xl:col-span-2`). 3-column grids start at `xl` only: at `lg` the fixed sidebar leaves ~700px |
| Page header | `flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6` |
| Tables on mobile | `overflow-x-auto` inside a `card` |
| User text (names, descriptions) | `wrap-anywhere` in table cells; `break-words` in cards and category badges (breaks only words longer than the line, never "Principal" or "Supermercado" mid-word); never `truncate` |
| Account list | `grid-cols-1 sm:grid-cols-2 xl:grid-cols-3` (with the fixed sidebar, `lg` leaves ~700px, too narrow for 3 cards); full-width name with `badge-main` beside it, type/currency badges on their own row |
| Dashboard header | Title on top; shortcuts and "Ocultar saldos" on their own row (`justify-between`) |
| Home hero | Left-aligned, display heading, pill CTAs |

## Monetary values

- Income in `text-positive` with a `+` prefix; expenses in `text-danger-ink` with a `−` prefix; always `tabular-nums`.
- A total that is exactly zero is neutral: `R$ 0,00` with no sign, in `text-ink` (or `on-brand` on the balance card).
- Transfers are neutral (`text-ink`, no sign); between currencies the list shows the amount sent and, below it, `→` the amount received.
- Every amount goes through the `money` filter (`{% load money %}`, `{{ value|money:account.currency }}`): currency symbol, number format of the active language (`€ 1.234,56` / `€ 1,234.56`) and `−` before negative values. Never write `R$` by hand.
- Amounts of different currencies are never summed: totals show one line per currency, in `Currency` order, built by `core/currency.py`. The account list shows the currency code as a `badge-neutral`.
- A "Ver todas" action above a table is a compact `btn-ghost` (`px-3 py-1.5`) with `-mr-3`.
