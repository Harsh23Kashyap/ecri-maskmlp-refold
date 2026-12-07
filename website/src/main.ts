import "./base.css";
import "./style.css";
import { loadData, type StudyData } from "./data";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";

interface Repetition {
  seed: number;
  n: number;
  source: string;
  source_sha256: string;
  accuracy: Record<string, number>;
  correct: Record<string, number>;
  gap: number;
}
interface Bench extends StudyData {
  claims: { id: string; text: string; label: string; evidence: string[]; display_values: string[] }[];
  models: { key: string; label: string }[];
  primary: { mean_diff: number; ci95: [number, number]; repetitions: number };
  paper_gap: number;
  school_repetitions: Repetition[];
  saved_example: number;
  compare_default: number;
}

const PREFS_KEY = "maskmlp-refold-bench";
const SVG = "http://www.w3.org/2000/svg";
const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const app = document.querySelector<HTMLElement>("#app")!;
const selA = document.querySelector<HTMLSelectElement>("#case-a")!;
const selB = document.querySelector<HTMLSelectElement>("#case-b")!;

let data: Bench;
let reps: Repetition[] = [];
let playback: Playback | undefined;
let wired = false;

const signed = (x: number): string => (x > 0 ? "+" : x < 0 ? "-" : "") + Math.abs(x).toFixed(4);
const bySeed = (seed: number): Repetition | undefined => reps.find((r) => r.seed === seed);
const order = (r: Repetition): number => reps.indexOf(r) + 1;

function el<K extends keyof HTMLElementTagNameMap>(tag: K, text?: string, cls?: string): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

function svg(tag: string, attrs: Record<string, string | number>, text?: string): SVGElement {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (text !== undefined) node.textContent = text;
  return node;
}

function fillClaims(): void {
  const byId = new Map(data.claims.map((c) => [c.id, c]));
  document.querySelectorAll<HTMLElement>("[data-claim]").forEach((node) => {
    const claim = byId.get(node.dataset.claim!);
    node.textContent = claim ? claim.text : "";
  });
  const list = document.querySelector<HTMLElement>("#evidence")!;
  list.replaceChildren(...data.claims.map((c) => {
    const li = el("li");
    li.append(el("span", c.id, "fig"), document.createTextNode(` ${c.label}: `));
    c.evidence.forEach((e, i) => { if (i) li.append(document.createTextNode(", ")); li.append(el("code", e)); });
    return li;
  }));
}

// Dot record: repetitions left to right in seed order, gap on the vertical axis, writing-paper guide lines behind.
const X0 = 64, X1 = 572, Y0 = 20, Y1 = 262, LO = -0.03, HI = 0.04;
const yOf = (g: number): number => Y1 - ((g - LO) / (HI - LO)) * (Y1 - Y0);
const xOf = (i: number): number => X0 + (i / (reps.length - 1)) * (X1 - X0);

function drawRecord(): void {
  const root = document.querySelector<SVGSVGElement>("#dot-record")!;
  root.replaceChildren();
  const [lo, hi] = data.primary.ci95;
  root.append(svg("rect", { class: "band", x: X0 - 10, y: yOf(hi), width: X1 - X0 + 20, height: yOf(lo) - yOf(hi) }));
  for (const t of [-0.03, -0.01, 0.01, 0.03]) root.append(svg("line", { class: "rule-mid", x1: X0 - 10, x2: X1 + 10, y1: yOf(t), y2: yOf(t) }));
  for (const t of [-0.02, 0, 0.02, 0.04]) {
    root.append(svg("line", { class: t === 0 ? "rule-base" : "rule-top", x1: X0 - 10, x2: X1 + 10, y1: yOf(t), y2: yOf(t) }));
    root.append(svg("text", { class: "tick", x: X0 - 16, y: yOf(t) + 4, "text-anchor": "end" }, t === 0 ? "0" : signed(t).replace(/0+$/, "")));
  }
  root.append(svg("line", { class: "mean", x1: X0 - 10, x2: X1 + 10, y1: yOf(data.primary.mean_diff), y2: yOf(data.primary.mean_diff) }));
  root.append(svg("path", { class: "paper", d: `M ${X1 + 12} ${yOf(data.paper_gap)} l 8 -5 v 10 z` }));
  root.append(svg("text", { class: "tick", x: X1 + 24, y: yOf(data.paper_gap) + 4 }, "paper"));
  reps.forEach((r, i) => root.append(svg("circle", { class: "dot", cx: xOf(i), cy: yOf(r.gap), r: 4, "data-seed": r.seed })));
  root.append(svg("circle", { id: "ring-b", class: "ring ring-b", r: 8, cx: -20, cy: -20 }));
  root.append(svg("circle", { id: "ring-a", class: "ring ring-a", r: 8, cx: -20, cy: -20 }));
  root.append(svg("text", { class: "axis", x: X0, y: 292 }, "Repetitions in seed order"));
}

function placeRing(id: string, r: Repetition): void {
  const ring = document.querySelector<SVGCircleElement>(`#${id}`)!;
  ring.setAttribute("cx", String(xOf(order(r) - 1)));
  ring.setAttribute("cy", String(yOf(r.gap)));
}

function card(target: HTMLElement, r: Repetition, letter: "a" | "b"): void {
  const title = el("h3", `${letter.toUpperCase()}: seed ${r.seed}`);
  title.id = `card-${letter}-title`;
  const meta = el("p", `Repetition ${order(r)} of ${reps.length} in seed order, ${r.n} students, file ${r.source}`, "muted small");
  const table = el("table");
  const head = el("tr");
  head.append(el("th", "Model"), el("th", "Accuracy"), el("th", `Right of ${r.n}`));
  head.querySelectorAll("th").forEach((th) => th.setAttribute("scope", "col"));
  const body = el("tbody");
  for (const m of data.models) {
    const row = el("tr", undefined, m.key === "maskmlp" || m.key === "mlp_indicator" ? "pair" : undefined);
    const name = el("th", m.label);
    name.setAttribute("scope", "row");
    row.append(name, el("td", r.accuracy[m.key].toFixed(4)), el("td", String(r.correct[m.key])));
    body.append(row);
  }
  const thead = el("thead");
  thead.append(head);
  table.append(thead, body);
  const region = el("div", undefined, "scroll-region");
  region.setAttribute("role", "region");
  region.setAttribute("aria-label", `Model accuracies for seed ${r.seed}`);
  region.tabIndex = 0;
  region.append(table);
  const more = r.correct.maskmlp - r.correct.mlp_indicator;
  const word = more === 0 ? "the same number of students right" : `${Math.abs(more)} ${more > 0 ? "more" : "fewer"} students right of ${r.n}`;
  const gap = el("p", `MaskMLP minus MLP (Indicator): ${signed(r.gap)}, ${word}`, "gap");
  target.replaceChildren(title, meta, region, gap);
}

function render(a: Repetition, b: Repetition): void {
  card(document.querySelector<HTMLElement>("#card-a")!, a, "a");
  card(document.querySelector<HTMLElement>("#card-b")!, b, "b");
  placeRing("ring-a", a);
  placeRing("ring-b", b);
  document.querySelector<HTMLElement>("#result")!.textContent =
    `Seed ${a.seed}: gap ${signed(a.gap)}. Seed ${b.seed}: gap ${signed(b.gap)}. Both repetitions use the same ${a.n} students.`;
  selA.value = String(a.seed);
  selB.value = String(b.seed);
  writePrefs(PREFS_KEY, { a: a.seed, b: b.seed });
}

function current(): [Repetition, Repetition] {
  return [bySeed(Number(selA.value)) ?? reps[0], bySeed(Number(selB.value)) ?? reps[0]];
}

function setupBench(): void {
  const options = (): HTMLOptionElement[] => reps.map((r) => {
    const o = el("option", `Seed ${r.seed}, gap ${signed(r.gap)}`);
    o.value = String(r.seed);
    return o;
  });
  selA.replaceChildren(...options());
  selB.replaceChildren(...options());
  const saved = readPrefs<{ a: number; b: number }>(PREFS_KEY, { a: data.saved_example, b: data.compare_default });
  const a = bySeed(Number(saved.a)) ?? bySeed(data.saved_example)!;
  const b = bySeed(Number(saved.b)) ?? bySeed(data.compare_default)!;
  render(a, b);

  const ex = bySeed(data.saved_example)!;
  document.querySelector<HTMLElement>("#saved-example")!.textContent =
    `Seed ${ex.seed}, the repetition nearest the mean gap: MaskMLP got ${ex.correct.maskmlp} of ${ex.n} students right and MLP (Indicator) ${ex.correct.mlp_indicator}, a gap of ${signed(ex.gap)}.`;

  const play = document.querySelector<HTMLButtonElement>("#play")!;
  const pause = document.querySelector<HTMLButtonElement>("#pause")!;
  const state = document.querySelector<HTMLElement>("#playstate")!;
  play.hidden = reducedMotion.matches;
  state.hidden = reducedMotion.matches;
  if (wired) return;
  wired = true;
  selA.addEventListener("change", () => render(...current()));
  selB.addEventListener("change", () => render(...current()));
  document.querySelector("#open-example")!.addEventListener("click", () => {
    render(bySeed(data.saved_example)!, current()[1]);
    document.querySelector("#bench")!.scrollIntoView({ block: "start" });
    selA.focus();
  });
  document.querySelector("#export")!.addEventListener("click", () => {
    const [a, b] = current();
    downloadJson(`maskmlp-refold-seed-${a.seed}-vs-${b.seed}.json`, { kind: "school-split repetition comparison", a, b }, data, ["C1", "C2", "C4"]);
  });
  playback = new Playback(reps.length, 700, (i) => render(reps[i], current()[1]), (s) => {
    state.textContent = s === "playing" ? "playing" : s === "paused" ? "paused" : "done, all repetitions shown";
    play.hidden = s === "playing" || reducedMotion.matches;
    pause.hidden = s !== "playing";
  });
  play.addEventListener("click", () => { playback!.jump(0); playback!.play(); pause.focus(); });
  pause.addEventListener("click", () => { playback!.pause(); play.focus(); });
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const loaded = (await loadData()) as Bench;
    if (!Array.isArray(loaded.school_repetitions) || loaded.school_repetitions.length < 2 || !Array.isArray(loaded.models)) throw new Error("unexpected data shape");
    data = loaded;
    reps = loaded.school_repetitions;
    fillClaims();
    drawRecord();
    setupBench();
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
