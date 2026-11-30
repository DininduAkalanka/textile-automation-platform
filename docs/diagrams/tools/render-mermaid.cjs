#!/usr/bin/env node
/**
 * Render docs/diagrams/src/*.mmd to PNG images with the project's diagram style.
 *
 * Usage (from the repository root, after `npm ci` in frontend/):
 *   node docs/diagrams/tools/render-mermaid.cjs            # every diagram
 *   node docs/diagrams/tools/render-mermaid.cjs 09         # files starting with "09"
 *
 * Uses Playwright and sharp from frontend/node_modules and loads pinned Mermaid
 * (11.4.1) and its ELK layout from the jsDelivr CDN. A diagram can choose the ELK
 * layout with Mermaid front matter:  ---\nconfig:\n  layout: elk\n---
 */
const fs = require('fs');
const path = require('path');

const root = path.resolve(__dirname, '..', '..', '..');
const frontendModules = path.join(root, 'frontend', 'node_modules');
const { chromium } = require(path.join(frontendModules, 'playwright'));
const sharp = require(path.join(frontendModules, 'sharp'));

const SRC = path.join(root, 'docs', 'diagrams', 'src');
const OUT = path.join(root, 'docs', 'diagrams');
const only = process.argv[2];

const CONFIG = {
  startOnLoad: false,
  theme: 'base',
  securityLevel: 'strict',
  themeVariables: {
    fontFamily: 'Arial, Helvetica, sans-serif', fontSize: '15px',
    primaryColor: '#eff6ff', primaryTextColor: '#0f172a', primaryBorderColor: '#3b82f6',
    lineColor: '#64748b', textColor: '#0f172a', secondaryColor: '#f8fafc', tertiaryColor: '#ffffff',
    clusterBkg: '#f8fafc', clusterBorder: '#cbd5e1', edgeLabelBackground: '#ffffff', titleColor: '#334155',
    actorBkg: '#eff6ff', actorBorder: '#3b82f6', actorTextColor: '#0f172a',
    signalColor: '#475569', signalTextColor: '#0f172a',
    noteBkgColor: '#fef9c3', noteBorderColor: '#eab308', labelBoxBkgColor: '#eff6ff',
  },
  flowchart: { htmlLabels: true, curve: 'basis', nodeSpacing: 45, rankSpacing: 60, padding: 16, useMaxWidth: false },
  sequence: { useMaxWidth: false, mirrorActors: false, actorMargin: 70, messageMargin: 38 },
  state: { useMaxWidth: false },
  er: { useMaxWidth: false },
  elk: { mergeEdges: false, nodePlacementStrategy: 'NETWORK_SIMPLEX' },
};

const PAGE = `<!doctype html><html><body style="margin:0;background:#fff">
<div id="card" style="display:inline-block;padding:28px;background:#fff;border:1px solid #e2e8f0;border-radius:14px"><div id="out"></div></div>
<script type="module">
import mermaid from "https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.esm.min.mjs";
import elk from "https://cdn.jsdelivr.net/npm/@mermaid-js/layout-elk@0.1.7/dist/mermaid-layout-elk.esm.min.mjs";
mermaid.registerLayoutLoaders(elk);
window.mermaid = mermaid;
</script></body></html>`;

(async () => {
  const files = fs.readdirSync(SRC).filter((f) => f.endsWith('.mmd') && (!only || f.startsWith(only))).sort();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 2400, height: 1400 }, deviceScaleFactor: 2 });
  await page.setContent(PAGE);
  await page.waitForFunction(() => window.mermaid, null, { timeout: 30000 });
  await page.evaluate((config) => window.mermaid.initialize(config), CONFIG);
  let failed = 0;
  for (const file of files) {
    const name = file.replace(/\.mmd$/, '');
    const code = fs.readFileSync(path.join(SRC, file), 'utf8');
    const result = await page.evaluate(async ({ code, id }) => {
      try {
        const { svg } = await window.mermaid.render(id, code);
        document.getElementById('out').innerHTML = svg;
        return { ok: true };
      } catch (error) {
        return { ok: false, error: String(error.message || error) };
      }
    }, { code, id: 'd' + name.replace(/\W/g, '') });
    if (!result.ok) { failed++; console.error(`FAILED ${file}: ${result.error}`); continue; }
    const shot = await (await page.$('#card')).screenshot();
    const info = await sharp(shot).png({ compressionLevel: 9, palette: true, quality: 92 }).toFile(path.join(OUT, `${name}.png`));
    console.log(`rendered ${name}.png  ${info.width}x${info.height}`);
  }
  await browser.close();
  if (failed) process.exit(1);
})().catch((error) => { console.error(error); process.exit(1); });
