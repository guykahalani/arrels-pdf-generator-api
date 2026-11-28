/* Controlled local print preparation; source text is never evaluated as code. */
window.arrelsPrintReady = (async () => {
  await document.fonts.ready;
  const pageHeight = 269 * 96 / 25.4; // A4 minus 14 mm top/bottom margins.
  const report = { pageHeight, longEntries: 0, splitRows: 0, splitDetails: 0 };
  for (const figure of document.querySelectorAll('.atlas-panel')) {
    if (figure.getBoundingClientRect().height > pageHeight - 2) {
      throw new Error('MAP_PRINT_OVERFLOW: A map panel exceeds the printable A4 area.');
    }
  }
  for (const entry of document.querySelectorAll('.resource-entry')) {
    const header = entry.querySelector('thead');
    const headerHeight = header.getBoundingClientRect().height;
    if (headerHeight > pageHeight / 3) {
      throw new Error('PRINT_HEADER_TOO_TALL: A resource heading exceeds supported print height.');
    }
    const available = pageHeight - headerHeight - 16;
    if (entry.getBoundingClientRect().height > pageHeight - 16) {
      entry.classList.add('splittable');
      report.longEntries++;
    }
    for (const row of entry.querySelectorAll('tbody > tr')) {
      if (row.getBoundingClientRect().height > available) {
        row.classList.add('splittable');
        report.splitRows++;
      }
    }
    for (const detail of entry.querySelectorAll('.detail')) {
      if (detail.getBoundingClientRect().height > available - 32) {
        detail.classList.add('splittable');
        report.splitDetails++;
      }
    }
  }
  document.documentElement.dataset.printReady = 'true';
  return report;
})();
