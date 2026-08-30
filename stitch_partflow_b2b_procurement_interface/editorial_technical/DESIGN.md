---
name: Editorial Technical
colors:
  surface: '#faf9f8'
  surface-dim: '#dadad9'
  surface-bright: '#faf9f8'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#f4f3f2'
  surface-container: '#eeeeed'
  surface-container-high: '#e9e8e7'
  surface-container-highest: '#e3e2e1'
  on-surface: '#1a1c1c'
  on-surface-variant: '#58423c'
  inverse-surface: '#2f3130'
  inverse-on-surface: '#f1f0f0'
  outline: '#8b716a'
  outline-variant: '#dfc0b7'
  surface-tint: '#a73918'
  primary: '#a43716'
  on-primary: '#ffffff'
  primary-container: '#c54f2c'
  on-primary-container: '#fffbff'
  inverse-primary: '#ffb5a0'
  secondary: '#526600'
  on-secondary: '#ffffff'
  secondary-container: '#c8f323'
  on-secondary-container: '#576c00'
  tertiary: '#5d5c5b'
  on-tertiary: '#ffffff'
  tertiary-container: '#757474'
  on-tertiary-container: '#f7feff'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#ffdbd1'
  primary-fixed-dim: '#ffb5a0'
  on-primary-fixed: '#3b0900'
  on-primary-fixed-variant: '#862201'
  secondary-fixed: '#c8f323'
  secondary-fixed-dim: '#aed500'
  on-secondary-fixed: '#171e00'
  on-secondary-fixed-variant: '#3d4d00'
  tertiary-fixed: '#e5e2e1'
  tertiary-fixed-dim: '#c8c6c5'
  on-tertiary-fixed: '#1c1b1b'
  on-tertiary-fixed-variant: '#474746'
  background: '#faf9f8'
  on-background: '#1a1c1c'
  surface-variant: '#e3e2e1'
typography:
  display-lg:
    fontFamily: Hanken Grotesk
    fontSize: 48px
    fontWeight: '700'
    lineHeight: '1.1'
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Hanken Grotesk
    fontSize: 32px
    fontWeight: '600'
    lineHeight: '1.2'
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Hanken Grotesk
    fontSize: 24px
    fontWeight: '600'
    lineHeight: '1.3'
  body-lg:
    fontFamily: Hanken Grotesk
    fontSize: 18px
    fontWeight: '400'
    lineHeight: '1.6'
  body-md:
    fontFamily: Hanken Grotesk
    fontSize: 15px
    fontWeight: '400'
    lineHeight: '1.5'
  data-mono:
    fontFamily: JetBrains Mono
    fontSize: 13px
    fontWeight: '500'
    lineHeight: '1.4'
    letterSpacing: 0.02em
  label-caps:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '700'
    lineHeight: '1.2'
    letterSpacing: 0.06em
spacing:
  unit: 4px
  gutter: 16px
  margin-mobile: 16px
  margin-desktop: 32px
  grid-cols: '12'
---

## Brand & Style
The design system is built for a sophisticated technical audience that values precision and high information density without sacrificing aesthetic clarity. It draws from **Industrial Minimalism** and **Modern Editorial** design, treating data as a first-class citizen. 

The system moves away from typical software aesthetics, instead mimicking the layout of a technical manual or a high-end architectural journal. It relies on structural integrity—using lines, grids, and careful alignment—to create a sense of order. The emotional response is one of calm authority, rigorous organization, and intellectual focus.

## Colors
The palette is rooted in a tactile, physical foundation. 

*   **Primary (Terracotta):** Used exclusively for high-intent actions and critical status indicators. It provides a warm, earth-toned focal point against the neutral background.
*   **Secondary (Acid Lime):** A high-visibility, technical highlight used specifically for AI-driven insights, live status markers, and "Active" states.
*   **Neutral (Paper & Charcoal):** The background (#FDFCFB) mimics unbleached technical paper to reduce eye strain, while the deep charcoal (#1A1A1A) provides maximum legibility for dense text.
*   **Structural Gray:** A mid-tone gray (#E5E5E5) is used for borders, grid lines, and connectors.

## Typography
Typography is the primary driver of hierarchy. **Hanken Grotesk** provides a clean, contemporary sans-serif foundation for prose and interface elements. **JetBrains Mono** is utilized for all data-specific outputs, serial numbers, timestamps, and technical labels, signaling a "read-only" or "system-generated" context.

Headlines should be tight and impactful. Data labels use uppercase monospaced styling to differentiate them from interactive text. On mobile, `display-lg` scales down to 32px to maintain legibility.

## Layout & Spacing
This design system utilizes a **Rigid Grid** model inspired by Swiss editorial design. 

*   **Grid:** A 12-column layout on desktop, collapsing to 4 columns on mobile.
*   **Connectors:** Instead of whitespace alone, use thin (1px) vertical and horizontal lines to group related data points.
*   **Density:** Content should be packed tightly but aligned strictly to the baseline grid. 
*   **Progressive Disclosure:** Use collapsible "technical spec" drawers and hover-states to manage high information density without overwhelming the initial view.

## Elevation & Depth
Elevation is achieved through **structural layering and outlines** rather than shadows. 

*   **Flat Tiers:** Use subtle background shifts (e.g., a slightly darker paper tint) to indicate different functional zones.
*   **Outlines:** Elements are defined by 1px solid borders. Hover states should trigger a border color shift to the primary Terracotta or a weight increase rather than a shadow.
*   **Zero Shadows:** Avoid drop shadows entirely. Depth is signaled by "stacking" elements using hairline borders and slight offsets, reminiscent of blueprints or technical drawings.

## Shapes
The shape language is **strictly geometric and sharp**. All containers, buttons, and input fields feature 0px border radii. This reinforces the industrial, precise nature of the system. The only exception is for status dots or "pills" used in tags, which may use a 100px radius to provide a visual counterpoint to the rigid grid.

## Components
*   **Buttons:** Rectangular with a 1px border. Primary buttons use a solid Terracotta fill with white text. Secondary buttons are transparent with a charcoal border.
*   **Inputs:** Underlined or fully boxed with a 1px border. Use monospaced font for input values to emphasize data entry precision.
*   **Status Markers:** Use the Acid Lime color for AI-processed data or "Active" industrial flows. These should be small, high-contrast squares or dots.
*   **Data Grids:** High-density tables with hairline dividers. Use alternating row tints of the neutral background rather than heavy borders.
*   **Cards:** Avoid "floating" cards. Components should feel like integrated sections of the page, separated by rules (lines).
*   **Breadcrumbs:** Use a "/" separator in monospaced type to emphasize the technical hierarchy of the application.