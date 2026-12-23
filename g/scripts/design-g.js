"use strict";

/* SavingsFor.Me — Design G V2 Flagship Storefront Engine (Public Layout Preview)
 * Fixture-only preview. Zero backend mutations, zero live credentials,
 * zero preloaded protected store quantities. All dynamic text uses textContent.
 * Consumes centralized ./images/ assets and drives data-volume section identity.
 * Upgrades: Oversized 90%+ OFF & $0.01 PENNY badges + split-baseline pricing.
 */

// ── 1. Selected Presentation & ZIP Coverage Policy (from docs/THEME_INTEGRATION.md) ──
function plan(data, entries, now) {
  const d = data || {};
  const rows = Array.isArray(entries) ? entries : [];
  const local = Array.isArray(d.local) ? d.local : null;
  const visible = rows.map(e => Number.isFinite(e && e.deadline) && e.deadline > now);
  let nextAt = null;
  for (let i = 0; i < rows.length; i += 1) {
    const t = rows[i] && rows[i].deadline;
    if (Number.isFinite(t) && t > now && (nextAt === null || t < nextAt)) nextAt = t;
  }
  const recognized = d.state === "covered" || d.state === "partial_coverage";
  const cut = d.coverageUntil;
  const cutMs = typeof cut === "string" ? Date.parse(cut) : NaN;
  const cutOk = Number.isFinite(cutMs);
  let coverage;
  if (!recognized || !cutOk) coverage = "unverified";
  else if (cutMs <= now) coverage = "expired";
  else if (d.state === "partial_coverage") coverage = "partial";
  else if (visible.some((v, i) => v && rows[i].scope === "local")) coverage = "verified";
  else if (d.confirmedEmpty === true && local !== null && local.length === 0 && !rows.some(e => e && e.scope === "local")) coverage = "empty";
  else coverage = "unconfirmed";
  if (recognized && cutOk && cutMs > now && (nextAt === null || cutMs < nextAt)) nextAt = cutMs;
  const national = visible.some((v, i) => v && rows[i].scope === "national");
  return { visible, nextAt, coverage, national };
}

globalThis.SavingsOfferPresentation = { plan };

// ── 2. Exact Code128B SVG Barcode Generator (Ported from Penny-Clearance vNext) ──
const CODE128B = [
  "212222","222122","222221","121223","121322","131222","122213","122312","132212","221213","221312","231212",
  "112232","122132","122231","113222","123122","123221","223211","221132","221231","213212","223112","312131",
  "311222","321122","321221","312212","322112","322211","212123","212321","232121","111323","131123","131321",
  "112313","132113","132311","211313","231113","231311","112133","112331","132131","113123","113321","133121",
  "313121","211331","231131","213113","213311","213131","311123","311321","331121","312113","312311","332111",
  "314111","221411","431111","111224","111422","121124","121421","141122","141221","112214","112412","122114",
  "122411","142112","142211","241211","221114","413111","241112","134111","111242","121142","121241","114212",
  "124112","124211","411212","421112","421211","212141","214121","412121","111143","111341","131141","114113",
  "114311","411113","411311","113141","114131","311141","411131","211412","211214","211232","2331112"
];

function createCode128SvgElement(rawValue, label = "SKU") {
  const raw = String(rawValue || "").trim();
  if (!raw || raw.length > 64 || ![...raw].every(ch => { const c = ch.charCodeAt(0); return c >= 32 && c <= 126; })) {
    return null;
  }
  const data = [104, ...[...raw].map(ch => ch.charCodeAt(0) - 32)];
  let checksum = 104;
  for (let i = 1; i < data.length; i += 1) checksum += data[i] * i;
  data.push(checksum % 103, 106);
  const patterns = data.map(code => CODE128B[code]);
  if (patterns.some(p => !p)) return null;

  const quiet = 10;
  const modules = patterns.reduce((sum, pat) => sum + [...pat].reduce((n, w) => n + Number(w), 0), 0) + quiet * 2;
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("class", "sfm-barcode-svg");
  svg.setAttribute("viewBox", `0 0 ${modules} 54`);
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", `Scan ${label} ${raw}`);

  let x = quiet;
  for (const pat of patterns) {
    let black = true;
    for (const widthChar of pat) {
      const w = Number(widthChar);
      if (black) {
        const rect = document.createElementNS(ns, "rect");
        rect.setAttribute("x", String(x));
        rect.setAttribute("y", "0");
        rect.setAttribute("width", String(w));
        rect.setAttribute("height", "54");
        svg.append(rect);
      }
      x += w;
      black = !black;
    }
  }
  return svg;
}

// ── 3. Section Volume Metadata, 20-Department Taxonomy & Synthetic Fixtures ──
const VOLUME_LABELS = {
  home: "Volume 1: Home (Cobalt)",
  clearance: "Volume 2: Clearance (Vermilion)",
  cheaper: "Volume 3: Is It Cheaper? (Emerald)",
  penny: "Volume 4: Penny Vault (Violet)",
  profile: "Volume 5: Me & Hunts (Amber)",
  guide: "Volume 6: Field Guide (Teal)"
};

const ALL_DEPARTMENTS = [
  "Tools", "Appliances", "Outdoor", "Smart Home", "Kitchen", "Storage", "Hardware", "Audio",
  "Electrical", "Plumbing", "Lighting", "Flooring", "Bath", "Building Materials",
  "Decor & Furniture", "Heating & Cooling", "Lawn & Patio", "Lumber", "Paint", "Automotive"
];

const FEATURED_DEPTS = [
  { name: "Tools", icon: "i-wrench" },
  { name: "Appliances", icon: "i-flame" },
  { name: "Outdoor", icon: "i-leaf" },
  { name: "Smart Home", icon: "i-cpu" },
  { name: "Kitchen", icon: "i-zap" },
  { name: "Storage", icon: "i-box" },
  { name: "Hardware", icon: "i-sliders" },
  { name: "Audio", icon: "i-headphones" }
];

const RANK_LADDER = [
  { tier: "Scout", req: "Account active", perk: "Public drops + Saved list" },
  { tier: "Tracker", req: "3 verified checks", perk: "6 Track Inventory slots" },
  { tier: "Hunter", req: "12 verified checks", perk: "12 slots + priority alerts" },
  { tier: "Pathfinder", req: "30 verified checks", perk: "Regional trend summaries" },
  { tier: "Legend", req: "75+ verified checks", perk: "Contributor badge & early beta" }
];

const LEADERBOARD_SAMPLES = [
  { handle: "RidgeRunner88", saved: "$1,420 verified", events: "14 checks" },
  { handle: "ToolShedNY", saved: "$1,185 verified", events: "11 checks" },
  { handle: "ClearanceScout", saved: "$940 verified", events: "9 checks" },
  { handle: "NorthAisle", saved: "$765 verified", events: "7 checks" }
];

const FUTURE_ISO = (hours) => new Date(Date.now() + hours * 3600 * 1000).toISOString();

const PUBLIC_DEALS = [
  {
    id: "sfm-laser-level-92",
    title: "360° Green-Beam Self-Leveling Cross-Line Laser Kit (Sample)",
    dept: "Tools",
    retailer: "Home Depot",
    icon: "i-crosshair",
    price: 9.97,
    was: 119.00,
    sku: "1008941120",
    upc: "088381741095",
    model: "LV-360G",
    age: "14m ago",
    verified: true,
    trackedCount: 538,
    scope: "national",
    condition: "Synthetic 90%+ clearance sample",
    truth: "Layout sample · 92% markdown preview",
    terms: "Synthetic fixture demonstrating oversized 90%+ OFF card treatment and split-baseline pricing.",
    history: { samples: 11, low: 9.97, high: 119.00, latest: 9.97 },
    spotlight: true,
    spotlightHeadline: "92% off sample drop. Split-baseline clarity.",
    displayUntil: FUTURE_ISO(18)
  },
  {
    id: "sfm-socket-case-90",
    title: "1/2-in. Drive Impact Socket Master Set with Case — 34-Pc (Sample)",
    dept: "Hardware",
    retailer: "Lowe's",
    icon: "i-sliders",
    price: 14.99,
    was: 149.99,
    sku: "501889402",
    upc: "099198910023",
    model: "IMP-34CR",
    age: "22m ago",
    verified: true,
    trackedCount: 462,
    scope: "national",
    condition: "Synthetic 90% clearance sample",
    truth: "Layout sample · 90% markdown preview",
    terms: "Synthetic fixture demonstrating high-contrast 90% OFF badge density on desktop and mobile.",
    history: { samples: 8, low: 14.99, high: 149.99, latest: 14.99 },
    displayUntil: FUTURE_ISO(20)
  },
  {
    id: "sfm-dewalt-20v",
    title: "20V MAX Brushless Compact Drill & Impact Combo Kit (2-Battery)",
    dept: "Tools",
    retailer: "Home Depot",
    icon: "i-wrench",
    price: 99,
    was: 199,
    sku: "1007842190",
    upc: "885911742092",
    model: "DCK277D2",
    age: "28m ago",
    verified: true,
    trackedCount: 412,
    scope: "national",
    condition: "New · Online & select stores",
    truth: "Receipt verified · Observed today",
    terms: "Clearance markdown observed in public catalog. Includes two 2.0Ah batteries and charger.",
    history: { samples: 9, low: 99, high: 199, latest: 99 },
    spotlight: true,
    spotlightHeadline: "Pro brushless power. Half the retail price.",
    displayUntil: FUTURE_ISO(18)
  },
  {
    id: "sfm-ninja-foodi",
    title: "6.5-Qt Dual-Zone Pressure Cooker & Air Fryer Combo",
    dept: "Kitchen",
    retailer: "Target",
    icon: "i-flame",
    price: 79,
    was: 169,
    sku: "89241033",
    upc: "622356574105",
    model: "OS301",
    age: "1h ago",
    verified: true,
    trackedCount: 318,
    scope: "national",
    condition: "Clearance · Online shipping eligible",
    truth: "Observed price verified · 53% off",
    terms: "Public clearance price confirmed on retailer listing. Stock varies by delivery ZIP.",
    history: { samples: 12, low: 79, high: 169, latest: 79 },
    spotlight: true,
    spotlightHeadline: "Kitchen workhorse at a verified clearance floor.",
    displayUntil: FUTURE_ISO(22)
  },
  {
    id: "sfm-anc-headphones",
    title: "Studio ANC Wireless Over-Ear Headphones — Matte Obsidian",
    dept: "Audio",
    retailer: "Best Buy",
    icon: "i-headphones",
    price: 54,
    was: 149,
    sku: "6541209",
    upc: "017817841221",
    model: "ST-ANC400",
    age: "2h ago",
    verified: true,
    trackedCount: 289,
    scope: "national",
    condition: "Open-box & clearance tiers",
    truth: "Verified drop · 64% below list",
    terms: "Includes USB-C cable and travel case. Verify return window on open-box units.",
    history: { samples: 7, low: 54, high: 149, latest: 54 },
    spotlight: true,
    dotd: true,
    spotlightHeadline: "Studio silence. Verified 64% markdown.",
    displayUntil: FUTURE_ISO(16)
  },
  {
    id: "sfm-zigbee-hub",
    title: "Matter-Ready Zigbee & Thread Smart Home Bridge Hub",
    dept: "Smart Home",
    retailer: "Lowe's",
    icon: "i-cpu",
    price: 24,
    was: 59,
    sku: "501442019",
    upc: "810043310942",
    model: "SH-M200",
    age: "3h ago",
    verified: true,
    trackedCount: 194,
    scope: "national",
    condition: "Clearance · Ship to home",
    truth: "Receipt verified · Under $30",
    terms: "Supports local Matter & Zigbee 3.0 devices without mandatory cloud subscription.",
    history: { samples: 6, low: 24, high: 59, latest: 24 },
    displayUntil: FUTURE_ISO(20)
  },
  {
    id: "sfm-tote-pack",
    title: "27-Gallon Heavy-Duty Stackable Storage Tote (4-Pack)",
    dept: "Storage",
    retailer: "Home Depot",
    icon: "i-box",
    price: 26,
    was: 48,
    sku: "1004918821",
    upc: "073149270041",
    model: "HDX-27G4",
    age: "3h ago",
    verified: false,
    trackedCount: 356,
    scope: "national",
    condition: "Seasonal markdown · Pickup & ship",
    truth: "Observed catalog price · Unverified receipt",
    terms: "Bundle pricing applies to 4-pack SKU only; single-unit pricing may differ.",
    history: { samples: 11, low: 26, high: 48, latest: 26 },
    displayUntil: FUTURE_ISO(24)
  },
  {
    id: "sfm-kettle-pro",
    title: "1.7L Precision Temperature Electric Gooseneck Kettle",
    dept: "Appliances",
    retailer: "Walmart",
    icon: "i-zap",
    price: 28,
    was: 68,
    sku: "774102944",
    upc: "040094917228",
    model: "GK-170S",
    age: "4h ago",
    verified: true,
    trackedCount: 147,
    scope: "national",
    condition: "Rollback clearance",
    truth: "Receipt verified · 59% off",
    terms: "Stainless steel interior, 1-degree temperature hold. Online fulfillment available.",
    history: { samples: 5, low: 28, high: 68, latest: 28 },
    displayUntil: FUTURE_ISO(19)
  },
  {
    id: "sfm-blower-40v",
    title: "40V Brushless Whisper-Series Cordless Leaf Blower",
    dept: "Outdoor",
    retailer: "Home Depot",
    icon: "i-leaf",
    price: 89,
    was: 179,
    sku: "1008114920",
    upc: "033287194025",
    model: "RY40480",
    age: "5h ago",
    verified: true,
    trackedCount: 230,
    scope: "national",
    condition: "End-of-season clearance",
    truth: "Observed price verified · 50% off",
    terms: "Tool-only SKU; compatible with existing 40V packs.",
    history: { samples: 8, low: 89, high: 179, latest: 89 },
    displayUntil: FUTURE_ISO(15)
  },
  {
    id: "sfm-torque-set",
    title: "72-Tooth Chrome Vanadium Metric & SAE Ratchet Socket Set (46-Pc)",
    dept: "Hardware",
    retailer: "Lowe's",
    icon: "i-sliders",
    price: 19,
    was: 49,
    sku: "501209841",
    upc: "099198851462",
    model: "KBT-46MS",
    age: "6h ago",
    verified: true,
    trackedCount: 274,
    scope: "national",
    condition: "Clearance · Online & pickup",
    truth: "Receipt verified · Under $20",
    terms: "Lifetime hand-tool replacement guarantee per manufacturer packaging.",
    history: { samples: 10, low: 19, high: 49, latest: 19 },
    displayUntil: FUTURE_ISO(26)
  },
  {
    id: "sfm-smart-lock",
    title: "Wi-Fi Deadbolt Keypad Smart Lock — Satin Nickel",
    dept: "Smart Home",
    retailer: "Home Depot",
    icon: "i-lock",
    price: null,
    was: 189,
    sku: "1009334120",
    upc: "043156091234",
    model: "SL-KP90",
    age: "7h ago",
    verified: false,
    trackedCount: 162,
    scope: "national",
    condition: "In-store clearance lead",
    truth: "Clearance tag sighted · Price not yet confirmed",
    terms: "Price omitted until confirmed receipt or verified tag upload is recorded.",
    history: { samples: 2, low: 129, high: 189, latest: null },
    displayUntil: FUTURE_ISO(12)
  },
  {
    id: "sfm-worklight",
    title: "4,000-Lumen Dual-Head Folding LED Tripod Work Light",
    dept: "Tools",
    retailer: "Home Depot",
    icon: "i-zap",
    price: 29,
    was: 79,
    sku: "1006429081",
    upc: "840014209911",
    model: "HL-4000T",
    age: "8h ago",
    verified: true,
    trackedCount: 205,
    scope: "national",
    condition: "Clearance markdown",
    truth: "Receipt verified · 63% off",
    terms: "Extends to 60 inches; IP54 weather-resistant housing.",
    history: { samples: 6, low: 29, high: 79, latest: 29 },
    displayUntil: FUTURE_ISO(21)
  }
];

const ZIP_FIXTURES = {
  "00501": {
    state: "covered",
    confirmedEmpty: false,
    coverageUntil: FUTURE_ISO(6),
    local: [
      {
        id: "loc-00501-north",
        title: "20V Brushless Oscillating Multi-Tool Bare Unit",
        dept: "Tools",
        retailer: "Home Depot",
        location: "North Branch (Sample)",
        icon: "i-wrench",
        price: 39,
        was: 129,
        sku: "1005541208",
        upc: "885911602112",
        model: "DCS354B",
        age: "40m ago",
        verified: true,
        trackedCount: 184,
        scope: "local",
        condition: "In-store clearance endcap",
        truth: "Local branch sample verified · Pickup only",
        terms: "North branch sample terms: clearance bay #4, original box required.",
        fulfillment: "pickup",
        history: { samples: 5, low: 39, high: 129, latest: 39 },
        displayUntil: FUTURE_ISO(5)
      },
      {
        id: "loc-00501-south",
        title: "20V Brushless Oscillating Multi-Tool Bare Unit",
        dept: "Tools",
        retailer: "Home Depot",
        location: "South Branch (Sample)",
        icon: "i-wrench",
        price: 49,
        was: 129,
        sku: "1005541208",
        upc: "885911602112",
        model: "DCS354B",
        age: "1h ago",
        verified: true,
        trackedCount: 184,
        scope: "local",
        condition: "Display & box clearance",
        truth: "Distinct branch price · Verify shelf tag",
        terms: "South branch sample terms: limit 1 per household, battery sold separately.",
        fulfillment: "pickup",
        history: { samples: 5, low: 39, high: 129, latest: 49 },
        displayUntil: FUTURE_ISO(4)
      }
    ]
  },
  "11373": {
    state: "local_coverage_unverified",
    confirmedEmpty: false,
    coverageUntil: FUTURE_ISO(6),
    local: []
  },
  "90210": {
    state: "partial_coverage",
    confirmedEmpty: false,
    coverageUntil: FUTURE_ISO(4),
    local: [
      {
        id: "loc-90210-west",
        title: "Compact Countertop Espresso & Frother Machine",
        dept: "Kitchen",
        retailer: "Target",
        location: "Westside Branch (Sample)",
        icon: "i-flame",
        price: 44,
        was: 119,
        sku: "89412011",
        upc: "050946920118",
        model: "CM-440",
        age: "2h ago",
        verified: false,
        trackedCount: 92,
        scope: "local",
        condition: "Partial local source",
        truth: "Partial coverage · Confirm in store",
        terms: "Observed on clearance aisle; some nearby branches not yet scanned.",
        fulfillment: "pickup",
        history: { samples: 4, low: 44, high: 119, latest: 44 },
        displayUntil: FUTURE_ISO(4)
      }
    ]
  },
  "00000": {
    state: "covered",
    confirmedEmpty: true,
    coverageUntil: FUTURE_ISO(6),
    local: []
  }
};

const PENNY_VAULT_ITEMS = [
  {
    id: "penny-led-strip",
    title: "24-Ft Smart RGBIC Outdoor Permanent Eaves Light Kit",
    dept: "Lighting",
    retailer: "Home Depot",
    icon: "i-zap",
    price: 0.01,
    was: 89.98,
    sku: "1009884122",
    upc: "840268914021",
    model: "HD-RGB24",
    age: "19m ago",
    verified: true,
    pennyCard: true,
    trackedCount: 628,
    scope: "penny",
    condition: "Penny Candidate · Receipt proof submitted",
    truth: "Receipt verified · 1¢ transaction confirmed",
    terms: "A receipt confirms only that past transaction—never current shelf availability.",
    history: { samples: 8, low: 0.01, high: 89.98, latest: 0.01 },
    displayUntil: FUTURE_ISO(12)
  },
  {
    id: "penny-faucet-pull",
    title: "Matte Black Single-Handle Pull-Down Kitchen Faucet",
    dept: "Plumbing",
    retailer: "Home Depot",
    icon: "i-sliders",
    price: 0.01,
    was: 149.00,
    sku: "1007419023",
    upc: "034449982104",
    model: "KF-902MB",
    age: "1h ago",
    verified: true,
    pennyCard: true,
    trackedCount: 495,
    scope: "penny",
    condition: "Penny Candidate · Overhead bay sighting",
    truth: "Receipt verified · Check top-stock SKU",
    terms: "Use the Code128B barcode sheet to verify exact SKU match on overhead cartons.",
    history: { samples: 6, low: 0.01, high: 149.00, latest: 0.01 },
    displayUntil: FUTURE_ISO(14)
  },
  {
    id: "penny-organizer",
    title: "Modular 18-Bin Pro Wall-Mount Parts Organizer",
    dept: "Storage",
    retailer: "Home Depot",
    icon: "i-box",
    price: 0.01,
    was: 34.97,
    sku: "1006128840",
    upc: "073149180225",
    model: "WO-18P",
    age: "3h ago",
    verified: false,
    pennyCard: true,
    trackedCount: 341,
    scope: "penny",
    condition: "Penny Lead · Pending second check",
    truth: "Shopper tip · Independent check pending",
    terms: "Single lead recorded. Verify price at checkout or scanner before claiming.",
    history: { samples: 3, low: 0.01, high: 34.97, latest: 0.01 },
    displayUntil: FUTURE_ISO(10)
  }
];

function resolveAuthorizedStoreReveal(itemId, isMember) {
  if (!isMember) return null;
  const map = {
    "penny-led-strip": [
      { store: "Sample Store #1204 (NY Metro)", observed: "2 units sighted on overhead pallet", age: "22m ago" },
      { store: "Sample Store #1218 (Queens)", observed: "Count unconfirmed (missing is not zero)", age: "1h ago" }
    ],
    "penny-faucet-pull": [
      { store: "Sample Store #1209 (Brooklyn)", observed: "1 receipt check logged", age: "1h ago" }
    ],
    "penny-organizer": [
      { store: "Sample Store #1252 (NJ)", observed: "Tag sighted · Quantity not observed", age: "3h ago" }
    ]
  };
  return map[itemId] || [{ store: "Authorized check", observed: "No store-level observations logged yet (missing is not zero).", age: "Now" }];
}

// ── 4. Application State ──
const STORAGE_SAVED = "sfm-design-g-saved-v1";
const STORAGE_TRACK = "sfm-design-g-track-v1";

function loadSet(key, fallback = []) {
  try {
    const raw = JSON.parse(localStorage.getItem(key) || "null");
    return new Set(Array.isArray(raw) ? raw : fallback);
  } catch {
    return new Set(fallback);
  }
}

const state = {
  view: "home",
  memberMode: false,
  heroIndex: 0,
  zip: "",
  zipData: null,
  zipTimer: null,
  zipEntries: [],
  activeDept: "All",
  homeFilter: "all",
  homeLimit: 8,
  clearanceSort: "fresh",
  savedOnly: false,
  searchQuery: "",
  cheaperQuery: "",
  savedIds: loadSet(STORAGE_SAVED, ["sfm-laser-level-92", "sfm-dewalt-20v"]),
  trackSkus: loadSet(STORAGE_TRACK, ["1008941120", "1007842190"]),
  activeItem: null,
  returnFocusEl: null
};

const byId = (id) => document.getElementById(id);

function persistSets() {
  try {
    localStorage.setItem(STORAGE_SAVED, JSON.stringify([...state.savedIds]));
    localStorage.setItem(STORAGE_TRACK, JSON.stringify([...state.trackSkus]));
  } catch {}
}

function formatMoney(value) {
  if (typeof value !== "number" || !Number.isFinite(value)) return null;
  return "$" + (value < 1 ? value.toFixed(2) : Number.isInteger(value) ? String(value) : value.toFixed(2));
}

function discountPct(item) {
  if (typeof item.price !== "number" || typeof item.was !== "number" || item.was <= item.price || item.was <= 0) return null;
  return Math.round(((item.was - item.price) / item.was) * 100);
}

function amazonUrlFor(term) {
  const q = String(term || "").trim();
  return `https://www.amazon.com/s?k=${encodeURIComponent(q)}&tag=mstep0a-20`;
}

function makeEl(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text != null) el.textContent = text;
  return el;
}

function makeSvgIcon(symbolId, cls = "sfm-icon") {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("class", cls);
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(ns, "use");
  use.setAttribute("href", "#" + symbolId);
  svg.append(use);
  return svg;
}

let toastTimer = null;
function showToast(message) {
  document.querySelector(".sfm-toast")?.remove();
  clearTimeout(toastTimer);
  const node = makeEl("div", "sfm-toast", message);
  node.setAttribute("role", "status");
  node.setAttribute("aria-live", "polite");
  document.body.append(node);
  toastTimer = setTimeout(() => node.remove(), 3400);
}

// ── 5. Theme Management ──
function syncThemeUI() {
  const dark = document.documentElement.dataset.theme === "dark";
  const useEl = byId("theme-icon-use")?.querySelector("use");
  if (useEl) useEl.setAttribute("href", dark ? "#i-sun" : "#i-moon");
  const stripLabel = byId("theme-strip-label");
  if (stripLabel) stripLabel.textContent = dark ? "Light Mode" : "Dark Mode";
  const stripSvg = byId("btn-theme-strip")?.querySelector("use");
  if (stripSvg) stripSvg.setAttribute("href", dark ? "#i-sun" : "#i-moon");
}

function toggleTheme() {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem("sfm-design-g-theme", next); } catch {}
  syncThemeUI();
  showToast(next === "dark" ? "Switched to Obsidian Slate (Dark)" : "Switched to Studio Alabaster (Light)");
}

// ── 6. Centralized Media Stage, Split-Baseline Pricing & Product Card Renderer ──
function buildMediaStage(item) {
  const stage = makeEl("div", "sfm-media-stage");
  const bg = makeEl("img", "sfm-media-stage__bg");
  bg.src = "./images/placeholder-deal.svg";
  bg.alt = "";
  bg.loading = "lazy";
  bg.decoding = "async";

  const glyph = makeEl("div", "sfm-media-stage__glyph");
  glyph.append(makeSvgIcon(item.icon || "i-tag", "sfm-icon sfm-icon--lg"));
  const tag = makeEl("span", "sfm-media-stage__sku", item.model || item.sku || item.dept);
  stage.append(bg, glyph, tag);
  return stage;
}

function buildSplitPriceBlock(item, pct, isMega) {
  const box = makeEl("div", "sfm-card__split-price");
  if (typeof item.price !== "number" || !Number.isFinite(item.price)) {
    box.append(makeEl("span", "sfm-card__price sfm-card__price--unknown", "Price not observed"));
    return box;
  }

  const main = makeEl("span", "sfm-card__price-main sfm-num");
  const cur = makeEl("span", "sfm-card__currency", "$");
  main.append(cur);

  if (Number.isInteger(item.price) && item.price >= 1) {
    main.append(document.createTextNode(String(item.price)));
  } else {
    const fixed = item.price.toFixed(2);
    const parts = fixed.split(".");
    main.append(
      document.createTextNode(parts[0]),
      makeEl("span", "sfm-card__cents", "." + parts[1])
    );
  }
  box.append(main);

  const meta = makeEl("span", "sfm-card__price-meta");
  const wasStr = formatMoney(item.was);
  if (wasStr && item.was > item.price) {
    meta.append(makeEl("span", "sfm-card__was sfm-num", `Was ${wasStr}`));
    const saveAmt = item.was - item.price;
    const deltaLabel = item.pennyCard
      ? "PENNY"
      : isMega && pct !== null
        ? `${pct}% OFF`
        : `Save $${saveAmt >= 10 ? Math.round(saveAmt) : saveAmt.toFixed(2)}`;
    meta.append(makeEl("span", "sfm-card__delta sfm-num", deltaLabel));
  } else if (item.pennyCard) {
    meta.append(makeEl("span", "sfm-card__delta", "PENNY"));
  }
  box.append(meta);
  return box;
}

function createDealCard(item) {
  const pct = discountPct(item);
  const isMega = !item.pennyCard && pct !== null && pct >= 90;
  const cls = "sfm-card" + (item.pennyCard ? " sfm-card--penny" : isMega ? " sfm-card--mega" : "");
  const card = makeEl("article", cls);

  const media = makeEl("div", "sfm-card__media");
  const mediaBtn = makeEl("button", "sfm-card__media-btn");
  mediaBtn.type = "button";
  mediaBtn.setAttribute("aria-label", `Quick view ${item.title}`);
  mediaBtn.append(buildMediaStage(item));
  mediaBtn.addEventListener("click", () => openQuickView(item, mediaBtn));
  media.append(mediaBtn);

  const floatLeft = makeEl("div", "sfm-card__float-left");
  if (item.pennyCard) {
    floatLeft.append(makeEl("span", "sfm-badge sfm-badge--penny-big sfm-num", "$0.01 · PENNY"));
  } else if (isMega) {
    floatLeft.append(makeEl("span", "sfm-badge sfm-badge--mega sfm-num", `${pct}% OFF`));
  } else if (pct !== null) {
    floatLeft.append(makeEl("span", "sfm-badge sfm-badge--signal sfm-num", `${pct}% OFF`));
  } else if (item.verified) {
    floatLeft.append(makeEl("span", "sfm-badge sfm-badge--verified", "VERIFIED"));
  }
  media.append(floatLeft);

  if (item.pennyCard) {
    media.append(makeEl("span", "sfm-card__hero-stamp", "PENNY LEAD"));
  } else if (isMega) {
    media.append(makeEl("span", "sfm-card__hero-stamp", "90%+ DROP"));
  }

  const floatRight = makeEl("div", "sfm-card__float-right");
  const isSaved = state.savedIds.has(item.id);
  const saveBtn = makeEl("button", "sfm-card__save");
  saveBtn.type = "button";
  saveBtn.setAttribute("aria-pressed", String(isSaved));
  saveBtn.setAttribute("aria-label", isSaved ? `Remove ${item.title} from saved` : `Save ${item.title}`);
  saveBtn.append(makeSvgIcon(item.pennyCard ? "i-crosshair" : "i-heart", "sfm-icon sfm-icon--sm"));
  saveBtn.addEventListener("click", () => toggleSaved(item));
  floatRight.append(saveBtn);
  media.append(floatRight);

  const body = makeEl("div", "sfm-card__body");
  const eyebrow = makeEl("div", "sfm-card__eyebrow");
  eyebrow.append(
    makeEl("span", "", [item.retailer, item.location || item.dept].filter(Boolean).join(" · ")),
    makeEl("span", "sfm-num", item.age || "")
  );
  body.append(eyebrow);

  const titleWrap = makeEl("h3", "sfm-card__title");
  const titleBtn = makeEl("button", "sfm-card__title-btn", item.title);
  titleBtn.type = "button";
  titleBtn.addEventListener("click", () => openQuickView(item, titleBtn));
  titleWrap.append(titleBtn);
  body.append(titleWrap);

  body.append(buildSplitPriceBlock(item, pct, isMega));

  const truth = makeEl("div", "sfm-card__truth" + (item.verified ? " sfm-card__truth--verified" : ""));
  truth.append(makeSvgIcon(item.verified ? "i-shield" : "i-receipt", "sfm-icon sfm-icon--sm"));
  truth.append(makeEl("span", "", item.truth || item.condition || "Observed listing"));
  body.append(truth);

  const footer = makeEl("div", "sfm-card__footer");
  const qvBtn = makeEl("button", "sfm-card__qv", "Quick View");
  qvBtn.type = "button";
  qvBtn.addEventListener("click", () => openQuickView(item, qvBtn));

  const codeBtn = makeEl("button", "sfm-card__tool");
  codeBtn.type = "button";
  codeBtn.title = `Scan SKU ${item.sku}`;
  codeBtn.setAttribute("aria-label", `Show scannable barcode for ${item.title}`);
  codeBtn.append(makeSvgIcon("i-barcode", "sfm-icon sfm-icon--sm"));
  codeBtn.addEventListener("click", () => openBarcodeSheet(item, codeBtn));

  const proofBtn = makeEl("button", "sfm-card__tool");
  proofBtn.type = "button";
  proofBtn.title = "Inspect evidence & price history";
  proofBtn.setAttribute("aria-label", `Inspect evidence for ${item.title}`);
  proofBtn.append(makeSvgIcon("i-shield", "sfm-icon sfm-icon--sm"));
  proofBtn.addEventListener("click", () => openQuickView(item, proofBtn));

  const amzLink = makeEl("a", "sfm-card__tool");
  amzLink.href = amazonUrlFor(item.model || item.title);
  amzLink.target = "_blank";
  amzLink.rel = "sponsored noopener noreferrer";
  amzLink.title = "Check Amazon price (affiliate link)";
  amzLink.setAttribute("aria-label", `Check Amazon price for ${item.title}, affiliate link`);
  amzLink.append(makeSvgIcon("i-external", "sfm-icon sfm-icon--sm"));

  footer.append(qvBtn, codeBtn, proofBtn, amzLink);
  body.append(footer);
  card.append(media, body);
  return card;
}

// ── 7. Editorial Hero + Deal of the Day + 3-Column Compact Rail ──
const SPOTLIGHT_ITEMS = PUBLIC_DEALS.filter(d => d.spotlight);
const DOTD_ITEM = PUBLIC_DEALS.find(d => d.dotd) || PUBLIC_DEALS[0];

function renderHero() {
  const item = SPOTLIGHT_ITEMS[state.heroIndex % SPOTLIGHT_ITEMS.length];
  if (!item) return;

  const badges = byId("hero-badges");
  badges.replaceChildren();
  const pct = discountPct(item);
  if (pct !== null) {
    badges.append(makeEl("span", pct >= 90 ? "sfm-badge sfm-badge--mega sfm-num" : "sfm-badge sfm-badge--signal sfm-num", `${pct}% OFF · FEATURED DROP`));
  }
  badges.append(makeEl("span", "sfm-badge sfm-badge--verified", "Receipt Verified"));
  badges.append(makeEl("span", "sfm-badge sfm-badge--volume", item.dept));

  byId("hero-title").textContent = item.spotlightHeadline || item.title;
  byId("hero-sub").textContent = `${item.title} · ${item.retailer}`;
  byId("hero-price").textContent = formatMoney(item.price) || "Price not observed";
  byId("hero-was").textContent = formatMoney(item.was) || "";
  const save = (typeof item.price === "number" && typeof item.was === "number") ? item.was - item.price : null;
  byId("hero-save").textContent = save ? `Save $${save >= 10 && Number.isInteger(save) ? Math.round(save) : save.toFixed(2)}` : "";
  byId("hero-retailer").textContent = `${item.retailer} · ${item.age}`;
  byId("hero-sku").textContent = `SKU ${item.sku}`;

  byId("hero-art").replaceChildren(buildMediaStage(item));
  byId("hero-amazon-btn").href = amazonUrlFor(item.model || item.title);

  const dots = byId("hero-dots");
  dots.replaceChildren();
  SPOTLIGHT_ITEMS.forEach((slide, idx) => {
    const dot = makeEl("button", "sfm-dot");
    dot.type = "button";
    dot.setAttribute("aria-pressed", String(idx === state.heroIndex));
    dot.setAttribute("aria-label", `Show featured deal ${idx + 1}: ${slide.title}`);
    dot.addEventListener("click", () => { state.heroIndex = idx; renderHero(); });
    dots.append(dot);
  });
}

function renderDotd() {
  if (!DOTD_ITEM) return;
  const pct = discountPct(DOTD_ITEM);
  byId("dotd-pct").textContent = pct !== null ? `${pct}% OFF` : "FEATURED";
  byId("dotd-media").replaceChildren(buildMediaStage(DOTD_ITEM));
  byId("dotd-heading").textContent = DOTD_ITEM.title;
  byId("dotd-price").textContent = formatMoney(DOTD_ITEM.price) || "Price not observed";
  byId("dotd-was").textContent = formatMoney(DOTD_ITEM.was) || "";
  const save = (typeof DOTD_ITEM.price === "number" && typeof DOTD_ITEM.was === "number") ? DOTD_ITEM.was - DOTD_ITEM.price : null;
  byId("dotd-save").textContent = save ? `Save $${Math.round(save)}` : "";
  byId("dotd-tracked").textContent = `${DOTD_ITEM.trackedCount || 0} watching`;
}

function renderMiniRow(item) {
  const btn = makeEl("button", "sfm-mini-row");
  btn.type = "button";
  const thumb = makeEl("span", "sfm-mini-row__thumb");
  thumb.append(makeSvgIcon(item.icon || "i-tag", "sfm-icon"));

  const copy = makeEl("span", "");
  copy.append(
    makeEl("span", "sfm-mini-row__title", item.title),
    makeEl("span", "sfm-mini-row__meta", `${item.retailer} · ${item.age}`)
  );

  const priceWrap = makeEl("span", "sfm-mini-row__price sfm-num");
  priceWrap.textContent = formatMoney(item.price) || "TBD";
  const wasStr = formatMoney(item.was);
  if (wasStr && typeof item.price === "number" && item.was > item.price) {
    priceWrap.append(makeEl("span", "sfm-mini-row__was sfm-num", wasStr));
  }

  btn.append(thumb, copy, priceWrap);
  btn.addEventListener("click", () => openQuickView(item, btn));
  return btn;
}

function renderTriRail() {
  const fresh = PUBLIC_DEALS.slice(0, 3);
  const tracked = [...PUBLIC_DEALS].sort((a, b) => (b.trackedCount || 0) - (a.trackedCount || 0)).slice(0, 3);
  const under30 = PUBLIC_DEALS.filter(i => i.verified && typeof i.price === "number" && i.price < 30).slice(0, 3);

  const pairs = [
    ["tri-fresh", fresh],
    ["tri-tracked", tracked],
    ["tri-under30", under30]
  ];
  pairs.forEach(([id, items]) => {
    const host = byId(id);
    if (!host) return;
    host.replaceChildren();
    items.forEach(item => host.append(renderMiniRow(item)));
  });
}

// ── 8. ZIP Coverage Pulse & Local Shelf ──
function setShelfMessage(scope, message) {
  const prompt = byId(scope + "-prompt");
  const note = byId(scope + "-note");
  if (!prompt || !note) return;
  prompt.hidden = message !== undefined;
  note.hidden = !message;
  note.textContent = message || "";
}

function evaluateZipCoverage() {
  clearTimeout(state.zipTimer);
  const badge = byId("zip-coverage-badge");
  const status = byId("zip-status");

  if (!state.zipData) {
    byId("local-deals").replaceChildren();
    setShelfMessage("local", undefined);
    badge.className = "sfm-badge sfm-badge--neutral";
    badge.textContent = "Ready";
    status.dataset.tone = "";
    status.textContent = "Enter a 5-digit ZIP to verify local coverage or browse nationwide clearance below.";
    byId("header-zip-label").textContent = "Set ZIP";
    return;
  }

  const now = Date.now();
  const result = plan(state.zipData, state.zipEntries, now);
  const visibleLocal = state.zipEntries.some((entry, i) => entry.scope === "local" && result.visible[i]);

  state.zipEntries.forEach((entry, i) => {
    if (entry.node) entry.node.hidden = !result.visible[i];
  });

  const summaryMap = {
    unverified: `Local coverage isn't verified for ZIP ${state.zip}.`,
    expired: `Local coverage for ZIP ${state.zip} expired. Search again to refresh.`,
    partial: `Local coverage for ZIP ${state.zip} is partial. Some offers may be missing.`,
    verified: `Local coverage verified for ZIP ${state.zip} in this sample.`,
    empty: `No current local offers in checked sources for ZIP ${state.zip}.`,
    unconfirmed: `Local offers for ZIP ${state.zip} couldn't be confirmed. Search again to refresh.`
  };

  const badgeMap = {
    verified: ["sfm-badge sfm-badge--verified", "Verified"],
    partial: ["sfm-badge sfm-badge--warning", "Partial"],
    empty: ["sfm-badge sfm-badge--neutral", "Confirmed Empty"],
    unverified: ["sfm-badge sfm-badge--neutral", "Unverified"],
    expired: ["sfm-badge sfm-badge--warning", "Expired"],
    unconfirmed: ["sfm-badge sfm-badge--neutral", "Unconfirmed"]
  };

  const [bCls, bText] = badgeMap[result.coverage] || ["sfm-badge sfm-badge--neutral", "Ready"];
  badge.className = bCls;
  badge.textContent = bText;

  const summary = summaryMap[result.coverage];
  setShelfMessage("local", visibleLocal ? "" : summary);
  status.dataset.tone = result.coverage === "verified" ? "verified" : (result.coverage === "partial" || result.coverage === "expired" ? "warning" : "");
  status.textContent = summary + (!visibleLocal && result.national ? " Showing verified nationwide deals below." : "");
  byId("header-zip-label").textContent = state.zip;

  if (result.nextAt !== null) {
    state.zipTimer = setTimeout(evaluateZipCoverage, Math.max(1000, Math.min(result.nextAt - now, 2147483647)));
  }
}

function submitZipLookup(rawZip) {
  const input = byId("zip");
  const status = byId("zip-status");
  const value = String(rawZip || "").trim();
  input.value = value;

  if (!/^[0-9]{5}$/.test(value)) {
    input.setAttribute("aria-invalid", "true");
    status.dataset.tone = "error";
    status.textContent = "Enter a valid five-digit ZIP code (e.g. 00501 or 11373).";
    state.zipData = null;
    state.zipEntries = [];
    byId("local-deals").replaceChildren();
    setShelfMessage("local", undefined);
    input.focus();
    return;
  }

  input.removeAttribute("aria-invalid");
  state.zip = value;
  const fixture = ZIP_FIXTURES[value] || {
    state: "local_coverage_unverified",
    confirmedEmpty: false,
    coverageUntil: FUTURE_ISO(6),
    local: []
  };

  state.zipData = fixture;
  const localHost = byId("local-deals");
  localHost.replaceChildren();
  state.zipEntries = [];

  for (const row of fixture.local) {
    const node = createDealCard(row);
    localHost.append(node);
    state.zipEntries.push({ scope: "local", deadline: Date.parse(row.displayUntil), node });
  }
  for (const row of PUBLIC_DEALS) {
    state.zipEntries.push({ scope: "national", deadline: Date.parse(row.displayUntil), node: null });
  }

  evaluateZipCoverage();
}

// ── 9. Department Rail & All-20 Drawer ──
function renderDepartments() {
  const rail = byId("dept-rail");
  rail.replaceChildren();
  FEATURED_DEPTS.forEach(d => {
    const count = PUBLIC_DEALS.filter(item => item.dept === d.name).length;
    const btn = makeEl("button", "sfm-dept-tile");
    btn.type = "button";
    btn.setAttribute("aria-pressed", String(state.activeDept === d.name));
    const iconBox = makeEl("span", "sfm-dept-tile__icon");
    iconBox.append(makeSvgIcon(d.icon, "sfm-icon"));
    btn.append(
      iconBox,
      makeEl("span", "sfm-dept-tile__name", d.name),
      makeEl("span", "sfm-dept-tile__count sfm-num", `${count} ${count === 1 ? "drop" : "drops"}`)
    );
    btn.addEventListener("click", () => {
      state.activeDept = state.activeDept === d.name ? "All" : d.name;
      state.savedOnly = false;
      renderDepartments();
      renderHomeDeals();
      if (state.view === "clearance") renderClearanceView();
      byId("nationwide")?.scrollIntoView({ behavior: "smooth", block: "start" });
    });
    rail.append(btn);
  });

  const list = byId("all-depts-list");
  list.replaceChildren();
  ["All", ...ALL_DEPARTMENTS].forEach(name => {
    const btn = makeEl("button", "sfm-dept-item");
    btn.type = "button";
    btn.setAttribute("aria-pressed", String(state.activeDept === name));
    const count = name === "All" ? PUBLIC_DEALS.length : PUBLIC_DEALS.filter(i => i.dept === name).length;
    btn.append(makeEl("span", "", name === "All" ? "All Departments" : name), makeEl("span", "sfm-muted sfm-num", String(count)));
    btn.addEventListener("click", () => {
      state.activeDept = name;
      state.savedOnly = false;
      closeOverlays();
      renderDepartments();
      renderHomeDeals();
      switchView("clearance");
    });
    list.append(btn);
  });
}

// ── 10. Deal Filtering, Active Filter Overview (Baymard), & Clearance View ──
function getFilteredPublicDeals() {
  let rows = [...PUBLIC_DEALS];
  if (state.savedOnly) rows = rows.filter(i => state.savedIds.has(i.id));
  if (state.activeDept !== "All") rows = rows.filter(i => i.dept === state.activeDept);
  if (state.searchQuery) {
    const terms = state.searchQuery.toLowerCase().split(/\s+/).filter(Boolean);
    rows = rows.filter(i => {
      const hay = [i.title, i.dept, i.retailer, i.sku, i.upc, i.model, i.condition].join(" ").toLowerCase();
      return terms.every(t => hay.includes(t));
    });
  }
  return rows;
}

function renderActiveFilters() {
  const host = byId("home-active-filters");
  if (!host) return;
  host.replaceChildren();
  const pills = [];
  if (state.activeDept !== "All") pills.push(`Department: ${state.activeDept}`);
  if (state.savedOnly) pills.push("Saved items only");
  if (state.searchQuery) pills.push(`Query: “${state.searchQuery}”`);

  if (!pills.length) {
    host.hidden = true;
    return;
  }
  host.hidden = false;
  pills.forEach(text => host.append(makeEl("span", "sfm-filter-pill", text)));
  const clearBtn = makeEl("button", "sfm-btn sfm-btn--ghost sfm-btn--sm", "Clear all");
  clearBtn.type = "button";
  clearBtn.addEventListener("click", () => {
    state.activeDept = "All";
    state.savedOnly = false;
    state.searchQuery = "";
    byId("omni-input").value = "";
    syncHeaderCounters();
    renderDepartments();
    renderHomeDeals();
  });
  host.append(clearBtn);
}

function renderHomeDeals() {
  renderActiveFilters();
  let rows = getFilteredPublicDeals();
  if (state.homeFilter === "biggest") {
    rows = rows.filter(i => discountPct(i) !== null).sort((a, b) => (discountPct(b) || 0) - (discountPct(a) || 0));
  } else if (state.homeFilter === "under30") {
    rows = rows.filter(i => typeof i.price === "number" && i.price < 30);
  } else if (state.homeFilter === "verified") {
    rows = rows.filter(i => i.verified);
  } else if (state.homeFilter === "tracked") {
    rows = [...rows].sort((a, b) => (b.trackedCount || 0) - (a.trackedCount || 0));
  }

  const host = byId("national-deals");
  host.replaceChildren();
  const visible = rows.slice(0, state.homeLimit);
  visible.forEach(item => host.append(createDealCard(item)));

  const heading = byId("national-heading-text");
  heading.textContent = state.savedOnly
    ? "Saved items on this device"
    : state.activeDept !== "All"
      ? `${state.activeDept} clearance & drops`
      : "Nationwide & biggest % off";

  const note = byId("national-note");
  if (rows.length === 0) {
    note.hidden = false;
    note.textContent = state.savedOnly
      ? "No saved items match yet. Tap the heart icon on any deal card to keep it here."
      : "No matching public deals for the current filter. Try switching departments or clearing your filter.";
  } else {
    note.hidden = true;
  }

  const moreBtn = byId("btn-show-more");
  const countNote = byId("home-count-note");
  moreBtn.hidden = visible.length >= rows.length;
  countNote.textContent = rows.length ? `Showing ${visible.length} of ${rows.length} public sample deals` : "";

  document.querySelectorAll("#home-filter-tabs .sfm-tab").forEach(btn => {
    btn.setAttribute("aria-pressed", String(btn.dataset.filter === state.homeFilter));
  });
}

function renderClearanceView() {
  let rows = getFilteredPublicDeals();
  if (state.clearanceSort === "discount") {
    rows.sort((a, b) => (discountPct(b) || -1) - (discountPct(a) || -1));
  } else if (state.clearanceSort === "price_asc") {
    rows.sort((a, b) => (typeof a.price === "number" ? a.price : 999999) - (typeof b.price === "number" ? b.price : 999999));
  } else if (state.clearanceSort === "tracked") {
    rows.sort((a, b) => (b.trackedCount || 0) - (a.trackedCount || 0));
  }

  const grid = byId("clearance-grid");
  grid.replaceChildren();
  rows.forEach(item => grid.append(createDealCard(item)));

  const hasFilter = state.activeDept !== "All" || Boolean(state.searchQuery) || state.savedOnly;
  byId("btn-clear-filters").hidden = !hasFilter;
  byId("clearance-count").textContent = `${rows.length} ${rows.length === 1 ? "result" : "results"}` + (state.activeDept !== "All" ? ` · ${state.activeDept}` : "") + (state.searchQuery ? ` · “${state.searchQuery}”` : "");

  document.querySelectorAll("#clearance-sort-tabs .sfm-tab").forEach(btn => {
    btn.setAttribute("aria-pressed", String(btn.dataset.sort === state.clearanceSort));
  });
}

// ── 11. Is It Cheaper? View ──
function renderCheaperView() {
  const q = state.cheaperQuery.trim();
  const input = byId("cheaper-input");
  if (input && input.value !== q) input.value = q;

  const amzHost = byId("cheaper-amazon-host");
  const grid = byId("cheaper-grid");
  const status = byId("cheaper-status");
  amzHost.replaceChildren();
  grid.replaceChildren();

  if (!q) {
    status.textContent = "Enter an exact SKU, UPC, model, or product name to inspect captured price history and compare on Amazon.";
    PUBLIC_DEALS.slice(0, 4).forEach(item => grid.append(createDealCard(item)));
    return;
  }

  const terms = q.toLowerCase().split(/\s+/).filter(Boolean);
  const matches = [...PUBLIC_DEALS, ...(state.memberMode ? PENNY_VAULT_ITEMS : [])].filter(item => {
    const hay = [item.title, item.dept, item.retailer, item.sku, item.upc, item.model].join(" ").toLowerCase();
    return terms.every(t => hay.includes(t));
  });

  const amzCard = makeEl("section", "sfm-panel");
  const top = makeEl("div", "");
  top.style.cssText = "display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap";
  const copyWrap = makeEl("div", "");
  copyWrap.append(
    makeEl("span", "sfm-kicker", "Available at Amazon · Direct Comparison"),
    makeEl("h2", "sfm-section__title", `Check Amazon for “${q}”`),
    makeEl("p", "sfm-muted", "Compare live Amazon pricing, delivery options, and seller ratings side by side.")
  );
  const amzBtn = makeEl("a", "sfm-btn sfm-btn--primary", "Shop on Amazon ↗");
  amzBtn.href = amazonUrlFor(q);
  amzBtn.target = "_blank";
  amzBtn.rel = "sponsored noopener noreferrer";
  top.append(copyWrap, amzBtn);
  const candor = makeEl("p", "sfm-affiliate-note", "Paid link: SavingsFor.Me may earn a commission from qualifying Amazon purchases. SavingsFor.Me has not checked Amazon's live price.");
  candor.style.marginTop = "0";
  amzCard.append(top, candor);
  amzHost.append(amzCard);

  matches.forEach(item => grid.append(createDealCard(item)));
  status.textContent = matches.length
    ? `${matches.length} SavingsFor.Me ${matches.length === 1 ? "match" : "matches"} found for “${q}”. Amazon comparison ready below.`
    : `No SavingsFor.Me record yet for “${q}”. Use the tagged Amazon check below to inspect live pricing.`;
}

// ── 12. Penny Vault & Profile Views ──
function renderPennyVaultView() {
  byId("penny-locked-view").hidden = state.memberMode;
  byId("penny-member-view").hidden = !state.memberMode;
  if (!state.memberMode) return;
  const grid = byId("penny-grid");
  grid.replaceChildren();
  PENNY_VAULT_ITEMS.forEach(item => grid.append(createDealCard(item)));
}

function renderProfileView() {
  byId("profile-avatar").textContent = state.memberMode ? "M" : "G";
  byId("profile-tier-badge").textContent = state.memberMode ? "Tracker · Member Preview" : "Guest Preview";
  byId("profile-name").textContent = state.memberMode ? "Member Preview (MStep)" : "Sign in to load your profile";
  byId("profile-auth-cta").textContent = state.memberMode ? "Switch to Guest Mode" : "Sign In / Preview Member";

  byId("kpi-finds").textContent = state.memberMode ? "14" : "—";
  byId("kpi-points").textContent = state.memberMode ? "1,240" : "—";
  byId("kpi-checks").textContent = state.memberMode ? "9" : "—";
  byId("kpi-tracked").textContent = String(state.savedIds.size + state.trackSkus.size);

  const ladder = byId("rank-ladder");
  ladder.replaceChildren();
  RANK_LADDER.forEach(step => {
    const card = makeEl("div", "sfm-rank-step");
    if (state.memberMode && step.tier === "Tracker") card.dataset.current = "true";
    card.append(
      makeEl("strong", "", step.tier),
      makeEl("small", "", step.req),
      makeEl("small", "", step.perk)
    );
    ladder.append(card);
  });

  const slotGrid = byId("track-slot-grid");
  slotGrid.replaceChildren();
  const skus = [...state.trackSkus];
  const maxSlots = 6;
  byId("track-slot-badge").textContent = `${skus.length} / ${maxSlots} slots`;

  for (let i = 0; i < maxSlots; i += 1) {
    const sku = skus[i];
    if (sku) {
      const known = [...PUBLIC_DEALS, ...PENNY_VAULT_ITEMS].find(d => d.sku === sku);
      const slot = makeEl("article", "sfm-slot");
      const head = makeEl("div", "");
      head.style.cssText = "display:flex;justify-content:space-between;align-items:center";
      head.append(makeEl("span", "sfm-badge sfm-badge--neutral sfm-num", `Slot ${i + 1}`), makeEl("span", "sfm-muted sfm-num", `SKU ${sku}`));
      const title = makeEl("strong", "", known ? known.title : `Tracked SKU ${sku}`);
      title.style.fontSize = "14px";
      const actions = makeEl("div", "");
      actions.style.cssText = "display:flex;gap:6px;margin-top:auto";
      const scanBtn = makeEl("button", "sfm-btn sfm-btn--sm", "Barcode");
      scanBtn.type = "button";
      scanBtn.addEventListener("click", () => openBarcodeSheet({ title: known ? known.title : `Tracked SKU`, sku }, scanBtn));
      const rmBtn = makeEl("button", "sfm-btn sfm-btn--ghost sfm-btn--sm", "Remove");
      rmBtn.type = "button";
      rmBtn.addEventListener("click", () => {
        state.trackSkus.delete(sku);
        persistSets();
        renderProfileView();
        showToast(`Removed SKU ${sku} from Track Inventory`);
      });
      actions.append(scanBtn, rmBtn);
      slot.append(head, title, actions);
      slotGrid.append(slot);
    } else {
      const empty = makeEl("div", "sfm-slot sfm-slot--empty");
      empty.append(makeEl("span", "sfm-num", `Slot ${i + 1} · Open`), makeEl("small", "", "Add an exact SKU to track"));
      slotGrid.append(empty);
    }
  }
}

function renderGuideLeaderboard() {
  const host = byId("leaderboard-host");
  host.replaceChildren();
  LEADERBOARD_SAMPLES.forEach((row, idx) => {
    const box = makeEl("div", "sfm-kv");
    box.append(
      makeEl("span", "sfm-num", `#${idx + 1} · ${row.events}`),
      makeEl("strong", "", `${row.handle} — ${row.saved}`)
    );
    host.append(box);
  });
}

// ── 13. Saved / Member State Sync ──
function syncHeaderCounters() {
  const savedBtn = byId("btn-saved-filter");
  byId("saved-count").textContent = String(state.savedIds.size);
  savedBtn.setAttribute("aria-pressed", String(state.savedOnly));

  const memBtn = byId("btn-member-sim");
  memBtn.setAttribute("aria-pressed", String(state.memberMode));
  byId("member-sim-label").textContent = state.memberMode ? "Member Mode On" : "Guest Mode";
  byId("header-avatar").textContent = state.memberMode ? "M" : "G";
  byId("header-account-label").textContent = state.memberMode ? "Me" : "Sign In";
  byId("btn-vault-cta").textContent = state.memberMode ? "Open Penny Vault" : "Unlock Penny Vault";
  byId("btn-auth-toggle-member").textContent = state.memberMode ? "Switch back to Guest Mode" : "Enable Member Preview Mode";
  const badge = byId("menu-msg-badge");
  if (badge) badge.hidden = !state.memberMode;
}

function toggleSaved(item) {
  if (state.savedIds.has(item.id)) {
    state.savedIds.delete(item.id);
    showToast("Removed from saved");
  } else {
    state.savedIds.add(item.id);
    showToast(item.pennyCard ? "Pinned to Hunts & Saved" : "Saved on this device");
  }
  persistSets();
  syncHeaderCounters();
  renderHomeDeals();
  if (state.view === "clearance") renderClearanceView();
  if (state.view === "penny") renderPennyVaultView();
  if (state.view === "profile") renderProfileView();
}

function toggleMemberMode(nextValue) {
  state.memberMode = typeof nextValue === "boolean" ? nextValue : !state.memberMode;
  syncHeaderCounters();
  renderPennyVaultView();
  renderProfileView();
  if (state.activeItem && !byId("qv-scrim").hidden) {
    renderQuickViewBody(state.activeItem);
  }
  showToast(state.memberMode ? "Member Preview enabled — Penny Vault & Authorized Reveal ready" : "Switched to Guest Mode — member data concealed");
}

// ── 14. Multi-Volume Router (Drives data-volume on <html>) ──
function switchView(name) {
  const valid = ["home", "clearance", "cheaper", "penny", "profile", "guide"];
  state.view = valid.includes(name) ? name : "home";

  document.documentElement.dataset.volume = state.view;
  const volLabel = byId("volume-strip-name");
  if (volLabel) volLabel.textContent = VOLUME_LABELS[state.view] || "Volume 1: Home";

  document.querySelectorAll("[data-view]").forEach(el => {
    el.hidden = el.dataset.view !== state.view;
  });
  document.querySelectorAll("[data-nav]").forEach(btn => {
    if (btn.dataset.nav === state.view) btn.setAttribute("aria-current", "page");
    else btn.removeAttribute("aria-current");
  });

  if (state.view === "home") renderHomeDeals();
  if (state.view === "clearance") renderClearanceView();
  if (state.view === "cheaper") renderCheaperView();
  if (state.view === "penny") renderPennyVaultView();
  if (state.view === "profile") renderProfileView();
  if (state.view === "guide") renderGuideLeaderboard();

  window.scrollTo({ top: 0, behavior: "instant" });
}

// ── 15. Overlays: Full Site Menu, Quick View, Code128B Barcode Sheet, Departments, Capture, Auth ──
function closeOverlays() {
  ["menu-scrim", "qv-scrim", "dept-scrim", "barcode-scrim", "capture-scrim", "auth-scrim"].forEach(id => {
    const el = byId(id);
    if (el) el.hidden = true;
  });
  byId("btn-open-menu")?.setAttribute("aria-expanded", "false");
  byId("btn-open-depts")?.setAttribute("aria-expanded", "false");
  if (state.returnFocusEl?.isConnected) {
    state.returnFocusEl.focus({ preventScroll: true });
    state.returnFocusEl = null;
  }
}

function renderQuickViewBody(item) {
  byId("qv-kicker").textContent = `${item.retailer} · ${item.dept}`;
  byId("qv-title").textContent = item.title;

  const body = byId("qv-body");
  body.replaceChildren();

  const stage = makeEl("div", "");
  stage.style.height = "190px";
  stage.append(buildMediaStage(item));
  body.append(stage);

  const priceWrap = makeEl("div", "sfm-card__price-row");
  const nowStr = formatMoney(item.price);
  if (nowStr) {
    const p = makeEl("span", "sfm-card__price sfm-num", nowStr);
    p.style.fontSize = "2rem";
    priceWrap.append(p);
    const wasStr = formatMoney(item.was);
    if (wasStr && item.was > item.price) {
      priceWrap.append(makeEl("span", "sfm-card__was sfm-num", wasStr));
      const pct = discountPct(item);
      if (item.pennyCard) {
        priceWrap.append(makeEl("span", "sfm-badge sfm-badge--penny-big sfm-num", "$0.01 · PENNY"));
      } else if (pct !== null) {
        priceWrap.append(makeEl("span", pct >= 90 ? "sfm-badge sfm-badge--mega sfm-num" : "sfm-badge sfm-badge--signal sfm-num", `${pct}% OFF`));
      }
    }
  } else {
    priceWrap.append(makeEl("span", "sfm-card__price sfm-card__price--unknown", "Price not observed"));
  }
  body.append(priceWrap);

  const kv = makeEl("div", "sfm-kv-grid");
  const specs = [
    ["Retailer SKU", item.sku || "Not recorded"],
    ["UPC", item.upc || "Not recorded"],
    ["Model", item.model || "Not recorded"],
    ["Observed", item.age || "Current sample"]
  ];
  specs.forEach(([k, v]) => {
    const cell = makeEl("div", "sfm-kv");
    cell.append(makeEl("span", "", k), makeEl("strong", "sfm-num", v));
    kv.append(cell);
  });
  body.append(kv);

  if (item.history) {
    const hBox = makeEl("div", "sfm-kv");
    hBox.append(
      makeEl("span", "", `Captured Price History (${item.history.samples} observations)`),
      makeEl("strong", "sfm-num", `Low ${formatMoney(item.history.low) || "—"} · High ${formatMoney(item.history.high) || "—"} · Latest ${formatMoney(item.history.latest) || "Unconfirmed"}`)
    );
    body.append(hBox);
  }

  const evBox = makeEl("div", "sfm-kv");
  evBox.append(
    makeEl("span", "", "Evidence & Terms"),
    makeEl("strong", "", item.truth || item.condition || "Observed"),
    makeEl("p", "sfm-muted", item.terms || "Confirm exact item identity and store pricing in person.")
  );
  body.append(evBox);

  if (item.pennyCard) {
    const pBox = makeEl("div", "sfm-protected-box");
    pBox.append(makeEl("span", "sfm-kicker", "Protected Store Observations (Authorized Demand Only)"));
    const revealHost = makeEl("div", "");
    revealHost.style.cssText = "display:grid;gap:8px";

    if (!state.memberMode) {
      revealHost.append(makeEl("p", "sfm-muted", "Store numbers and observed quantities are concealed for signed-out visitors."));
      const signBtn = makeEl("button", "sfm-btn sfm-btn--vault sfm-btn--sm", "Enable Member Preview to reveal");
      signBtn.type = "button";
      signBtn.addEventListener("click", () => toggleMemberMode(true));
      revealHost.append(signBtn);
    } else {
      const revealBtn = makeEl("button", "sfm-btn sfm-btn--vault sfm-btn--sm", "Reveal authorized store leads");
      revealBtn.type = "button";
      revealBtn.addEventListener("click", () => {
        const rows = resolveAuthorizedStoreReveal(item.id, state.memberMode);
        revealHost.replaceChildren();
        rows.forEach(r => {
          const line = makeEl("div", "sfm-kv");
          line.append(makeEl("span", "", `${r.store} · ${r.age}`), makeEl("strong", "", r.observed));
          revealHost.append(line);
        });
      });
      revealHost.append(revealBtn);
    }
    pBox.append(revealHost);
    body.append(pBox);
  }

  const foot = byId("qv-foot");
  foot.replaceChildren();

  const barcodeBtn = makeEl("button", "sfm-btn sfm-btn--dark", "Scan Barcode");
  barcodeBtn.type = "button";
  barcodeBtn.prepend(makeSvgIcon("i-barcode", "sfm-icon sfm-icon--sm"));
  barcodeBtn.addEventListener("click", () => openBarcodeSheet(item, barcodeBtn));

  const saveBtn = makeEl("button", "sfm-btn", state.savedIds.has(item.id) ? "Saved ✓" : "Save / Hunt");
  saveBtn.type = "button";
  saveBtn.addEventListener("click", () => {
    toggleSaved(item);
    saveBtn.textContent = state.savedIds.has(item.id) ? "Saved ✓" : "Save / Hunt";
  });

  const amzBtn = makeEl("a", "sfm-btn sfm-btn--primary", "Check Amazon ↗");
  amzBtn.href = amazonUrlFor(item.model || item.title);
  amzBtn.target = "_blank";
  amzBtn.rel = "sponsored noopener noreferrer";

  foot.append(barcodeBtn, saveBtn, amzBtn);
}

function openQuickView(item, triggerEl) {
  state.activeItem = item;
  state.returnFocusEl = triggerEl || document.activeElement;
  renderQuickViewBody(item);
  byId("qv-scrim").hidden = false;
  byId("qv-close").focus({ preventScroll: true });
}

function openBarcodeSheet(item, triggerEl) {
  state.returnFocusEl = triggerEl || document.activeElement;
  const host = byId("barcode-output");
  host.replaceChildren();
  const code = item.sku || item.upc || "1007842190";
  const svg = createCode128SvgElement(code, "SKU");
  if (svg) host.append(svg);

  const brandFoot = makeEl("div", "sfm-barcode-brand");
  const mark = makeEl("img", "");
  mark.src = "./images/brand-mark.svg";
  mark.alt = "";
  mark.width = 22;
  mark.height = 22;
  brandFoot.append(mark, makeEl("span", "", "SavingsFor.Me · Store Scanner Code128B"));

  host.append(
    makeEl("div", "sfm-barcode-code", `SKU ${code}`),
    makeEl("strong", "", item.title || "Store scan barcode"),
    brandFoot
  );
  byId("barcode-scrim").hidden = false;
  byId("barcode-close").focus({ preventScroll: true });
}

function openCaptureModal(mode, triggerEl) {
  state.returnFocusEl = triggerEl || document.activeElement;
  document.querySelectorAll("#capture-mode-tabs .sfm-tab").forEach(tab => {
    tab.setAttribute("aria-pressed", String(tab.dataset.captureMode === (mode || "sku")));
  });
  byId("capture-scrim").hidden = false;
  byId("capture-close").focus({ preventScroll: true });
}

// ── 16. Event Bindings & Bootstrap ──
function bindEvents() {
  byId("btn-theme-toggle").addEventListener("click", toggleTheme);
  byId("btn-theme-strip").addEventListener("click", toggleTheme);
  byId("settings-theme-btn").addEventListener("click", toggleTheme);

  byId("btn-member-sim").addEventListener("click", () => toggleMemberMode());
  byId("btn-auth-toggle-member").addEventListener("click", () => {
    toggleMemberMode();
    closeOverlays();
  });
  byId("btn-penny-unlock").addEventListener("click", () => toggleMemberMode(true));
  byId("profile-auth-cta").addEventListener("click", () => toggleMemberMode());
  byId("btn-vault-cta").addEventListener("click", () => {
    if (state.memberMode) switchView("penny");
    else { state.returnFocusEl = byId("btn-vault-cta"); byId("auth-scrim").hidden = false; byId("auth-close").focus(); }
  });
  byId("btn-account").addEventListener("click", () => {
    if (state.memberMode) switchView("profile");
    else { state.returnFocusEl = byId("btn-account"); byId("auth-scrim").hidden = false; byId("auth-close").focus(); }
  });

  // Full Site Menu Drawer
  byId("btn-open-menu").addEventListener("click", () => {
    state.returnFocusEl = byId("btn-open-menu");
    byId("btn-open-menu").setAttribute("aria-expanded", "true");
    byId("menu-scrim").hidden = false;
    byId("menu-close").focus({ preventScroll: true });
  });
  document.querySelectorAll("[data-menu-nav]").forEach(btn => {
    btn.addEventListener("click", () => {
      closeOverlays();
      switchView(btn.dataset.menuNav);
    });
  });
  document.querySelectorAll("[data-menu-capture]").forEach(btn => {
    btn.addEventListener("click", () => {
      closeOverlays();
      openCaptureModal(btn.dataset.menuCapture, btn);
    });
  });
  byId("menu-messages-btn").addEventListener("click", () => {
    closeOverlays();
    showToast(state.memberMode ? "Message Center: 2 unread alerts (live inbox connects in vNext)" : "Sign in to open your Message Center");
  });
  byId("menu-store-btn").addEventListener("click", () => {
    closeOverlays();
    switchView("home");
    byId("zip").focus();
  });
  byId("menu-feedback-btn").addEventListener("click", () => {
    closeOverlays();
    openCaptureModal("receipt", byId("btn-open-menu"));
  });
  byId("menu-auth-btn").addEventListener("click", () => {
    closeOverlays();
    toggleMemberMode();
  });

  // Volume navigation
  document.querySelectorAll("[data-nav]").forEach(btn => {
    btn.addEventListener("click", () => {
      state.savedOnly = false;
      syncHeaderCounters();
      switchView(btn.dataset.nav);
    });
  });

  // Omni-search
  byId("omni-search-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const scope = byId("omni-scope").value;
    const q = byId("omni-input").value.trim();
    if (scope === "cheaper") {
      state.cheaperQuery = q;
      switchView("cheaper");
      return;
    }
    if (scope === "penny") {
      switchView("penny");
      return;
    }
    state.searchQuery = q;
    state.savedOnly = false;
    syncHeaderCounters();
    switchView("clearance");
  });

  byId("btn-saved-filter").addEventListener("click", () => {
    state.savedOnly = !state.savedOnly;
    syncHeaderCounters();
    switchView("home");
    byId("nationwide")?.scrollIntoView({ behavior: "smooth", block: "start" });
  });

  // Hero & Deal of the Day
  byId("hero-prev").addEventListener("click", () => {
    state.heroIndex = (state.heroIndex - 1 + SPOTLIGHT_ITEMS.length) % SPOTLIGHT_ITEMS.length;
    renderHero();
  });
  byId("hero-next").addEventListener("click", () => {
    state.heroIndex = (state.heroIndex + 1) % SPOTLIGHT_ITEMS.length;
    renderHero();
  });
  byId("hero-qv-btn").addEventListener("click", () => {
    const item = SPOTLIGHT_ITEMS[state.heroIndex % SPOTLIGHT_ITEMS.length];
    if (item) openQuickView(item, byId("hero-qv-btn"));
  });
  byId("dotd-qv-btn").addEventListener("click", () => openQuickView(DOTD_ITEM, byId("dotd-qv-btn")));
  byId("dotd-barcode-btn").addEventListener("click", () => openBarcodeSheet(DOTD_ITEM, byId("dotd-barcode-btn")));

  // ZIP pulse form & sample presets
  byId("zip-form").addEventListener("submit", (e) => {
    e.preventDefault();
    submitZipLookup(byId("zip").value);
  });
  document.querySelectorAll("[data-sample-zip]").forEach(btn => {
    btn.addEventListener("click", () => {
      submitZipLookup(btn.dataset.sampleZip);
      byId("nearby")?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    });
  });
  const focusZip = () => {
    switchView("home");
    byId("zip").focus();
    byId("zip").select();
  };
  byId("btn-loc-anchor").addEventListener("click", focusZip);
  byId("btn-focus-zip").addEventListener("click", focusZip);
  byId("settings-zip-btn").addEventListener("click", focusZip);

  // Home filter tabs & Show more
  document.querySelectorAll("#home-filter-tabs .sfm-tab").forEach(btn => {
    btn.addEventListener("click", () => {
      state.homeFilter = btn.dataset.filter;
      renderHomeDeals();
    });
  });
  byId("btn-show-more").addEventListener("click", () => {
    state.homeLimit += 8;
    renderHomeDeals();
  });

  // Clearance sort & reset
  document.querySelectorAll("#clearance-sort-tabs .sfm-tab").forEach(btn => {
    btn.addEventListener("click", () => {
      state.clearanceSort = btn.dataset.sort;
      renderClearanceView();
    });
  });
  byId("btn-clear-filters").addEventListener("click", () => {
    state.activeDept = "All";
    state.searchQuery = "";
    state.savedOnly = false;
    byId("omni-input").value = "";
    syncHeaderCounters();
    renderDepartments();
    renderClearanceView();
  });

  // Inline & Full "Is It Cheaper?" search
  byId("inline-compare-form").addEventListener("submit", (e) => {
    e.preventDefault();
    state.cheaperQuery = byId("inline-compare-input").value.trim();
    switchView("cheaper");
  });
  byId("cheaper-search-form").addEventListener("submit", (e) => {
    e.preventDefault();
    state.cheaperQuery = byId("cheaper-input").value.trim();
    renderCheaperView();
  });

  // Profile Track SKU & Code Hub
  byId("btn-add-track-sku").addEventListener("click", () => {
    if (state.trackSkus.size >= 6) {
      showToast("All 6 sample Track Inventory slots are full.");
      return;
    }
    const candidate = PUBLIC_DEALS.find(d => !state.trackSkus.has(d.sku));
    if (candidate) {
      state.trackSkus.add(candidate.sku);
      persistSets();
      renderProfileView();
      showToast(`Added SKU ${candidate.sku} to Track Inventory`);
    }
  });
  byId("code-redeem-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const val = byId("member-code-input").value.trim().toUpperCase();
    const status = byId("code-status");
    if (!val) return;
    status.textContent = `Preview validated code “${val}”. Live redemption runs on the canonical account service.`;
    byId("member-code-input").value = "";
  });

  // Departments drawer
  byId("btn-open-depts").addEventListener("click", () => {
    state.returnFocusEl = byId("btn-open-depts");
    byId("btn-open-depts").setAttribute("aria-expanded", "true");
    byId("dept-scrim").hidden = false;
    byId("dept-close").focus({ preventScroll: true });
  });

  // Capture / Scan triggers
  document.querySelectorAll("[data-open-capture]").forEach(btn => {
    btn.addEventListener("click", () => openCaptureModal(btn.dataset.openCapture, btn));
  });
  document.querySelectorAll("#capture-mode-tabs .sfm-tab").forEach(tab => {
    tab.addEventListener("click", () => {
      document.querySelectorAll("#capture-mode-tabs .sfm-tab").forEach(t => t.setAttribute("aria-pressed", String(t === tab)));
    });
  });
  byId("capture-form").addEventListener("submit", (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const code = String(fd.get("code") || "").trim();
    e.target.reset();
    closeOverlays();
    showToast(`Local preview recorded for SKU/UPC ${code} (not sent to production).`);
  });

  // Close overlays on X, scrim click, or Escape
  ["menu-close", "qv-close", "dept-close", "barcode-close", "capture-close", "auth-close", "auth-continue-guest"].forEach(id => {
    byId(id)?.addEventListener("click", closeOverlays);
  });
  ["menu-scrim", "qv-scrim", "dept-scrim", "barcode-scrim", "capture-scrim", "auth-scrim"].forEach(id => {
    const scrim = byId(id);
    scrim?.addEventListener("click", (e) => {
      if (e.target === scrim) closeOverlays();
    });
  });
  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeOverlays();
  });
}

// Bootstrap
syncThemeUI();
syncHeaderCounters();
renderHero();
renderDotd();
renderTriRail();
renderDepartments();
renderHomeDeals();
renderGuideLeaderboard();
bindEvents();
