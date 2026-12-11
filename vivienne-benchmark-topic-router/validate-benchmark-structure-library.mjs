import fs from "node:fs";
import path from "node:path";

const target = process.argv[2] || "/path/to/home/codex/.staging-benchmark-structures/对标内容结构";
const vault = "/path/to/home/Documents/My Knowledge Base/My Knowledge Base";
const expectedCreators = new Set(["dd", "dali", "lishouzhou", "curvature", "director", "snail", "yaoyao", "dbs", "shengjiang", "jingwei"]);
const expectedCards = 43;

function walk(dir) {
  const out = [];
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) out.push(...walk(full));
    else out.push(full);
  }
  return out;
}

function fail(message) { throw new Error(message); }
function field(text, key) {
  const match = text.match(new RegExp(`^${key}:\\s*(.+)$`, "m"));
  return match?.[1]?.replace(/^['"]|['"]$/g, "");
}

const files = walk(target);
const markdown = files.filter((f) => f.endsWith(".md"));
const canvases = files.filter((f) => f.endsWith(".canvas"));
const cards = markdown.filter((f) => /^card_type:\s*content_structure$/m.test(fs.readFileSync(f, "utf8")));
const protocols = markdown.filter((f) => /^card_type:\s*expression_protocol$/m.test(fs.readFileSync(f, "utf8")));
const creatorTriggers = markdown.filter((f) => /^card_type:\s*generation_trigger$/m.test(fs.readFileSync(f, "utf8")));
const indexes = markdown.filter((f) => /^card_type:\s*structure_index$/m.test(fs.readFileSync(f, "utf8")));
const router = markdown.find((f) => /^card_type:\s*topic_router$/m.test(fs.readFileSync(f, "utf8")));

if (cards.length !== expectedCards) fail(`cards=${cards.length}, expected=${expectedCards}`);
if (protocols.length !== expectedCreators.size) fail(`protocols=${protocols.length}, expected=${expectedCreators.size}`);
if (creatorTriggers.length !== expectedCreators.size) fail(`creatorTriggers=${creatorTriggers.length}, expected=${expectedCreators.size}`);
if (indexes.length !== expectedCreators.size) fail(`indexes=${indexes.length}, expected=${expectedCreators.size}`);
if (canvases.length !== expectedCreators.size + 1) fail(`canvases=${canvases.length}, expected=${expectedCreators.size + 1}`);
if (!router) fail("router missing");

const ownerTrigger = new Map();
for (const triggerFile of creatorTriggers) {
  const text = fs.readFileSync(triggerFile, "utf8");
  const creator = field(text, "creator_id");
  const trigger = field(text, "trigger");
  if (!creator || !trigger) fail(`missing trigger metadata: ${triggerFile}`);
  if (ownerTrigger.has(creator)) fail(`duplicate creator trigger: ${creator}`);
  ownerTrigger.set(creator, trigger);
  for (const required of ["阶段一：只生成提纲", "阶段一禁止直接生成完整逐字稿", "阶段二：确认后生成逐字稿", "确认，生成逐字稿", "不串用表达协议"]) {
    if (!text.includes(required)) fail(`${path.basename(triggerFile)} missing ${required}`);
  }
}
if (new Set(["/对标选题", ...ownerTrigger.values()]).size !== expectedCreators.size + 1) fail("triggers not unique");
for (const creator of expectedCreators) {
  if (!ownerTrigger.has(creator)) fail(`creator missing: ${creator}`);
}

for (const card of cards) {
  const text = fs.readFileSync(card, "utf8");
  const creator = field(text, "creator_id");
  const trigger = field(text, "trigger");
  for (const key of ["creator_id", "structure_id", "structure_name", "source_creator", "status", "trigger", "linked_inspirations"]) {
    if (!new RegExp(`^${key}:`, "m").test(text)) fail(`${path.basename(card)} missing ${key}`);
  }
  if (ownerTrigger.get(creator) !== trigger) fail(`${path.basename(card)} trigger mismatch`);
  if ((text.match(/^## /gm) || []).length !== 11) fail(`${path.basename(card)} headings != 11`);
  const evidence = text.split("## 原始视频证据")[1]?.split("## 使用记录")[0] || "";
  if ((evidence.match(/\[\[/g) || []).length < 2) fail(`${path.basename(card)} evidence < 2`);
}

const stagedByBase = new Set(files.map((f) => path.basename(f, path.extname(f))));
const vaultByBase = new Set(walk(vault).filter((f) => !f.includes("/.obsidian/")).map((f) => path.basename(f, path.extname(f))));
for (const file of markdown) {
  const text = fs.readFileSync(file, "utf8");
  for (const match of text.matchAll(/\[\[([^\]|#]+)(?:\|[^\]]+)?\]\]/g)) {
    const raw = match[1];
    if (/在这里|灵感笔记|结构卡/.test(raw)) continue;
    const base = path.basename(raw).replace(/\.(?:md|canvas)$/i, "");
    if (!stagedByBase.has(base) && !vaultByBase.has(base)) fail(`${path.basename(file)} unresolved ${raw}`);
  }
}

for (const canvasFile of canvases) {
  const data = JSON.parse(fs.readFileSync(canvasFile, "utf8"));
  const isRoot = path.basename(canvasFile) === "对标内容结构.canvas";
  if (isRoot && data.nodes.length !== expectedCreators.size) fail(`root canvas nodes != ${expectedCreators.size}`);
  if (!isRoot && ![4, 5].includes(data.nodes.length)) fail(`${path.basename(canvasFile)} nodes invalid`);
  for (const node of data.nodes) {
    if (node.type !== "file" || !node.file.startsWith("40 卡片盒/对标内容结构/")) fail(`${path.basename(canvasFile)} invalid node`);
    const relative = node.file.replace(/^40 卡片盒\/对标内容结构\//, "");
    if (!fs.existsSync(path.join(target, relative))) fail(`${path.basename(canvasFile)} missing target ${relative}`);
  }
}

const routerText = fs.readFileSync(router, "utf8");
for (const required of ["/对标选题", "选题任务", "现有素材", "目标观众", "论证方式", "表达强度", "转化目标", "Top 3", "选1", "选2", "选3", "未选择前禁止生成提纲", "暂不适合直接生成", "不输出虚构的精确匹配分数"]) {
  if (!routerText.includes(required)) fail(`router missing ${required}`);
}

console.log(JSON.stringify({ files: files.length, cards: cards.length, packages: indexes.length, canvases: canvases.length, protocols: protocols.length, creatorTriggers: creatorTriggers.length, allTriggers: expectedCreators.size + 1, wikiLinks: "resolved" }, null, 2));
