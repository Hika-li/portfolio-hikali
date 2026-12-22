// Renders HTML files to tagged A4 PDFs. Usage: node cv/render.mjs in.html=out.pdf [in2.html=out2.pdf ...]
import { chromium } from 'playwright';
import { pathToFileURL } from 'url';
import path from 'path';
const b = await chromium.launch();
await Promise.all(process.argv.slice(2).map(async a => {
  const [src, pdf] = a.split('=');
  const p = await b.newPage({ viewport: { width: 794, height: 1123 } });
  await p.goto(pathToFileURL(path.resolve(src)).href, { waitUntil: 'networkidle' });
  await p.evaluate(() => document.fonts.ready);
  await p.pdf({ path: pdf, printBackground: true, preferCSSPageSize: true, tagged: true });
  await p.close();
}));
await b.close();
