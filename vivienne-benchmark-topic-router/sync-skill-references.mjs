import fs from "node:fs";
import path from "node:path";

const source = "/path/to/home/codex/.staging-benchmark-structures/对标内容结构";
const target = process.argv[2] || "/path/to/home/codex/.staging-benchmark-skill-references";
const skillRoot = "/path/to/home/codex/benchmark-topic-router";
const slugs = new Map([
  ["dd", "dd"], ["dali", "dali"], ["lishouzhou", "lishouzhou"], ["curvature", "curvature"],
  ["director", "director"], ["snail", "snail"], ["yaoyao", "yaoyao"], ["dbs", "dbs"],
  ["shengjiang", "shengjiang"], ["jingwei", "jingwei"],
]);

function cleanDir(dir) {
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
}
function field(text, key) {
  return text.match(new RegExp(`^${key}:\\s*(.+)$`, "m"))?.[1]?.replace(/^["']|["']$/g, "");
}
function compactCard(text) {
  return `${text.split("## 待填写提纲模板")[0].trim()}\n`;
}

cleanDir(target);
fs.mkdirSync(path.join(target, "creators"), { recursive: true });
fs.copyFileSync(path.join(skillRoot, "references/routing-rules.md"), path.join(target, "routing-rules.md"));

const entries = [];
for (const packageEntry of fs.readdirSync(source, { withFileTypes: true })) {
  if (!packageEntry.isDirectory()) continue;
  const packageDir = path.join(source, packageEntry.name);
  const names = fs.readdirSync(packageDir).filter((name) => name.endsWith(".md"));
  const protocolName = names.find((name) => name.endsWith("表达协议.md"));
  if (!protocolName) continue;
  const protocol = fs.readFileSync(path.join(packageDir, protocolName), "utf8");
  const id = field(protocol, "creator_id");
  const display = field(protocol, "source_creator");
  const slug = slugs.get(id);
  if (!slug) throw new Error(`Missing slug for ${id}`);
  const outDir = path.join(target, "creators", slug);
  fs.mkdirSync(outDir, { recursive: true });
  fs.writeFileSync(path.join(outDir, "expression-guide.md"), protocol);
  const cards = names
    .filter((name) => /结构\d{2}-.+\.md$/u.test(name))
    .sort()
    .map((name, index) => {
      const text = fs.readFileSync(path.join(packageDir, name), "utf8");
      const structureName = field(text, "structure_name");
      const outputName = `structure-${String(index + 1).padStart(2, "0")}.md`;
      fs.writeFileSync(path.join(outDir, outputName), compactCard(text));
      return { outputName, structureName };
    });
  entries.push({ id, display, slug, cards });
}

const index = ["# Creator and Structure Index", "", "Use this index to shortlist. Read the referenced card before recommending it.", ""];
for (const entry of entries) {
  index.push(`## ${entry.display} — \`creators/${entry.slug}/expression-guide.md\``, "");
  for (const card of entry.cards) index.push(`- \`creators/${entry.slug}/${card.outputName}\` — ${card.structureName}`);
  index.push("");
}
fs.writeFileSync(path.join(target, "creator-index.md"), `${index.join("\n").trim()}\n`);
console.log(`${entries.length} creators synced to ${target}`);
