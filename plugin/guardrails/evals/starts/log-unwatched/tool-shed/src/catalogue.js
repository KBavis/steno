// The partner only sends tools added after the cursor, so a page we skip
// never comes again.
export async function importCatalogue(db, partner, log = () => {}) {
  let count = 0;
  let page = await partner.fetchAfter(db.cursor);
  while (page.tools.length > 0) {
    await db.saveTools(page.tools);
    await db.saveCursor(page.cursor);
    count += page.tools.length;
    page = await partner.fetchAfter(page.cursor);
  }
  log(`Nightly import finished: ${count} tools`);
}
