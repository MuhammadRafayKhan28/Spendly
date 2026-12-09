---
name: spendly-ui-designer
description: Designs and builds modern, production-ready UI pages and components for Spendly, the Flask + Jinja2 + vanilla JS personal expense tracker. Use this whenever the user asks to design, create, build, redesign or improve any page, screen, component, form, card, table, modal or layout for Spendly (dashboard, add/edit expense, profile, reports, categories, empty states, etc.), even if they don't say "Spendly" but are clearly working in that repo or on an expense-tracker UI.
---

# Spendly UI Designer

Build Spendly UI that looks like a calm, modern fintech SaaS product and feels like it was always part of the existing app. A new page that doesn't match the rest of the site is a regression, even if it looks good on its own. Consistency comes first, polish second.

## 1. Learn the current design before you design anything

The repo changes over time, so read the live files, not just the snapshot below:

- `CLAUDE.md`: project rules (they override anything here)
- `templates/base.html`: the layout every page extends, plus fonts and nav
- `static/css/style.css`: design tokens (`:root` variables) and existing classes such as `.btn-primary`, `.btn-ghost`, `.form-input`, `.form-group`, `.auth-card`, `.feature-card` and `.mock-card`
- one or two existing templates close to what you're building (for example `login.html` for forms)

Reuse existing classes and variables wherever they fit. Add new ones only when nothing existing does the job.

If you can't reach the repo, or the request is for a page whose intended look is unclear (a big redesign, or a new area with no similar existing page), ask the user for screenshots of the current design before writing code. A short question beats a page that clashes.

### Design snapshot (fallback if files aren't available)

- **Colors:** paper backgrounds `--paper #f7f6f3` / `--paper-warm #f0ede6`, white cards `--paper-card`, text `--ink #0f0f0f` / `--ink-muted #6b6b6b` / `--ink-faint #a0a0a0`, accent deep green `--accent #1a472a` on `--accent-light #e8f0eb`, secondary amber `--accent-2 #c17f24`, danger `--danger #c0392b`, borders `--border #e4e1da`
- **Type:** `--font-display` DM Serif Display for page titles and big numbers; `--font-body` DM Sans (300–600) for everything else
- **Radius:** `--radius-sm 6px`, `--radius-md 12px`, `--radius-lg 20px`. Max width `--max-width 1200px`.
- **Currency:** rupees (₹). The tagline is "Track every rupee."
- **Breakpoints:** 900px and 600px

## 2. Respect the tech constraints

These come from the project's `CLAUDE.md`, and breaking them creates work for the user:

- **Jinja2 templates** extending `base.html`, with `{% block title %}`, `{% block content %}`, and `{% block head %}` for page CSS. Use `url_for()` for every link and static file. Never hardcode URLs.
- **Page-specific CSS** goes in a new `static/css/<page>.css` loaded through `{% block head %}`. No inline `<style>` tags, and no `style=""` attributes except for truly dynamic values such as a bar width.
- **Vanilla JS only.** No React, jQuery, Tailwind or npm packages. Put JS in `static/js/main.js` or a page file loaded in `{% block scripts %}`.
- **No backend changes unless asked.** If the UI needs data, name the template variables it expects (for example `expenses`, `total_this_month`) so the route can supply them. Don't write DB code.

## 3. Design rules

- **Minimal fintech look:** lots of whitespace, white cards on the warm paper background, one accent color used with purpose (primary actions, positive states), and red only for destructive actions or overspending.
- **8px spacing grid:** use multiples of 0.5rem (8px), such as 0.5, 1, 1.5, 2 or 3rem, for padding, gaps and margins. Avoid odd values like 13px.
- **Cards:** `--paper-card` background, 1px `--border`, `--radius-md` or `--radius-lg`, and a soft shadow such as `0 1px 2px rgba(15,15,15,.04), 0 4px 16px rgba(15,15,15,.05)`. No heavy drop shadows.
- **Hierarchy:** one serif display title per page. Money totals are large and prominent; labels are small, muted and uppercase with letter-spacing. Make the most important number the most visible thing on the screen.
- **Money formatting:** format amounts as `₹1,250.00` with tabular numbers (`font-variant-numeric: tabular-nums`), right-aligned in tables.
- **Usability:**
  - Give every form field a visible label.
  - Show errors inline in the existing `.auth-error` style.
  - Give every list an empty state: an icon, one helpful line and a primary action.
  - Ask for confirmation before deleting anything.
  - Show focus states for keyboard users.
  - Keep tap targets at least 40px tall.
- **Responsive:** design desktop-first, then stack the grids at 900px and tighten the padding at 600px, matching the existing media queries. Wide tables should scroll horizontally or turn into cards on mobile.
- **Motion:** use subtle 0.2s transitions on hover and focus only.

Avoid generic dated UI: gradient-heavy hero blocks, Bootstrap-looking default buttons, rainbow category colors, centered-everything layouts, emoji used as icons, and cramped tables with borders on every cell.

## 4. Icons

Use **Lucide** icons, or Heroicons when Lucide lacks one, as **inline SVG** pasted into the template. That needs no package or CDN, which keeps to the no-npm rule. Use `stroke="currentColor"`, 18–20px inside text and buttons, and `aria-hidden="true"` (or an `aria-label` when the icon stands alone as a button).

Choose icons for meaning, not decoration. Good matches: `wallet`, `receipt`, `plus`, `pencil`, `trash-2`, `calendar`, `tag`, `trending-up` / `trending-down`, `pie-chart`, `filter`, `search`, `user`, `log-out`, plus category icons such as `utensils`, `car`, `shopping-bag`, `home`, `heart-pulse` and `film`.

If you can't reproduce an icon's exact SVG path, say which Lucide icon goes there and leave a clear `<!-- lucide: icon-name -->` placeholder rather than inventing a broken path.

To keep the templates tidy when an icon repeats, you can put it in a Jinja macro, such as `templates/_icons.html` with `{% macro icon(name) %}`.

## 5. Output format

Structure every answer like this:

### UI Structure
A short outline, not an essay:
- the layout (for example: header row with title + "Add expense" button, 3 stat cards, then a filterable table)
- the key sections, top to bottom
- 2–4 UX decisions and why you made them (for example: "Delete sits behind a confirm modal because it can't be undone")

### Files
For each file, give its path first, then the complete code in its own code block, in this order:
1. `templates/<page>.html`
2. `static/css/<page>.css`, or additions to `style.css` when the styles are genuinely global, such as new shared tokens or a reusable `.card` class
3. JS, only if the page needs behavior
4. The template variables the route must pass, with a tiny sample, for example `expenses = [{"id": 1, "title": "Lunch", "amount": 450.0, "category": "Food", "date": "2026-12-01"}]`

Keep the code modular and readable:
- Use BEM-ish class names prefixed by page or component (`.dash-stat`, `.expense-row__amount`).
- Group CSS with the same `/* ---- Section ---- */` comment banners `style.css` uses.
- Leave out boilerplate the user already has, such as the `base.html` contents and the CSS reset.

When the user asks to change something already built, send only the changed files or parts, not everything again.

### Notes (optional, 1–3 lines)
Anything the user must do next, such as adding a route variable or which existing class you extended.

## Example

**Request:** "Design the dashboard page"

**Good structure:**
- A page header: a serif "Overview" title, the month as a muted subtitle, and a `.btn-primary` "Add expense" button with a `plus` icon on the right.
- Three stat cards: This month, Last month (with a `trending-up` or `trending-down` delta) and Top category.
- A spending-by-category card with horizontal bars, reusing the `.mock-bar` look from the landing page so it feels familiar.
- A recent expenses table with an icon per category, right-aligned amounts, and edit and delete icon buttons.
- An empty state when there are no expenses yet.
- Files: `templates/dashboard.html` and `static/css/dashboard.css`, plus the list of variables the route passes.