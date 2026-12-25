"""Colours and page styles for the MoneyBuffer UK front end.

The page uses system fonts and the icon font that ships with Streamlit, so it
loads nothing from a third party.
"""

from __future__ import annotations

INK = "#10231d"
INK_SECONDARY = "#556760"
GRID = "#e6ebe8"
AXIS = "#c3ccc7"
BRAND = "#0f7a5a"
SERIES_SCENARIO = "#0f7a5a"
SERIES_NOW = "#8a958f"
CHART_FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"

# Status colours. Each is always shown with its label, never on its own.
BAND_COLOURS: dict[str, str] = {
    "Stable": "#1f9d63",
    "Watch": "#d9a514",
    "Vulnerable": "#e07a1f",
    "Critical": "#c8372d",
}
PART_STATUS_CLASS: dict[str, str] = {
    "Strong": "ok",
    "Fair": "base",
    "Weak": "warn",
    "Very weak": "up",
}
# A message with no known warning signs is shown in grey, not green: the
# checker cannot confirm that a message is genuine.
SCAM_BAND_COLOURS: dict[str, str] = {
    "No known warning signs": "#8a958f",
    "Some warning signs": "#d9a514",
    "Several warning signs": "#e07a1f",
    "Strong warning signs": "#c8372d",
}


def band_colour(band: str) -> str:
    return BAND_COLOURS.get(band, INK_SECONDARY)


def scam_band_colour(band: str) -> str:
    return SCAM_BAND_COLOURS.get(band, INK_SECONDARY)


CSS = """
<style>
:root {
  --forest: #062a22;
  --green: #0f7a5a;
  --green-bright: #25b383;
  --mint: #a6ecd0;
  --ink: #10231d;
  --ink-2: #556760;
  --line: rgba(16, 35, 29, 0.10);
  --tint: #f2f7f4;
  --card: #ffffff;
  --gutter: clamp(1.1rem, 6vw, 7.5rem);
  --shadow: 0 1px 2px rgba(16, 35, 29, 0.05), 0 12px 32px rgba(16, 35, 29, 0.08);
}

/* Page frame: full width, sections carry their own padding. */
.stApp { background: #ffffff; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] { max-width: 100%; padding: 0; }
[data-testid="stMain"] { scroll-behavior: smooth; }
#MainMenu, footer { visibility: hidden; }
.st-key-page { gap: 0; }
.st-key-sec_hero, .st-key-sec_check, .st-key-sec_parts, .st-key-sec_stress,
.st-key-sec_scam, .st-key-sec_next, .st-key-sec_how, .st-key-sec_faq, .st-key-sec_footer {
  padding: clamp(2.5rem, 5vw, 4.5rem) var(--gutter);
}
.st-key-sec_check, .st-key-sec_stress, .st-key-sec_next, .st-key-sec_faq { background: var(--tint); }

.ms {
  font-family: "Material Symbols Rounded"; font-weight: normal; font-style: normal;
  font-size: 24px; line-height: 1; letter-spacing: normal; text-transform: none;
  display: inline-block; white-space: nowrap; direction: ltr;
  font-feature-settings: "liga"; -webkit-font-smoothing: antialiased;
}

/* Hero. The top padding keeps the navigation below the toolbar that Streamlit
   Community Cloud lays over the top of the page; links under it cannot be clicked. */
.st-key-sec_hero {
  padding-top: 4.5rem;
  padding-bottom: clamp(3rem, 6vw, 5.5rem);
  color: #ffffff;
  background:
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 900 160' fill='none'%3E%3Cpath d='M0 120h120v-26h120v-22h120v40h120v-58h120v-24h120v-18h180' stroke='white' stroke-opacity='0.14' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") no-repeat right bottom / min(900px, 90%) auto,
    radial-gradient(900px 500px at 85% 0%, rgba(37, 179, 131, 0.45), transparent 60%),
    linear-gradient(135deg, #062a22 0%, #0a4536 55%, #0f7a5a 100%);
}
.nav { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.brand { display: flex; align-items: center; gap: 0.65rem; font-weight: 700; font-size: 1.12rem;
  letter-spacing: -0.01em; color: #ffffff; }
.brand-mark { width: 38px; height: 38px; border-radius: 11px; background: #ffffff;
  display: grid; place-items: center; color: var(--green); }
.nav-links { display: flex; align-items: center; gap: 1.6rem; }
.nav-links a { color: rgba(255, 255, 255, 0.86); text-decoration: none; font-weight: 600; font-size: 0.98rem;
  white-space: nowrap; }
.nav-links a:hover { color: #ffffff; }
.nav-links a.nav-cta { background: rgba(255, 255, 255, 0.14); border: 1px solid rgba(255, 255, 255, 0.35);
  padding: 0.45rem 1rem; border-radius: 999px; color: #ffffff; }

.hero { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: clamp(2rem, 5vw, 5rem);
  align-items: center; margin-top: clamp(2.2rem, 5vw, 4.5rem); }
.hero-tag { display: inline-flex; align-items: center; gap: 0.5rem; background: rgba(255, 255, 255, 0.13);
  border: 1px solid rgba(255, 255, 255, 0.28); border-radius: 999px; padding: 0.38rem 0.95rem;
  font-size: 0.9rem; font-weight: 600; }
.hero h1 { color: #ffffff; font-size: clamp(2.3rem, 4.6vw, 4.1rem); line-height: 1.05; letter-spacing: -0.035em;
  font-weight: 800; margin: 1.1rem 0 1.1rem 0; padding: 0; max-width: 14em; }
.hero p.lead { color: rgba(255, 255, 255, 0.88); font-size: clamp(1.08rem, 1.5vw, 1.32rem); line-height: 1.55;
  margin: 0; max-width: 34em; }
.hero-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem 1.4rem; margin-top: 1.9rem; }
a.cta { display: inline-flex; align-items: center; gap: 0.5rem; background: #ffffff; color: var(--forest);
  font-weight: 750; font-size: 1.08rem; padding: 0.9rem 1.6rem; border-radius: 999px; text-decoration: none;
  box-shadow: 0 10px 30px rgba(2, 20, 15, 0.35); }
a.cta:hover { background: #e6f7ef; color: var(--forest); }
a.ghost { color: #ffffff; font-weight: 650; text-decoration: none; border-bottom: 2px solid rgba(255, 255, 255, 0.45); }
.trust { display: flex; flex-wrap: wrap; gap: 0.6rem 1.6rem; margin-top: 2.2rem; color: rgba(255, 255, 255, 0.86);
  font-size: 0.95rem; }
.trust span { display: inline-flex; align-items: center; gap: 0.45rem; }
.trust .ms { font-size: 20px; color: var(--mint); }

.hero-panel { background: rgba(255, 255, 255, 0.10); border: 1px solid rgba(255, 255, 255, 0.24);
  border-radius: 24px; padding: clamp(1.3rem, 2.4vw, 2rem); backdrop-filter: blur(6px); }
.hero-panel .panel-title { font-size: 0.8rem; font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase;
  color: var(--mint); margin-bottom: 0.9rem; }
.hero-item { display: flex; gap: 0.95rem; align-items: flex-start; padding: 0.85rem 0;
  border-top: 1px solid rgba(255, 255, 255, 0.16); }
.hero-item:first-of-type { border-top: 0; }
.hero-item .ms { background: #ffffff; color: var(--green); border-radius: 12px; padding: 9px; font-size: 22px; }
.hero-item b { display: block; font-size: 1.08rem; color: #ffffff; }
.hero-item span.t { color: rgba(255, 255, 255, 0.8); font-size: 0.96rem; line-height: 1.45; }

/* Section headings */
.sec-head { max-width: 52rem; margin-bottom: 1.6rem; }
.eyebrow { color: var(--green); font-weight: 750; font-size: 0.8rem; letter-spacing: 0.09em; text-transform: uppercase; }
.sec-head h2 { color: var(--ink); font-size: clamp(1.7rem, 3vw, 2.5rem); font-weight: 800; letter-spacing: -0.03em;
  line-height: 1.12; margin: 0.35rem 0 0.5rem 0; padding: 0; }
.sec-head p { color: var(--ink-2); font-size: 1.1rem; line-height: 1.55; margin: 0; }

/* Cards */
.st-key-inputs_card, .st-key-result_card, .st-key-stress_card, .st-key-stress_result,
.st-key-scam_card, .st-key-scam_result, .st-key-chart_card {
  background: var(--card); border: 1px solid var(--line); border-radius: 22px;
  padding: clamp(1.2rem, 2vw, 1.9rem); box-shadow: var(--shadow);
}
.card-title { color: var(--ink); font-size: 1.2rem; font-weight: 750; margin: 0 0 0.15rem 0; }
.card-sub { color: var(--ink-2); font-size: 0.96rem; margin: 0; line-height: 1.5; }
.group-title { color: var(--ink); font-size: 1.02rem; font-weight: 750; margin: 0.5rem 0 0 0;
  display: flex; align-items: center; gap: 0.5rem; }
.group-title .ms { color: var(--green); font-size: 21px; }
.group-title small { color: var(--ink-2); font-weight: 500; font-size: 0.86rem; }
.hint { color: var(--ink-2); font-size: 0.9rem; line-height: 1.5; margin: 0;
  background: var(--tint); border-radius: 12px; padding: 0.7rem 0.9rem; }
.hint a, .card-sub a, .fineprint a, .result-text a { color: var(--green); font-weight: 600; text-decoration: none; }
[data-testid="stWidgetLabel"] p { font-weight: 650; color: var(--ink); font-size: 0.98rem; }

/* Result */
.result-label { color: var(--ink-2); font-size: 0.8rem; font-weight: 750; letter-spacing: 0.09em; text-transform: uppercase; }
.result-row { display: flex; align-items: flex-end; flex-wrap: wrap; gap: 0.9rem; margin: 0.3rem 0 0.2rem 0; }
.result-value { color: var(--ink); font-size: clamp(3.6rem, 7vw, 5.4rem); font-weight: 800; line-height: 0.95;
  letter-spacing: -0.045em; }
.result-value small { font-size: 0.32em; font-weight: 650; color: var(--ink-2); letter-spacing: 0; margin-left: 0.2em; }
.pill { display: inline-flex; align-items: center; gap: 0.5rem; border-radius: 999px; padding: 0.42rem 0.95rem;
  font-size: 0.95rem; font-weight: 750; color: var(--ink); margin-bottom: 0.6rem; background: var(--tint); }
.pill-dot { width: 11px; height: 11px; border-radius: 50%; flex: none; }
.result-headline { color: var(--ink); font-size: 1.22rem; font-weight: 750; line-height: 1.35; margin: 0.9rem 0 0.3rem 0; }
.result-text { color: var(--ink-2); font-size: 1.02rem; line-height: 1.55; margin: 0 0 1rem 0; }

.meter { position: relative; margin: 1.4rem 0 0.2rem 0; }
.meter-track { display: flex; gap: 2px; height: 12px; }
.meter-seg { height: 100%; }
.meter-seg:first-child { border-radius: 999px 0 0 999px; }
.meter-seg:last-child { border-radius: 0 999px 999px 0; }
.meter-pin { position: absolute; top: -7px; width: 5px; height: 26px; border-radius: 3px; background: var(--ink);
  box-shadow: 0 0 0 2px #ffffff; transform: translateX(-2px); }
.meter-scale { position: relative; height: 1.3rem; margin-top: 0.4rem; color: var(--ink-2); font-size: 0.8rem;
  font-variant-numeric: tabular-nums; }
.meter-scale span { position: absolute; transform: translateX(-50%); white-space: nowrap; }
.meter-scale span:first-child { transform: none; }
.meter-scale span:last-child { transform: translateX(-100%); }
.meter-legend { display: flex; flex-wrap: wrap; gap: 0.3rem 1rem; color: var(--ink-2); font-size: 0.84rem; margin: 0.3rem 0 0 0; }
.meter-legend i { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 0.35rem; }

.next-step { display: flex; gap: 0.7rem; align-items: flex-start; background: var(--tint); border-radius: 14px;
  padding: 0.85rem 1rem; margin-top: 1.2rem; color: var(--ink); font-size: 0.98rem; line-height: 1.5; }
.next-step .ms { color: var(--green); }
.fineprint { color: var(--ink-2); font-size: 0.84rem; line-height: 1.5; margin: 1rem 0 0 0; }
.notice { border: 1px solid var(--line); border-left: 4px solid var(--green); border-radius: 12px;
  background: var(--tint); padding: 0.95rem 1.1rem; color: var(--ink); font-size: 1rem; line-height: 1.5; }
.notice strong { display: block; margin-bottom: 0.25rem; }
.notice.alert { border-left-color: #c8372d; background: #fdf1ef; }
.notice.amber { border-left-color: #d9a514; background: #fdf8e9; }

/* Tiles and part cards */
.tile-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(118px, 1fr)); gap: 0.75rem; margin-top: 1.2rem; }
.tile { border: 1px solid var(--line); border-radius: 14px; padding: 0.85rem 1rem; background: #fbfdfc; }
.tile .label { color: var(--ink-2); font-size: 0.84rem; line-height: 1.35; }
.tile .value { color: var(--ink); font-size: clamp(1.15rem, 1.55vw, 1.6rem); font-weight: 800; letter-spacing: -0.02em;
  margin-top: 0.2rem; font-variant-numeric: tabular-nums; white-space: nowrap; }
.tile .note { color: var(--ink-2); font-size: 0.82rem; margin-top: 0.15rem; }

.grid { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); }
@media (min-width: 1100px) { .grid.five { grid-template-columns: repeat(5, minmax(0, 1fr)); } }
.fcard { background: #ffffff; border: 1px solid var(--line); border-radius: 20px; padding: 1.25rem 1.3rem;
  box-shadow: var(--shadow); display: flex; flex-direction: column; gap: 0.45rem; }
.fcard-top { display: flex; align-items: center; justify-content: space-between; gap: 0.6rem; }
.fcard .icon { width: 44px; height: 44px; border-radius: 13px; background: var(--tint); color: var(--green);
  display: grid; place-items: center; }
.chip { border-radius: 999px; padding: 0.24rem 0.7rem; font-size: 0.8rem; font-weight: 750; white-space: nowrap; }
.chip.up { background: #fdecec; color: #a4262c; }
.chip.warn { background: #fdf1e2; color: #8a4b06; }
.chip.ok { background: #e4f6ec; color: #0b6b3f; }
.chip.base { background: var(--tint); color: var(--ink-2); }
.fcard .name { color: var(--ink-2); font-size: 0.92rem; font-weight: 650; margin-top: 0.3rem; }
.fcard .val { color: var(--ink); font-size: 1.32rem; font-weight: 800; letter-spacing: -0.02em; line-height: 1.2; }
.fcard .effect { color: var(--ink); font-size: 0.95rem; line-height: 1.45; }
.fcard .ideal { color: var(--ink-2); font-size: 0.86rem; line-height: 1.45; }
.fbar { height: 8px; border-radius: 999px; background: #e9efec; overflow: hidden; margin: 0.25rem 0 0.1rem 0; }
.fbar i { display: block; height: 100%; border-radius: 999px; background: var(--green); }
.fcard .points { color: var(--ink-2); font-size: 0.84rem; font-variant-numeric: tabular-nums; }

/* Where the money goes */
.spend { background: #ffffff; border: 1px solid var(--line); border-radius: 20px; padding: 1.3rem 1.4rem;
  box-shadow: var(--shadow); margin-top: 1rem; }
.spend h3 { color: var(--ink); font-size: 1.15rem; font-weight: 750; margin: 0 0 0.2rem 0; padding: 0; }
.spend p { color: var(--ink-2); font-size: 0.94rem; margin: 0 0 0.9rem 0; }
.spend-row { display: grid; grid-template-columns: minmax(8rem, 13rem) 1fr minmax(8.5rem, auto); align-items: center;
  gap: 0.9rem; padding: 0.32rem 0; color: var(--ink); font-size: 0.95rem; }
.spend-row .bar { height: 12px; border-radius: 0 6px 6px 0; background: var(--green); min-width: 2px; }
.spend-row .bar.rest { background: #8a958f; }
.spend-row .bar.short { background: #c8372d; }
.spend-row b { font-variant-numeric: tabular-nums; text-align: right; font-weight: 700; }
.spend-row b small { color: var(--ink-2); font-weight: 500; font-size: 0.85em; margin-left: 0.35rem; }
.spend-row.total { border-top: 1px solid var(--line); margin-top: 0.4rem; padding-top: 0.7rem; font-weight: 700; }

/* Stress test */
.versus { display: grid; gap: 0.55rem; }
.versus-row { display: grid; grid-template-columns: minmax(7rem, 1.2fr) 1fr auto 1fr; align-items: baseline;
  gap: 0.7rem; padding: 0.55rem 0; border-top: 1px solid var(--line); color: var(--ink); }
.versus-row:first-child { border-top: 0; }
.versus-row .k { color: var(--ink-2); font-size: 0.93rem; }
.versus-row .from { color: var(--ink-2); font-size: 1.1rem; font-weight: 650; font-variant-numeric: tabular-nums; }
.versus-row .arrow { color: var(--ink-2); }
.versus-row .to { font-size: 1.35rem; font-weight: 800; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }
.versus-head { display: grid; grid-template-columns: minmax(7rem, 1.2fr) 1fr auto 1fr; gap: 0.7rem;
  color: var(--ink-2); font-size: 0.78rem; font-weight: 750; letter-spacing: 0.08em; text-transform: uppercase; }
.versus-head .arrow { visibility: hidden; }

/* Scam check */
.flag { display: flex; gap: 0.75rem; align-items: flex-start; padding: 0.7rem 0; border-top: 1px solid var(--line); }
.flag:first-of-type { border-top: 0; }
.flag .ms { color: #c8372d; font-size: 22px; }
.flag b { display: block; color: var(--ink); font-size: 1rem; }
.flag span.q { color: var(--ink-2); font-size: 0.9rem; line-height: 1.45; }
.flag span.q mark { background: #fdf1e2; color: #6b3a05; padding: 0.05rem 0.3rem; border-radius: 5px; }
.steps-list { counter-reset: step; display: grid; gap: 0.7rem; margin: 0.6rem 0 0 0; padding: 0; list-style: none; }
.steps-list li { counter-increment: step; display: grid; grid-template-columns: 30px 1fr; gap: 0.75rem;
  color: var(--ink-2); font-size: 0.95rem; line-height: 1.5; }
.steps-list li::before { content: counter(step); width: 28px; height: 28px; border-radius: 50%;
  background: var(--tint); color: var(--green); font-weight: 800; display: grid; place-items: center; font-size: 0.88rem; }
.steps-list li b { display: block; color: var(--ink); }

/* Next steps */
.acard { background: #ffffff; border: 1px solid var(--line); border-radius: 20px; padding: 1.3rem 1.35rem;
  box-shadow: var(--shadow); display: flex; flex-direction: column; gap: 0.6rem; }
.acard .icon { width: 44px; height: 44px; border-radius: 13px; display: grid; place-items: center; }
.acard.first .icon { background: #fdecec; color: #a4262c; }
.acard.soon .icon { background: #fdf1e2; color: #8a4b06; }
.acard.well .icon { background: #e4f6ec; color: #0b6b3f; }
.acard .title { font-size: 1.15rem; font-weight: 750; color: var(--ink); margin-top: 0.2rem; }
.acard ul { margin: 0; padding-left: 1.1rem; color: var(--ink); font-size: 0.96rem; line-height: 1.5; }
.acard li { margin-bottom: 0.55rem; }
.acard .none { color: var(--ink-2); font-size: 0.95rem; }
.help-grid { display: grid; gap: 0.8rem; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
a.help { display: block; background: #ffffff; border: 1px solid var(--line); border-radius: 16px; padding: 1rem 1.1rem;
  text-decoration: none; color: var(--ink); }
a.help:hover { border-color: var(--green); }
a.help b { display: flex; align-items: center; justify-content: space-between; gap: 0.5rem; font-size: 1.02rem; }
a.help b .ms { font-size: 18px; color: var(--green); }
a.help span { display: block; color: var(--ink-2); font-size: 0.9rem; line-height: 1.45; margin-top: 0.25rem; }
a.help span.why { color: var(--ink); }
.sub-title { color: var(--ink); font-size: 1.12rem; font-weight: 750; margin: 1.6rem 0 0.7rem 0; }

/* How it works */
.steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 1rem; margin-bottom: 1.4rem; }
.step { background: #ffffff; border: 1px solid var(--line); border-radius: 20px; padding: 1.3rem 1.4rem; box-shadow: var(--shadow); }
.step .n { width: 36px; height: 36px; border-radius: 50%; background: var(--green); color: #ffffff; font-weight: 800;
  display: grid; place-items: center; }
.step .t { color: var(--ink); font-weight: 750; font-size: 1.12rem; margin: 0.7rem 0 0.3rem 0; }
.step .d { color: var(--ink-2); font-size: 0.97rem; line-height: 1.5; }
.method table { width: 100%; border-collapse: collapse; font-size: 0.95rem; }
.method td, .method th { text-align: left; padding: 0.55rem 0.5rem; border-top: 1px solid var(--line); color: var(--ink);
  vertical-align: top; }
.method th { color: var(--ink-2); font-weight: 650; border-top: 0; font-size: 0.86rem; }
.method td.n { font-variant-numeric: tabular-nums; white-space: nowrap; }
.method p { color: var(--ink-2); font-size: 0.97rem; line-height: 1.55; margin: 0.8rem 0 0 0; }
.method p a { color: var(--green); font-weight: 600; text-decoration: none; }

/* Footer */
.st-key-sec_footer { background: var(--forest); color: rgba(255, 255, 255, 0.8); padding-top: 2.6rem; padding-bottom: 2.6rem; }
.footer { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 2fr); gap: 2rem; font-size: 0.92rem; line-height: 1.6; }
.footer .brand { margin-bottom: 0.6rem; }
.footer a { color: var(--mint); text-decoration: none; }
.footer .meta { margin-top: 0.7rem; color: rgba(255, 255, 255, 0.65); }

.stButton button, .stDownloadButton button { border-radius: 999px; font-weight: 650; }
[data-testid="stExpander"] details { border-radius: 16px; background: #ffffff; border: 1px solid var(--line); }
[data-testid="stExpander"] summary p { font-weight: 700; font-size: 1.04rem; color: var(--ink); }
.anchor { scroll-margin-top: 1rem; }
.example-note { display: flex; gap: 0.5rem; align-items: center; background: #fff7e6; color: #6b4a00;
  border-radius: 10px; padding: 0.5rem 0.75rem; font-size: 0.9rem; font-weight: 600; margin-bottom: 0.4rem; }
.example-note .ms { font-size: 20px; }
.mobile-bar { display: none; }

@media (min-width: 900px) {
  [data-testid="stColumn"]:has(.st-key-result_card) { position: sticky; top: 1.25rem; align-self: flex-start; }
}
@media (max-width: 900px) {
  .hero { grid-template-columns: 1fr; }
  .footer { grid-template-columns: 1fr; }
  .nav-links a.hide-sm { display: none; }
  .mobile-bar { display: flex; position: fixed; left: 0; right: 0; bottom: 0; z-index: 1000;
    align-items: center; justify-content: space-between; gap: 0.8rem; padding: 0.6rem 1.1rem;
    background: var(--forest); color: #ffffff; box-shadow: 0 -6px 20px rgba(2, 20, 15, 0.25); }
  .mobile-bar .mb-label { font-size: 0.72rem; letter-spacing: 0.08em; text-transform: uppercase;
    color: rgba(255, 255, 255, 0.7); display: block; }
  .mobile-bar b { font-size: 1.35rem; font-weight: 800; letter-spacing: -0.02em; }
  .mobile-bar .mb-cat { font-size: 0.85rem; color: rgba(255, 255, 255, 0.85); margin-left: 0.4rem; }
  .mobile-bar a { color: var(--forest); background: #ffffff; border-radius: 999px; padding: 0.4rem 0.9rem;
    font-weight: 700; font-size: 0.88rem; text-decoration: none; white-space: nowrap; }
  .st-key-sec_footer { padding-bottom: 6rem; }
}
@media (max-width: 640px) {
  .st-key-sec_hero { padding-top: 3.75rem; }
  .nav-links a.nav-cta { display: none; }
  .spend-row { grid-template-columns: 1fr auto; }
  .spend-row .bar-wrap { grid-column: 1 / -1; order: 3; }
  .versus-row, .versus-head { grid-template-columns: 1fr auto auto auto; }
}
</style>
"""
