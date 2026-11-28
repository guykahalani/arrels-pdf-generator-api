# T006 — offline map and PDF feasibility experiment

Accepted on 2026-11-28 through your instruction to commit and push. The selected approach is **Chromium PDF rendering with a bundled OSM vector basemap and static licensed fonts**. See the [decision and limitations](../../docs/decisions/002-map-pdf-feasibility.md).

This is a standalone experiment. It reads T005's explicit expected selections, so it does not implement eligibility, mandatory-set enforcement, filtering, or the future composition model. No API route has changed. Directory text and ordering are deliberately basic; official labels, branding, the final print template, and complete pagination behavior remain later tasks.

## Review artifacts

- [Personalized color PDF](samples/personalized-color.pdf)
- [Personalized monochrome PDF](samples/personalized-monochrome.pdf)
- [Full monochrome PDF](samples/full-monochrome.pdf)
- [Full map preview rasterized from the actual PDF](samples/full-monochrome-page-1.png)
- [Recorded measurements and marker/control coordinates](samples/report.json)
- [Asset provenance, modifications, and license notices](assets/README.md)

All service facts and coordinates are fictional. The OSM street geometry is real, but synthetic district assignments and service positions are not authoritative. Do not use the samples to find services or orient a person.

## Reproduce

From the repository root, in the existing Python 3.14 development environment:

```sh
python -m pip install -r requirements-spike.lock
PLAYWRIGHT_BROWSERS_PATH="$PWD/.cache/ms-playwright" python -m playwright install chromium
python -m experiments.map_pdf.run --output outputs/map-pdf-spike
python -m pytest -W error
```

`requirements-spike.lock` includes the runtime/development snapshots and the optional experiment packages pinned in `pyproject.toml`. Browser, PDF experiment and OSM preparation tools remain optional; T007 promotes shared geography/projection libraries into the ordinary runtime. The browser installer downloads a version-specific binary separately; it is cached and ignored by Git. The recorded browser is Chromium 159.0.8154.6 (Playwright 1.65.2, revision 1255). Installing dependencies/browser needs network access; rendering with the supplied assets does not.

The runner defaults `PLAYWRIGHT_BROWSERS_PATH` to the project's `.cache/ms-playwright` if it is unset. Normal macOS execution works; the agent's restricted execution sandbox required explicit permission for browser process startup. No global system libraries were installed. On Linux, Chromium needs its OS libraries; verify and install those in the future container task rather than assume this macOS result proves Linux deployment.

The script writes PDFs, map-only browser previews, and `report.json` to the requested directory. The checked-in page preview was rendered from the PDF with macOS PDFKit; it is not the browser map-only screenshot. PDF output bytes/creation metadata and measured timings can vary between runs. The document clock is fixed to 28/11/2026 for this experiment; production clock injection belongs to composition work.

## What is checked

- Prepared asset SHA-256 hashes before use; required map bounds must remain inside the extract.
- Numbered markers use one common WGS84 → EPSG:3857 transform with roads and OSM reference features. Marker/reference projections are compared with independent PROJ calculations to a tolerance of 1 mm. This is numerical agreement, not real-world position accuracy.
- Close markers retain their actual dot coordinates and use nonoverlapping numbered callouts with leader lines; all numbers map to directory entries. Physical-location identity and the final numbering policy remain T011 work.
- Print CSS uses A4 portrait, 14 mm margins, 11 pt body text, and static Noto Sans Regular/Bold. The PDF check inspects actual embedded font streams and Unicode mappings, not only the CSS font declaration.
- Every selected schedule, access condition, and observation is found in extracted PDF text, including all long-content paragraphs. Checks normalize whitespace/standard ligatures and remove margin page counters before comparing text that continues across pages.
- The map page contains no raster image objects; SVG paths/text remain vector content. The stored PNG is a preview, not the printable map source.
- The browser context is offline and external requests are aborted/reported. The final run attempted zero network requests during document rendering.

The optional spike tests skip when their additional dependencies are absent. They verify independent projection, source integrity/context, marker collision behavior, coverage failure, and font character coverage. The runner performs the actual browser/PDF checks separately; normal pytest does not launch Chromium.

## Native dependency finding

The runner probes `python -m weasyprint --info`. On this machine WeasyPrint 70.0 fails to load `libgobject-2.0-0`; Pango/GObject/Harfbuzz are not installed. That expected probe failure is captured in the report and is not silently treated as a WeasyPrint rendering success. Its [installation documentation](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html) describes the native dependencies. Chromium is the validated fallback here, not a conclusion that WeasyPrint could never work in a configured container.
