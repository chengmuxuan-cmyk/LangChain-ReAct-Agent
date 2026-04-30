import fs from "node:fs";
import path from "node:path";

const root = process.cwd();
const targets = ["index.html", "src"];
const allow = ["http://127.0.0.1", "http://localhost", "https://127.0.0.1", "https://localhost"];
const patterns = [
  /https?:\/\//gi,
  /fonts\.googleapis\.com/gi,
  /fonts\.gstatic\.com/gi,
  /unpkg\.com/gi,
  /cdn\./gi,
  /jsdelivr\.net/gi,
];

function walk(p, out = []) {
  const stat = fs.statSync(p);
  if (stat.isDirectory()) {
    for (const name of fs.readdirSync(p)) {
      if (name === "node_modules" || name === "dist") continue;
      walk(path.join(p, name), out);
    }
    return out;
  }
  out.push(p);
  return out;
}

function scanFile(file) {
  const text = fs.readFileSync(file, "utf8");
  const lines = text.split(/\r?\n/);
  const hits = [];

  lines.forEach((line, idx) => {
    for (const pattern of patterns) {
      pattern.lastIndex = 0;
      const match = pattern.exec(line);
      if (!match) continue;
      const matched = match[0];
      if (allow.some((base) => line.includes(base))) continue;
      hits.push({ line: idx + 1, matched, text: line.trim() });
      break;
    }
  });

  return hits;
}

const files = targets.flatMap((target) => walk(path.join(root, target)));
const report = [];

for (const file of files) {
  const rel = path.relative(root, file).replaceAll("\\", "/");
  const hits = scanFile(file);
  if (hits.length > 0) report.push({ file: rel, hits });
}

if (report.length === 0) {
  console.log("[offline-audit] OK: 未发现公网外链资源");
  process.exit(0);
}

console.log("[offline-audit] FAIL: 发现可能的公网外链");
for (const item of report) {
  for (const hit of item.hits) {
    console.log(`- ${item.file}:${hit.line}  ${hit.text}`);
  }
}
process.exit(1);
