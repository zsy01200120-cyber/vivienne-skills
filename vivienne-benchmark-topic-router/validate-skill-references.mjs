import fs from "node:fs";
import path from "node:path";

const root = process.argv[2] || "/path/to/home/codex/.staging-benchmark-skill-references";
const expectedCreators = new Set(["dd", "dali", "lishouzhou", "curvature", "director", "snail", "yaoyao", "dbs", "shengjiang", "jingwei"]);

function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    return entry.isDirectory() ? walk(full) : [full];
  });
}
function fail(message) { throw new Error(message); }

if (!fs.existsSync(root)) fail(`missing root: ${root}`);
const files = walk(root).filter((file) => file.endsWith(".md"));
const cards = files.filter((file) => /^card_type:\s*content_structure$/m.test(fs.readFileSync(file, "utf8")));
const guides = files.filter((file) => /^card_type:\s*expression_protocol$/m.test(fs.readFileSync(file, "utf8")));
if (cards.length !== 43) fail(`cards=${cards.length}, expected=43`);
if (guides.length !== expectedCreators.size) fail(`guides=${guides.length}, expected=${expectedCreators.size}`);
for (const creator of expectedCreators) {
  const dir = path.join(root, "creators", creator);
  if (!fs.existsSync(path.join(dir, "expression-guide.md"))) fail(`missing expression guide: ${creator}`);
  if (!cards.some((file) => file.startsWith(`${dir}${path.sep}`))) fail(`missing structures: ${creator}`);
}
const index = fs.readFileSync(path.join(root, "creator-index.md"), "utf8");
for (const creator of expectedCreators) {
  if (!index.includes(`creators/${creator}/expression-guide.md`)) fail(`index missing: ${creator}`);
}
console.log(JSON.stringify({ cards: cards.length, creators: guides.length, index: "complete" }, null, 2));
