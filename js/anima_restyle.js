const RESTYLE_CSS = `
.alm-selector-overlay,
.anima-sel-overlay {
    --restyle-bg: #161410;
    --restyle-surface: #1e1c18;
    --restyle-rail: #12110e;
    --restyle-field: #2a2721;
    --restyle-hover: #322e27;
    --restyle-line: #3d392f;
    --restyle-text: #f4efe4;
    --restyle-muted: #c2baaa;
    --restyle-accent: #d7a24a;
    --restyle-selected: #2c2618;
    font-family: system-ui, "Microsoft YaHei", sans-serif;
}
.alm-selector-overlay {
    --selector-surface: var(--restyle-surface);
    --selector-rail: var(--restyle-rail);
    --selector-field: var(--restyle-field);
    --selector-hover: var(--restyle-hover);
    --selector-menu: #26231d;
    --selector-line: var(--restyle-line);
    --selector-text: var(--restyle-text);
    --selector-muted: var(--restyle-muted);
    --selector-accent: var(--restyle-accent);
    --selector-selected: var(--restyle-selected);
    --selector-primary: #8d6a2e;
    --alm-panel: var(--restyle-surface);
    --alm-text: var(--restyle-text);
    --alm-accent: var(--restyle-accent);
    background: rgba(8, 7, 5, .72);
}
.anima-sel-overlay {
    --sel-surface: var(--restyle-surface);
    --sel-rail: var(--restyle-rail);
    --sel-field: var(--restyle-field);
    --sel-hover: var(--restyle-hover);
    --sel-menu: #26231d;
    --sel-line: var(--restyle-line);
    --sel-text: var(--restyle-text);
    --sel-muted: var(--restyle-muted);
    --sel-accent: var(--restyle-accent);
    --sel-selected: var(--restyle-selected);
    --sel-primary: #8d6a2e;
    --anima-panel: var(--restyle-surface);
    --anima-text: var(--restyle-text);
    --anima-accent: var(--restyle-accent);
    background: rgba(8, 7, 5, .72);
}
.alm-selector-overlay .alm-selector-shell,
.anima-sel-shell {
    width: min(1680px, calc(100vw - 24px));
    height: calc(100dvh - 24px);
    border: 1px solid var(--restyle-line);
    border-radius: 12px;
    background: var(--restyle-surface);
    box-shadow: 0 16px 40px rgba(0, 0, 0, .35);
}
.alm-selector-overlay .alm-selector-topbar,
.anima-sel-topbar {
    min-height: 52px;
    padding: 10px 16px;
    background: var(--restyle-rail);
    border-bottom: 1px solid var(--restyle-line);
}
.alm-selector-workspace,
.anima-sel-workspace {
    display: flex !important;
    flex-direction: column;
    grid-template-columns: none !important;
}
.alm-selector-tabs,
.anima-sel-tabs {
    flex-direction: row !important;
    align-items: center;
    gap: 4px;
    padding: 8px 16px !important;
    overflow-x: auto;
    overflow-y: hidden;
    border-right: 0 !important;
    border-bottom: 1px solid var(--restyle-line);
    background: var(--restyle-rail);
}
.alm-selector-tab,
.anima-sel-tab {
    flex-direction: row !important;
    gap: 8px;
    min-height: 36px !important;
    padding: 0 12px !important;
    border: 1px solid transparent;
    border-radius: 8px;
    font-size: 13px !important;
    line-height: 18px;
    text-align: left;
}
.alm-selector-tab > svg,
.anima-sel-tab > svg { width: 16px !important; height: 16px !important; }
.alm-selector-tab b,
.anima-sel-tab b {
    position: static !important;
    min-width: 0;
    padding: 0;
    background: transparent !important;
    color: var(--restyle-muted);
    font-size: 12px;
}
.alm-selector-tab.active,
.anima-sel-tab.active {
    border-color: var(--restyle-line);
    background: var(--restyle-selected);
    color: var(--restyle-accent);
}
.alm-selector-tab.active b,
.anima-sel-tab.active b { color: var(--restyle-accent); background: transparent !important; }
.alm-selector-overlay .alm-selector-layout,
.anima-sel-layout { flex: 1 1 auto; }
.alm-selector-overlay .alm-selector-nav,
.anima-sel-nav { background: var(--restyle-rail); }
.alm-selector-body,
.anima-sel-body { background: var(--restyle-bg); }
.alm-selector-overlay .alm-selector-toolbar,
.anima-sel-toolbar {
    padding: 16px;
    gap: 12px;
    background: var(--restyle-surface);
}
.alm-selector-body .alm-results,
.anima-sel-results {
    padding: 16px;
    gap: 12px;
    grid-template-columns: repeat(auto-fill, minmax(min(100%, 168px), 1fr));
    background: var(--restyle-bg);
}
.alm-selector-body .alm-card,
.anima-sel-card {
    display: flex !important;
    flex-direction: column;
    aspect-ratio: auto !important;
    overflow: hidden;
    border: 1px solid var(--restyle-line);
    border-radius: 10px;
    background: var(--restyle-surface);
    box-shadow: none;
}
.alm-selector-body .alm-card:hover,
.anima-sel-card:hover { border-color: var(--restyle-muted); }
.alm-selector-body .alm-card.selected,
.anima-sel-card.is-selected {
    border-color: var(--restyle-accent);
    background: var(--restyle-selected);
    box-shadow: none;
}
.alm-selector-body .alm-card .alm-thumb,
.anima-sel-thumb {
    position: relative !important;
    inset: auto !important;
    width: 100%;
    height: auto !important;
    aspect-ratio: 3 / 4;
    background: var(--restyle-field);
}
.alm-selector-body .alm-card .alm-card-body,
.anima-sel-card-body {
    position: relative !important;
    inset: auto !important;
    display: grid;
    gap: 4px;
    padding: 10px 12px 12px !important;
    background: var(--restyle-surface) !important;
    pointer-events: auto;
}
.alm-selector-body .alm-card-title,
.anima-sel-card-title {
    color: var(--restyle-text);
    font-size: 13px;
    font-weight: 600;
    text-shadow: none;
}
.alm-selector-body :is(.alm-card-creator, .alm-card-meta),
.anima-sel-card-note,
.anima-sel-card-meta { color: var(--restyle-muted); text-shadow: none; }
.alm-selector-body .alm-skeleton-content {
    position: relative !important;
    inset: auto !important;
    padding: 10px 12px 12px;
    background: var(--restyle-surface);
}
.alm-selector-body .alm-skeleton-badge { border-radius: 4px; }
.anima-sel-thumb.is-loading::after,
.anima-sel-split.is-loading::before { content: none; animation: none; background: none; }
.alm-selector-body .alm-detail,
.anima-sel-detail {
    border-left: 1px solid var(--restyle-line);
    background: var(--restyle-surface);
}
.alm-selector-footer,
.anima-sel-footer {
    min-height: 40px;
    background: var(--restyle-rail);
    border-top: 1px solid var(--restyle-line);
}
.anima-sel-kind b {
    min-width: 0;
    padding: 0;
    border-radius: 0;
    background: transparent;
    color: var(--restyle-muted);
    box-shadow: none;
    font-weight: 500;
}
.anima-sel-kind.active b { color: var(--restyle-accent); background: transparent; }
@media (max-width: 720px) {
    .alm-selector-workspace,
    .anima-sel-workspace { grid-template-columns: none !important; }
    .alm-selector-tabs,
    .anima-sel-tabs { padding: 8px 12px !important; }
    .alm-selector-tab,
    .anima-sel-tab { min-height: 34px !important; padding: 0 8px !important; font-size: 12px !important; }
    .alm-selector-body .alm-results,
    .anima-sel-results { grid-template-columns: repeat(auto-fill, minmax(min(100%, 140px), 1fr)); padding: 12px; gap: 10px; }
    .alm-selector-toolbar .alm-lora-local-heading { flex-direction: row; align-items: baseline; gap: 8px; }
    .alm-selector-toolbar .alm-lora-local-heading h2 { white-space: nowrap; }
    .alm-selector-overlay .alm-selector-toolbar-top { flex-wrap: wrap; }
}
`;

export function injectRestyle() {
    let style = document.getElementById("anima-restyle");
    if (!style) {
        style = document.createElement("style");
        style.id = "anima-restyle";
        style.textContent = RESTYLE_CSS;
    }
    document.head.appendChild(style);
}
