---
name: Precision Procurement Workspace
colors:
  surface: '#f9f9f9'
  surface-dim: '#dadada'
  surface-bright: '#f9f9f9'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f3f3f3'
  surface-container: '#eeeeee'
  surface-container-high: '#e8e8e8'
  surface-container-highest: '#e2e2e2'
  on-surface: '#1a1c1c'
  on-surface-variant: '#47464a'
  inverse-surface: '#2f3131'
  inverse-on-surface: '#f0f1f1'
  outline: '#78767b'
  outline-variant: '#c8c5ca'
  surface-tint: '#5f5e60'
  primary: '#000000'
  on-primary: '#ffffff'
  primary-container: '#1c1b1d'
  on-primary-container: '#858386'
  inverse-primary: '#c8c6c8'
  secondary: '#5d5e66'
  on-secondary: '#ffffff'
  secondary-container: '#e3e1ec'
  on-secondary-container: '#63646c'
  tertiary: '#000000'
  on-tertiary: '#ffffff'
  tertiary-container: '#1b1b1e'
  on-tertiary-container: '#848387'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#e5e1e4'
  primary-fixed-dim: '#c8c6c8'
  on-primary-fixed: '#1c1b1d'
  on-primary-fixed-variant: '#474649'
  secondary-fixed: '#e3e1ec'
  secondary-fixed-dim: '#c6c5cf'
  on-secondary-fixed: '#1a1b22'
  on-secondary-fixed-variant: '#46464e'
  tertiary-fixed: '#e4e1e5'
  tertiary-fixed-dim: '#c8c6c9'
  on-tertiary-fixed: '#1b1b1e'
  on-tertiary-fixed-variant: '#47464a'
  background: '#f9f9f9'
  on-background: '#1a1c1c'
  surface-variant: '#e2e2e2'
typography:
  display-lg:
    fontFamily: Geist
    fontSize: 30px
    fontWeight: '600'
    lineHeight: 36px
    letterSpacing: -0.03em
  display-sm:
    fontFamily: Geist
    fontSize: 24px
    fontWeight: '600'
    lineHeight: 30px
    letterSpacing: -0.025em
  headline-md:
    fontFamily: Geist
    fontSize: 18px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.02em
  headline-sm:
    fontFamily: Geist
    fontSize: 15px
    fontWeight: '500'
    lineHeight: 20px
    letterSpacing: -0.015em
  body-md:
    fontFamily: Geist
    fontSize: 14px
    fontWeight: '400'
    lineHeight: 20px
    letterSpacing: -0.01em
  body-sm:
    fontFamily: Geist
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
    letterSpacing: -0.005em
  label-mono-sm:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
    letterSpacing: -0.01em
  label-mono-xs:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '400'
    lineHeight: 14px
    letterSpacing: 0em
  metric-mono-lg:
    fontFamily: JetBrains Mono
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 24px
    letterSpacing: -0.02em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 0.75rem
  margin: 1.5rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 0.75rem
  space-lg: 1rem
  space-xl: 1.5rem
---

## Brand & Style

This design system embodies high-density utility, uncompromising discipline, and engineering-grade precision. Designed for hardware engineering, manufacturing operations, and global procurement teams, the interface treats data as the primary interface element rather than decorative chrome.

### Personality & Core Tenets
- **Instrumental Restraint:** Every pixel serves operational clarity. Decorative gradients, ambient neon glows, and non-functional illustrations are strictly forbidden.
- **Monochrome Foundation:** Hierarchy is communicated through typographic contrast, micro-spacing, and structural 1px dividers rather than arbitrary fills.
- **Deterministic Semantics:** Color is reserved strictly for status verification, critical thresholds, and operational warnings (Emerald, Amber, Crimson).
- **Physical Precision:** Layouts echo the feel of technical spec sheets, schematic drawings, and high-frequency trading terminals—compact, calibrated, and razor-sharp.

## Colors

The palette operates under strict achromatic discipline with isolated, hyper-functional semantic indicators.

### Surface and Border Architecture
- **Canvas Base:** `#FFFFFF` serves as the primary canvas. Off-white `#FAFAFA` is used for recessed utility panels, sidebars, and inactive table headers.
- **Surface Layering:** `#F4F4F5` defines hovered states and subtle row selections.
- **Hairline Dividers:** Hairline 1px borders use `#E4E4E7` on active boundaries and `#F4F4F5` for interior table grids.
- **Text & Contrast:** `#09090B` (Primary Body/Headings), `#71717A` (Metadata, Subtitles), `#A1A1AA` (Placeholder, Inactive Labels).

### Semantic Anchors
Color is never decorative; it signals operational state only:
- **Pass / Qualified:** `#059669` (Emerald 600) with `#ECFDF5` (Emerald 50) surface tint.
- **Action Required / Variance:** `#D97706` (Amber 600) with `#FFFBEB` (Amber 50) surface tint.
- **Blocked / Defect / Risk:** `#DC2626` (Crimson 600) with `#FEF2F2` (Red 50) surface tint.
- **System Focus / Interactive Focus:** `#09090B` (Solid Neutral Focus Rings, 1.5px offset).

## Typography

The typographic system pairs a modern grotesque (`Geist`) with a high-legibility monospaced typeface (`JetBrains Mono`). 

### Usage Guidelines
- **Geist (Body & Display):** Applies to navigational structures, standard inputs, workflow descriptions, and system alerts. Maintains high legibility even at compact 13px scale.
- **JetBrains Mono (Technical Accents & Data):** Mandated for SKU numbers, serial tags, batch tracking codes, financial unit values, lead-time day counts, dates, and mathematical delta counters. Monospaced figures must be tabular to ensure uniform vertical alignment in dense comparative grids.

## Layout & Spacing

The spatial philosophy enforces a high-density, modular grid built around strict multiples of 4px and 8px.

### Structural Framework
- **Primary Grid:** 12-column variable responsive workspace with fixed 12px (`0.75rem`) gutters inside multi-pane inspection views.
- **Outer Canvas Margins:** 24px (`1.5rem`) on desktop widescreen interfaces, scaling down to 16px on mobile viewports.
- **Information Density:** Vertical padding inside data rows is locked to 6px or 8px (`space-sm`) to maximize row visibility above the fold without sacrificing click targets.
- **Responsive Adaptations:**
  - **Desktop (>= 1280px):** Three-pane simultaneous view (Navigation Tree, Dense Data Grid, Inspector Drawer).
  - **Tablet (768px - 1279px):** Inspector slides over the data grid as an overlay sheet; navigation collapses to icon-only.
  - **Mobile (< 768px):** Linear stacked view with horizontally scrolling tabular metrics.

## Elevation & Depth

Visual hierarchy is communicated via razor-thin borders and high-precision micro-offsets rather than dramatic drop shadows.

### Elevation Levels
- **Level 0 (Flat Ground):** Background `#FFFFFF` bordered with 1px `#E4E4E7`. Primary data tables, form groupings, and nested cells live here.
- **Level 1 (Interactive Cards & Panels):** Bordered with 1px `#E4E4E7`, elevated with subtle structural definition: `0 1px 2px 0 rgba(0, 0, 0, 0.05)`.
- **Level 2 (Popovers, Context Menus, Command Palette):** Bordered with 1px `#09090B` (or `#D4D4D8` in low-emphasis dialogs) with `0 4px 12px -2px rgba(0, 0, 0, 0.08), 0 2px 4px -2px rgba(0, 0, 0, 0.04)`.
- **Level 3 (Modal Sheets & Sourcing Drawers):** `0 16px 32px -8px rgba(0, 0, 0, 0.12)`. Paired with a restrained backdrop overlay of `#09090B` at 20% opacity.

## Shapes

Corner radii adhere strictly to an engineering-grade micro-scale. Rounded shapes must never feel bulbous or friendly; they must look calibrated, machined, and precise.

### Radius Assignments
- **Core Components (Buttons, Form Inputs, Badges, Dropdowns):** 6px (`0.375rem`) radius provides subtle softness while maintaining strict linear edges.
- **Structural Containers (Panels, Cards, Modals):** 8px (`0.5rem`) maximum corner curvature.
- **Interactive Badges / Status Chips:** 4px (`0.25rem`) or 6px (`0.375rem`). Full pills (`9999px`) are prohibited to avoid looking consumer-oriented.

## Components

### Buttons
- **Primary:** Solid `#09090B` surface, `#FFFFFF` typography, 1px `#09090B` outline, height 32px (compact) or 36px (standard). No drop shadow. Hover: `#27272A`.
- **Secondary / Outline:** `#FFFFFF` surface, 1px `#E4E4E7` border, `#09090B` text. Hover: `#F4F4F5` surface with `#D4D4D8` border.
- **Ghost:** Transparent background, `#71717A` text. Hover: `#F4F4F5` surface, `#09090B` text.

### Chips & Status Tags
- Monospaced typographic styling (`label-mono-xs`).
- 4px radius, strictly 2px vertical padding, 6px horizontal padding.
- Bordered with 1px hairline matching the semantic tint. Example (Approved): Background `#ECFDF5`, Text `#065F46`, Border `#A7F3D0`.

### Form Inputs & Selects
- Height: 32px.
- Background: `#FFFFFF`. Border: 1px `#E4E4E7`.
- Focus state: Instant 1px border swap to `#09090B` with a sharp 1px ring outline (`#09090B`). No blurred glow.

### Precision Data Table (Core Component)
- **Header:** Height 28px, background `#FAFAFA`, uppercase `label-mono-xs` text, bottom border 1px `#E4E4E7`.
- **Cell:** Height 36px, `body-sm` or `label-mono-sm` text, bottom border 1px `#F4F4F5`.
- **Row Hover:** `#FAFAFA` with immediate visual snap (transition time: 75ms linear).

### Metric Comparison Cards
- Bordered in 1px `#E4E4E7`, flat `#FFFFFF` surface.
- Metric values rendered strictly in `metric-mono-lg` with uppercase category indicators in `label-mono-xs` (`#71717A`).
- Delta pills aligned right using tabular figures.