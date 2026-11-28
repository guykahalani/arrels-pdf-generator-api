# Demonstration template assets

T013's HTML/CSS template and text wordmark are demonstration presentation,
not official Arrels branding. Official logo, colors, wording and permissions
remain T029–T030. No recipient fields or unapproved general guidance are added.

The two Noto Sans static font files, OFL license and pinned source metadata are
copied byte-for-byte from the accepted T006 experiment in
`experiments/map_pdf/assets/`. Copyright 2022 The Noto Project Authors;
distributed under SIL Open Font License 1.1 (see `NotoSans-OFL.txt`).
`font-source.json` records the pinned Google Fonts source and license URLs.
Regular/Bold were instantiated with fontTools from that variable source,
at width 100 and weight 400/700, with static instance names. See the experiment's
asset guide for reproduction. These demonstration fonts permit bundling and
document embedding under the included license; they are not confirmed Arrels
typography. Runtime rendering needs neither fontTools nor the experiment files.

The installed package contains all template/font assets. Font bytes are embedded
as data URLs; rendering never downloads a font. The only Jinja `safe` filter is
for the bundled CSS/font declarations. Source facts and branding strings are
autoescaped, and branding's configurable accent is restricted to a hex color.

T014 adds the packaged `pagination.js` for measured print preparation and
integrates controlled map SVGs. These are the only additional trusted template
fragments; source text is never evaluated as script. The browser must await
`window.arrelsPrintReady` before exporting a PDF. See the integrated print
layout guide for page geometry, failures and renderer requirements.
