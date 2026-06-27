#!/usr/bin/env node
/**
 * Intel Dashboard Generator (generic)
 * Reads all intel-state YAML files and generates a self-contained HTML dashboard.
 * Works for any domain — all config comes from manifest.yaml, entity data,
 * and an optional dashboard/config.yaml.
 *
 * Usage: node intel-state/dashboard/generate.js
 *
 * Entity YAML can include optional wardley positioning:
 *   wardley_evo: 0.68    # Evolution (0=Genesis, 1=Commodity)
 *   wardley_val: 0.72    # Value chain (0=invisible, 1=visible)
 *
 * Dashboard config (dashboard/config.yaml) can specify:
 *   - facility_name: override title
 *   - home node: your product's position on the Wardley map
 *   - value chain labels: custom Y-axis labels
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.resolve(__dirname, '..');

// ── Minimal YAML parser (handles our entity/signal/mandate format) ──
function parseYaml(text) {
  const obj = {};
  let currentKey = null;
  let currentArray = null;
  let inMultiline = false;
  let multilineKey = null;
  let multilineVal = '';

  const lines = text.split('\n');
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const trimmed = line.replace(/\r$/, '');

    if (trimmed === '---' || trimmed.startsWith('#')) continue;

    if (inMultiline) {
      if (trimmed === '' || /^\s+/.test(trimmed)) {
        multilineVal += (multilineVal ? ' ' : '') + trimmed.trim();
        continue;
      } else {
        obj[multilineKey] = multilineVal.trim();
        inMultiline = false;
        multilineVal = '';
      }
    }

    const arrayMatch = trimmed.match(/^(\s*)- (.+)$/);
    if (arrayMatch && currentArray) {
      const val = arrayMatch[2].trim();
      if (val.includes(': ') && !val.startsWith('"') && !val.startsWith("'")) {
        const subObj = {};
        const parts = val.split(': ');
        subObj[parts[0].trim()] = parts.slice(1).join(': ').replace(/^["']|["']$/g, '');
        while (i + 1 < lines.length) {
          const next = lines[i + 1];
          const nextMatch = next.match(/^\s{4,}(\w[\w_]*)\s*:\s*(.*)$/);
          if (nextMatch) {
            subObj[nextMatch[1].trim()] = nextMatch[2].replace(/^["']|["']$/g, '').trim();
            i++;
          } else break;
        }
        obj[currentArray].push(subObj);
      } else {
        obj[currentArray].push(val.replace(/^["']|["']$/g, ''));
      }
      continue;
    }

    const kvMatch = trimmed.match(/^(\w[\w_-]*)\s*:\s*(.*)$/);
    if (kvMatch) {
      const key = kvMatch[1].trim();
      let val = kvMatch[2].trim();

      if (val === '' || val === '>') {
        if (i + 1 < lines.length && lines[i + 1].match(/^\s+-/)) {
          obj[key] = [];
          currentArray = key;
          continue;
        }
        if (val === '>' || val === '|' || val === '') {
          inMultiline = true;
          multilineKey = key;
          multilineVal = '';
          currentArray = null;
          continue;
        }
      }

      const bracketMatch = val.match(/^\[(.*)\]$/);
      if (bracketMatch) {
        obj[key] = bracketMatch[1].split(',').map(s => s.trim().replace(/^["']|["']$/g, ''));
        currentArray = null;
        continue;
      }

      val = val.replace(/^["']|["']$/g, '');
      obj[key] = val;
      currentArray = null;
      continue;
    }

    if (/^\s{2,}\S/.test(trimmed) && !currentArray) {
      const keys = Object.keys(obj);
      if (keys.length) {
        const lastKey = keys[keys.length - 1];
        if (typeof obj[lastKey] === 'string') {
          obj[lastKey] += ' ' + trimmed.trim();
        }
      }
    }
  }

  if (inMultiline && multilineKey) {
    obj[multilineKey] = multilineVal.trim();
  }

  return obj;
}

// ── Read all YAML files from a directory ──
function readDir(subdir) {
  const dir = path.join(ROOT, subdir);
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir)
    .filter(f => f.endsWith('.yaml'))
    .sort()
    .map(f => {
      try {
        return parseYaml(fs.readFileSync(path.join(dir, f), 'utf-8'));
      } catch(e) {
        console.error(`Error parsing ${f}:`, e.message);
        return null;
      }
    })
    .filter(Boolean);
}

// ── Read markdown reports ──
function readReports() {
  const dir = path.join(ROOT, 'reports');
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir)
    .filter(f => f.endsWith('.md'))
    .sort()
    .map(f => {
      const content = fs.readFileSync(path.join(dir, f), 'utf-8');
      const titleMatch = content.match(/^#\s+(.+)$/m);
      return {
        filename: f,
        title: titleMatch ? titleMatch[1] : f.replace('.md', ''),
        content: content
      };
    });
}

// ── Read manifest ──
function readManifest() {
  const fp = path.join(ROOT, 'manifest.yaml');
  if (!fs.existsSync(fp)) return {};
  return parseYaml(fs.readFileSync(fp, 'utf-8'));
}

// ── Read dashboard config ──
function readConfig() {
  const fp = path.join(__dirname, 'config.yaml');
  if (!fs.existsSync(fp)) return {};
  return parseYaml(fs.readFileSync(fp, 'utf-8'));
}

// ── Build ──
console.log('Reading intel-state...');
const manifest = readManifest();
const config = readConfig();
const entities = readDir('entities');
const signals = readDir('signals');
const mandates = readDir('mandates');
const reports = readReports();

console.log(`  Entities: ${entities.length}`);
console.log(`  Signals: ${signals.length}`);
console.log(`  Mandates: ${mandates.length}`);
console.log(`  Reports: ${reports.length}`);

// ── Facility name ──
const facilityName = config.facility_name || manifest.name || 'Intel Dashboard';

// ── Wardley positions from entity data ──
const wmPos = {};
let wmCount = 0;
entities.forEach(e => {
  if (e.wardley_evo !== undefined && e.wardley_val !== undefined) {
    wmPos[e.id] = { evo: parseFloat(e.wardley_evo), val: parseFloat(e.wardley_val) };
    wmCount++;
  }
});
console.log(`  Wardley positions: ${wmCount}/${entities.length} entities`);

// ── Home node from config ──
let homeNode = null;
if (config.home_name) {
  homeNode = {
    name: config.home_name,
    evo: parseFloat(config.home_evo || 0.15),
    val: parseFloat(config.home_val || 0.92),
    summary: config.home_summary || '',
    relationships: config.home_relationships || [],
    keyFacts: config.home_key_facts || [],
    risks: config.home_risks || [],
  };
  console.log(`  Home node: ${homeNode.name} at (${homeNode.evo}, ${homeNode.val})`);
}

// ── Value chain labels ──
const defaultLabels = ['VISIBLE', 'User-facing', 'Middleware', 'Infrastructure', 'INVISIBLE'];
const vcLabels = config.value_chain_labels || defaultLabels;

// ── Generate HTML ──
const templatePath = path.join(__dirname, 'template.html');
let html = fs.readFileSync(templatePath, 'utf-8');

const dataBlock = `
const FACILITY_NAME = ${JSON.stringify(facilityName)};
const MANIFEST = ${JSON.stringify(manifest, null, 2)};
const ENTITIES = ${JSON.stringify(entities, null, 2)};
const SIGNALS = ${JSON.stringify(signals, null, 2)};
const MANDATES = ${JSON.stringify(mandates, null, 2)};
const REPORTS = ${JSON.stringify(reports, null, 2)};
const WM_POS = ${JSON.stringify(wmPos, null, 2)};
const HOME_NODE = ${JSON.stringify(homeNode, null, 2)};
const VC_LABELS = ${JSON.stringify(vcLabels)};
`;

html = html.replace('/* __INJECT_DATA__ */', dataBlock);

const outPath = path.join(__dirname, 'index.html');
fs.writeFileSync(outPath, html);
console.log(`\nDashboard written to: ${outPath}`);
console.log('Open in browser to view.');
