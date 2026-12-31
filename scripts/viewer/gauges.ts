import type { Mesh, MeshStandardMaterial, Texture, WebGLRenderer } from "three";
import { CHAMPION_MODEL_BUDGET } from "./budget";

export interface Measured { readonly name: string; readonly mesh: Mesh; readonly champion: boolean }
interface Weight { readonly triangles: number; readonly corners: number; readonly pictures: readonly Texture[] }

const MEBIBYTE = 1024 * 1024, MIPMAPS = 4 / 3, FRAMES = 120, REFRESH_SECONDS = 0.25;
const SMOOTH_FRAME = 1000 / 60, GRAPH_TOP = 34, NANOSECONDS = 1e6;
const whole = (value: number): string => Math.round(value).toLocaleString("en-US");
const milliseconds = (value: number): string => `${value.toFixed(2)} ms`;
const mebibytes = (value: number): string => `${(value / MEBIBYTE).toFixed(1)} MiB`;
const mean = (values: readonly number[]): number => values.reduce((sum, value) => sum + value, 0) / Math.max(values.length, 1);

function bytesOf({ image, generateMipmaps }: Texture): number {
  const { width, height } = image as { readonly width: number; readonly height: number };
  // The viewer uploads WebP as RGBA8. Exclude mip levels when disabled.
  return width * height * 4 * (generateMipmaps ? MIPMAPS : 1);
}

function weigh(mesh: Mesh): Weight {
  const { map, normalMap } = mesh.material as MeshStandardMaterial;
  return { triangles: mesh.geometry.getIndex()!.count / 3, corners: mesh.geometry.getAttribute("position").count, pictures: [map, normalMap].filter((it): it is Texture => it !== null) };
}

/** How long the graphics card works on a picture. Its answer comes some frames later, and not every browser gives one. */
class CardClock {
  private readonly extension: { readonly TIME_ELAPSED_EXT: number; readonly GPU_DISJOINT_EXT: number } | null;
  private readonly waiting: WebGLQuery[] = [];

  constructor(private readonly gl: WebGL2RenderingContext) {
    this.extension = gl.getExtension("EXT_disjoint_timer_query_webgl2");
  }

  time(draw: () => void): void {
    const { gl, extension, waiting } = this;
    if (!extension || waiting.length > 8) { draw(); return; }
    const query = gl.createQuery()!;
    gl.beginQuery(extension.TIME_ELAPSED_EXT, query);
    draw();
    gl.endQuery(extension.TIME_ELAPSED_EXT);
    waiting.push(query);
  }

  read(out: number[]): void {
    const { gl, extension, waiting } = this;
    if (!extension) return;
    const broken = gl.getParameter(extension.GPU_DISJOINT_EXT) as boolean;
    while (waiting.length && gl.getQueryParameter(waiting[0]!, gl.QUERY_RESULT_AVAILABLE)) {
      const query = waiting.shift()!;
      if (!broken) out.push((gl.getQueryParameter(query, gl.QUERY_RESULT) as number) / NANOSECONDS);
      gl.deleteQuery(query);
    }
  }
}

export class Gauges {
  private readonly panel = document.querySelector<HTMLElement>("#gauges")!;
  private readonly graph = document.createElement("canvas");
  private readonly table = document.createElement("table");
  private readonly clock: CardClock;
  private readonly weights = new WeakMap<Mesh, Weight>();
  private readonly frames: number[] = [];
  private readonly work: number[] = [];
  private readonly card: number[] = [];
  private since = 0;

  constructor(private readonly renderer: WebGLRenderer, private readonly shown: () => readonly Measured[]) {
    this.clock = new CardClock(renderer.getContext() as WebGL2RenderingContext);
    this.graph.width = FRAMES * 2;
    this.graph.height = 48;
    this.panel.append(this.graph, this.table);
  }

  get open(): boolean { return !this.panel.hidden; }

  toggle(): boolean {
    this.panel.hidden = !this.panel.hidden;
    for (const list of [this.frames, this.work, this.card]) list.length = 0;
    if (this.open) this.write();
    return this.open;
  }

  frame(between: number, run: () => void, draw: () => void): void {
    if (!this.open) { run(); draw(); return; }
    const start = performance.now();
    run();
    this.clock.time(draw);
    this.keep(this.work, performance.now() - start);
    this.keep(this.frames, between);
    this.clock.read(this.card);
    if (this.card.length > FRAMES) this.card.splice(0, this.card.length - FRAMES);
    this.since += between / 1000;
    if (this.since > REFRESH_SECONDS) { this.since = 0; this.write(); }
  }

  private keep(list: number[], value: number): void {
    list.push(value);
    if (list.length > FRAMES) list.shift();
  }

  private weightOf(mesh: Mesh): Weight {
    let weight = this.weights.get(mesh);
    if (!weight) this.weights.set(mesh, weight = weigh(mesh));
    return weight;
  }

  private write(): void {
    const { frames, work, card, renderer } = this, budget = CHAMPION_MODEL_BUDGET;
    const pieces = this.shown().map(({ name, mesh, champion }) => ({ name, champion, ...this.weightOf(mesh) }));
    const own = pieces.filter(({ champion }) => champion);
    const counted = new Set<object>();
    const bytes = new Map(pieces.map((piece) => [piece, piece.pictures.filter(({ source }) => !counted.has(source) && counted.add(source)).reduce((total, picture) => total + bytesOf(picture), 0)]));
    const sum = (key: "triangles" | "corners"): number => own.reduce((total, piece) => total + piece[key], 0);
    const rows: HTMLTableRowElement[] = [];
    const row = (cells: readonly string[], kind = ""): void => {
      const line = document.createElement("tr");
      line.className = kind;
      for (const text of cells) line.insertCell().textContent = text;
      rows.push(line);
    };
    const against = (label: string, value: number, limit: number, text: (value: number) => string): void => row([label, text(value), text(limit)], value > limit ? "over" : "");
    const timed = (label: string, values: readonly number[]): void => row([label, values.length ? milliseconds(mean(values)) : "–", ""]);
    row(["Speed", "Now", ""], "head");
    row(["FPS", frames.length ? whole(1000 / mean(frames)) : "–", ""]);
    timed("Frame", frames);
    row(["Slowest frame", frames.length ? milliseconds(Math.max(...frames)) : "–", ""]);
    timed("Processor", work);
    timed("Graphics card", card);
    row(["Visible model", "Now", "Budget"], "head");
    against("Triangles", sum("triangles"), budget.triangles, whole);
    against("Est. textures", own.reduce((total, piece) => total + bytes.get(piece)!, 0), budget.textureBytes, mebibytes);
    against("Base draws", own.length, budget.drawCalls, whole);
    row(["Corners", whole(sum("corners")), ""]);
    row(["Parts", "Triangles", "Textures"], "head");
    for (const piece of pieces) row([piece.name, whole(piece.triangles), mebibytes(bytes.get(piece)!)]);
    row(["Whole scene", "Now", ""], "head");
    row(["Triangles", whole(renderer.info.render.triangles), ""]);
    row(["Draw calls", whole(renderer.info.render.calls), ""]);
    this.table.replaceChildren(...rows);
    this.plot();
  }

  private plot(): void {
    const { graph, frames } = this, pen = graph.getContext("2d")!;
    const high = (value: number): number => Math.min(value / GRAPH_TOP, 1) * graph.height;
    pen.clearRect(0, 0, graph.width, graph.height);
    frames.forEach((value, i) => {
      pen.fillStyle = value > SMOOTH_FRAME * 1.25 ? "#ff7a5c" : "#8fd19a";
      pen.fillRect(i * 2, graph.height - high(value), 1.5, high(value));
    });
    pen.fillStyle = "#fff6";
    pen.fillRect(0, graph.height - high(SMOOTH_FRAME), graph.width, 1);
  }
}
