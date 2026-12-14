// Geometria dinâmica em SVG: pontos livres que se arrastam e construções que dependem deles
// (retas, segmentos, círculos, ponto médio, perpendicular, paralela, mediatriz, bissetriz,
// interseções, polígonos) e medidas (distância, ângulo, área). Tudo é recalculado em ordem
// a cada movimento: cada objeto só depende de objetos criados antes dele.
//
// A janela "Álgebra" mostra coordenadas, equações e medidas; o botão → de cada linha guarda o
// objeto na calculadora (ponto como vetor [x, y], reta e círculo como expressão igual a zero,
// medidas como número).

import * as estado from "./estado";
import { corSlot, css } from "./grafico";
import type { Motor } from "./motor";
import { botao, criarDialogo } from "./painel";
import type { Opcoes } from "./tipos";

// ------------------------------------------------------------------ modelo

type Id = string;

export type Objeto =
  | { id: Id; nome: string; tipo: "ponto"; x: number; y: number }
  | { id: Id; nome: string; tipo: "medio"; a: Id; b: Id }
  | { id: Id; nome: string; tipo: "intersecao"; a: Id; b: Id; k: number }
  | { id: Id; nome: string; tipo: "segmento" | "reta" | "semirreta" | "mediatriz" | "distancia"; a: Id; b: Id }
  | { id: Id; nome: string; tipo: "perpendicular" | "paralela"; linha: Id; ponto: Id }
  | { id: Id; nome: string; tipo: "bissetriz" | "angulo" | "circulo3"; a: Id; b: Id; c: Id }
  | { id: Id; nome: string; tipo: "circulo"; a: Id; b: Id }
  | { id: Id; nome: string; tipo: "poligono"; pontos: Id[] };

type V = { x: number; y: number };
export type Geo =
  | { kind: "ponto"; p: V }
  | { kind: "linha"; p: V; d: V; limite: "reta" | "segmento" | "semirreta" }
  | { kind: "circulo"; c: V; r: number }
  | { kind: "poligono"; pts: V[]; area: number; perimetro: number }
  | { kind: "medida"; valor: number; unidade: "" | "°"; ancora: V };

const sub = (a: V, b: V): V => ({ x: a.x - b.x, y: a.y - b.y });
const soma = (a: V, b: V): V => ({ x: a.x + b.x, y: a.y + b.y });
const mul = (a: V, k: number): V => ({ x: a.x * k, y: a.y * k });
const dot = (a: V, b: V) => a.x * b.x + a.y * b.y;
const cross = (a: V, b: V) => a.x * b.y - a.y * b.x;
const norma = (a: V) => Math.hypot(a.x, a.y);
const unit = (a: V): V => mul(a, 1 / norma(a));
const perp = (a: V): V => ({ x: -a.y, y: a.x });
const EPS = 1e-12;

function interseccoes(g1: Geo, g2: Geo): V[] {
  if (g1.kind === "linha" && g2.kind === "linha") {
    const den = cross(g1.d, g2.d);
    if (Math.abs(den) < EPS) return [];
    const t = cross(sub(g2.p, g1.p), g2.d) / den;
    return [soma(g1.p, mul(g1.d, t))];
  }
  if (g1.kind === "circulo" && g2.kind === "linha") return interseccoes(g2, g1);
  if (g1.kind === "linha" && g2.kind === "circulo") {
    const d = unit(g1.d);
    const f = sub(g1.p, g2.c);
    const b = dot(f, d);
    const disc = b * b - (dot(f, f) - g2.r * g2.r);
    if (disc < -EPS) return [];
    const s = Math.sqrt(Math.max(disc, 0));
    return [soma(g1.p, mul(d, -b - s)), soma(g1.p, mul(d, -b + s))];
  }
  if (g1.kind === "circulo" && g2.kind === "circulo") {
    const d = norma(sub(g2.c, g1.c));
    if (d < EPS || d > g1.r + g2.r + EPS || d < Math.abs(g1.r - g2.r) - EPS) return [];
    const a = (g1.r * g1.r - g2.r * g2.r + d * d) / (2 * d);
    const h = Math.sqrt(Math.max(g1.r * g1.r - a * a, 0));
    const u = unit(sub(g2.c, g1.c));
    const m = soma(g1.c, mul(u, a));
    return [soma(m, mul(perp(u), h)), soma(m, mul(perp(u), -h))];
  }
  return [];
}

/** Ponto dentro dos limites de um segmento ou semirreta (interseção só vale nesse trecho). */
function dentro(g: Geo, p: V): boolean {
  if (g.kind !== "linha" || g.limite === "reta") return true;
  const t = dot(sub(p, g.p), g.d) / dot(g.d, g.d);
  return t >= -1e-9 && (g.limite === "semirreta" || t <= 1 + 1e-9);
}

export function calcular(objetos: Objeto[]): Map<Id, Geo> {
  const g = new Map<Id, Geo>();
  const pt = (id: Id) => {
    const o = g.get(id);
    return o?.kind === "ponto" ? o.p : undefined;
  };
  for (const o of objetos) {
    let r: Geo | undefined;
    switch (o.tipo) {
      case "ponto":
        r = { kind: "ponto", p: { x: o.x, y: o.y } };
        break;
      case "medio": {
        const a = pt(o.a), b = pt(o.b); // prettier-ignore
        if (a && b) r = { kind: "ponto", p: mul(soma(a, b), 0.5) };
        break;
      }
      case "intersecao": {
        const ga = g.get(o.a), gb = g.get(o.b); // prettier-ignore
        if (ga && gb) {
          const ps = interseccoes(ga, gb);
          const p = ps[o.k];
          if (p && dentro(ga, p) && dentro(gb, p)) r = { kind: "ponto", p };
        }
        break;
      }
      case "segmento":
      case "reta":
      case "semirreta": {
        const a = pt(o.a), b = pt(o.b); // prettier-ignore
        if (a && b && norma(sub(b, a)) > EPS) r = { kind: "linha", p: a, d: sub(b, a), limite: o.tipo };
        break;
      }
      case "mediatriz": {
        const a = pt(o.a), b = pt(o.b); // prettier-ignore
        if (a && b && norma(sub(b, a)) > EPS) r = { kind: "linha", p: mul(soma(a, b), 0.5), d: perp(sub(b, a)), limite: "reta" };
        break;
      }
      case "perpendicular":
      case "paralela": {
        const l = g.get(o.linha), p = pt(o.ponto); // prettier-ignore
        if (l?.kind === "linha" && p) r = { kind: "linha", p, d: o.tipo === "paralela" ? l.d : perp(l.d), limite: "reta" };
        break;
      }
      case "bissetriz": {
        const a = pt(o.a), b = pt(o.b), c = pt(o.c); // prettier-ignore
        if (a && b && c && norma(sub(a, b)) > EPS && norma(sub(c, b)) > EPS) {
          let d = soma(unit(sub(a, b)), unit(sub(c, b)));
          if (norma(d) < 1e-9) d = perp(sub(a, b)); // ângulo raso
          r = { kind: "linha", p: b, d, limite: "reta" };
        }
        break;
      }
      case "circulo": {
        const a = pt(o.a), b = pt(o.b); // prettier-ignore
        if (a && b) r = { kind: "circulo", c: a, r: norma(sub(b, a)) };
        break;
      }
      case "circulo3": {
        const a = pt(o.a), b = pt(o.b), c = pt(o.c); // prettier-ignore
        if (a && b && c) {
          const d = 2 * (a.x * (b.y - c.y) + b.x * (c.y - a.y) + c.x * (a.y - b.y));
          if (Math.abs(d) > EPS) {
            const a2 = dot(a, a), b2 = dot(b, b), c2 = dot(c, c); // prettier-ignore
            const centro = {
              x: (a2 * (b.y - c.y) + b2 * (c.y - a.y) + c2 * (a.y - b.y)) / d,
              y: (a2 * (c.x - b.x) + b2 * (a.x - c.x) + c2 * (b.x - a.x)) / d,
            };
            r = { kind: "circulo", c: centro, r: norma(sub(a, centro)) };
          }
        }
        break;
      }
      case "poligono": {
        const pts = o.pontos.map(pt);
        if (pts.every(Boolean) && pts.length >= 3) {
          const ps = pts as V[];
          let area = 0, perimetro = 0; // prettier-ignore
          ps.forEach((p, k) => {
            const q = ps[(k + 1) % ps.length];
            area += cross(p, q);
            perimetro += norma(sub(q, p));
          });
          r = { kind: "poligono", pts: ps, area: Math.abs(area) / 2, perimetro };
        }
        break;
      }
      case "distancia": {
        const a = pt(o.a), b = pt(o.b); // prettier-ignore
        if (a && b) r = { kind: "medida", valor: norma(sub(b, a)), unidade: "", ancora: mul(soma(a, b), 0.5) };
        break;
      }
      case "angulo": {
        const a = pt(o.a), b = pt(o.b), c = pt(o.c); // prettier-ignore
        if (a && b && c && norma(sub(a, b)) > EPS && norma(sub(c, b)) > EPS) {
          const u = sub(a, b), v = sub(c, b); // prettier-ignore
          const ang = (Math.atan2(Math.abs(cross(u, v)), dot(u, v)) * 180) / Math.PI;
          r = { kind: "medida", valor: ang, unidade: "°", ancora: b };
        }
        break;
      }
    }
    if (r) g.set(o.id, r);
  }
  return g;
}

/** Objetos que dependem (direta ou indiretamente) de `id`, incluindo ele. */
function dependentes(objetos: Objeto[], id: Id): Set<Id> {
  const fora = new Set([id]);
  for (const o of objetos) {
    const pais = Object.entries(o)
      .filter(([k]) => ["a", "b", "c", "linha", "ponto"].includes(k))
      .map(([, v]) => v as Id)
      .concat(o.tipo === "poligono" ? o.pontos : []);
    if (pais.some((p) => fora.has(p))) fora.add(o.id);
  }
  return fora;
}

// ------------------------------------------------------------------ texto

const num = (v: number, casas = 4) => {
  const r = Number(v.toFixed(casas));
  return (Object.is(r, -0) ? 0 : r).toString().replace("-", "−");
};
const exato = (v: number) => {
  const r = Number(v.toPrecision(12));
  return String(Object.is(r, -0) ? 0 : r);
};

/** Equação a·x + b·y = c com coeficientes "bonitos" (normalizados). */
function equacaoReta(g: Extract<Geo, { kind: "linha" }>): { texto: string; expr: string } {
  let a = -g.d.y, b = g.d.x; // prettier-ignore
  const n = Math.max(Math.abs(a), Math.abs(b));
  a /= n;
  b /= n;
  if (a < -1e-12 || (Math.abs(a) < 1e-12 && b < 0)) [a, b] = [-a, -b];
  const c = a * g.p.x + b * g.p.y;
  const termo = (k: number, v: string, primeiro: boolean) => {
    if (Math.abs(k) < 1e-12) return "";
    const s = k < 0 ? (primeiro ? "−" : " − ") : primeiro ? "" : " + ";
    const m = Math.abs(k);
    return `${s}${Math.abs(m - 1) < 1e-12 ? "" : num(m)}${v}`;
  };
  const lado = (termo(a, "x", true) + termo(b, "y", Math.abs(a) < 1e-12)).trim();
  return {
    texto: `${lado} = ${num(c)}`,
    expr: `(${exato(a)})*x + (${exato(b)})*y - (${exato(c)})`,
  };
}

function descrever(o: Objeto, g: Geo | undefined, nomes: Map<Id, string>): { texto: string; definicao: string } {
  const n = (id: Id) => nomes.get(id) ?? "?";
  if (!g) return { texto: `${o.nome}: indefinido`, definicao: "" };
  switch (g.kind) {
    case "ponto":
      return { texto: `${o.nome} = (${num(g.p.x)}, ${num(g.p.y)})`, definicao: `${o.nome} := [${exato(g.p.x)}, ${exato(g.p.y)}]` };
    case "linha": {
      if (g.limite === "segmento") {
        const comp = norma(g.d);
        return { texto: `${o.nome} = ${num(comp)} (segmento ${n((o as { a: Id }).a)}${n((o as { b: Id }).b)})`, definicao: `${o.nome} := ${exato(comp)}` };
      }
      const eq = equacaoReta(g);
      return { texto: `${o.nome}: ${eq.texto}`, definicao: `${o.nome} := ${eq.expr}` };
    }
    case "circulo": {
      const parte = (v: number, s: string) => (Math.abs(v) < 1e-12 ? `${s}²` : `(${s} ${v > 0 ? "−" : "+"} ${num(Math.abs(v))})²`);
      return {
        texto: `${o.nome}: ${parte(g.c.x, "x")} + ${parte(g.c.y, "y")} = ${num(g.r * g.r)}  (r = ${num(g.r)})`,
        definicao: `${o.nome} := (x - (${exato(g.c.x)}))^2 + (y - (${exato(g.c.y)}))^2 - (${exato(g.r * g.r)})`,
      };
    }
    case "poligono":
      return { texto: `${o.nome}: área = ${num(g.area)}, perímetro = ${num(g.perimetro)}`, definicao: `${o.nome} := ${exato(g.area)}` };
    case "medida":
      return { texto: `${o.nome} = ${num(g.valor)}${g.unidade}`, definicao: `${o.nome} := ${exato(g.valor)}` };
  }
}

// ------------------------------------------------------------------ ferramentas

type Ferramenta =
  | "mover" | "ponto" | "segmento" | "reta" | "semirreta" | "circulo" | "circulo3" | "medio"
  | "perpendicular" | "paralela" | "mediatriz" | "bissetriz" | "intersecao" | "poligono"
  | "distancia" | "angulo" | "apagar"; // prettier-ignore

const FERRAMENTAS: { id: Ferramenta; rotulo: string; dica: string; passos?: string[] }[] = [
  { id: "mover", rotulo: "↖ Mover", dica: "Arraste pontos livres; arraste o fundo para deslocar a vista; roda do mouse = zoom" },
  { id: "ponto", rotulo: "• Ponto", dica: "Clique para criar um ponto" },
  { id: "segmento", rotulo: "Segmento", dica: "Dois pontos", passos: ["ponto", "ponto"] },
  { id: "reta", rotulo: "Reta", dica: "Dois pontos", passos: ["ponto", "ponto"] },
  { id: "semirreta", rotulo: "Semirreta", dica: "Origem e outro ponto", passos: ["ponto", "ponto"] },
  { id: "circulo", rotulo: "Círculo", dica: "Centro e um ponto do círculo", passos: ["ponto", "ponto"] },
  { id: "circulo3", rotulo: "Círculo (3 pts)", dica: "Três pontos do círculo", passos: ["ponto", "ponto", "ponto"] },
  { id: "medio", rotulo: "Ponto médio", dica: "Dois pontos", passos: ["ponto", "ponto"] },
  { id: "perpendicular", rotulo: "Perpendicular", dica: "Uma reta (ou segmento) e um ponto", passos: ["linha", "ponto"] },
  { id: "paralela", rotulo: "Paralela", dica: "Uma reta (ou segmento) e um ponto", passos: ["linha", "ponto"] },
  { id: "mediatriz", rotulo: "Mediatriz", dica: "Dois pontos", passos: ["ponto", "ponto"] },
  { id: "bissetriz", rotulo: "Bissetriz", dica: "Três pontos; o vértice é o do meio", passos: ["ponto", "ponto", "ponto"] },
  { id: "intersecao", rotulo: "Interseção", dica: "Dois objetos (retas, segmentos, círculos)", passos: ["curva", "curva"] },
  { id: "poligono", rotulo: "Polígono", dica: "Clique nos vértices e feche no primeiro" },
  { id: "distancia", rotulo: "Distância", dica: "Dois pontos", passos: ["ponto", "ponto"] },
  { id: "angulo", rotulo: "Ângulo", dica: "Três pontos; o vértice é o do meio", passos: ["ponto", "ponto", "ponto"] },
  { id: "apagar", rotulo: "Apagar", dica: "Clique num objeto para apagá-lo (e o que depende dele)" },
];

const LETRAS_PONTO = "ABCDFGHJKLMNOPQRSTUVWXYZ".split(""); // sem E e I (constante e e unidade imaginária)
const LETRAS_OBJ = "abcdfghklmnpqrstuvwz".split(""); // sem e, i, j, o, x, y

interface Vista {
  cx: number;
  cy: number;
  escala: number; // pixels por unidade
}

interface EstadoGeometria {
  objetos: Objeto[];
  vista: Vista;
  grade: boolean;
  encaixar: boolean;
  proximo: number;
}

export function abrirGeometria({
  motor,
  opcoes,
  aoGuardar,
}: {
  motor: Motor;
  opcoes: () => Opcoes;
  aoGuardar: () => Promise<void>;
}): void {
  const salvo = estado.estadoGeometria() as Partial<EstadoGeometria>;
  const est: EstadoGeometria = {
    objetos: Array.isArray(salvo.objetos) ? salvo.objetos : [],
    vista: salvo.vista ?? { cx: 0, cy: 0, escala: 50 },
    grade: salvo.grade ?? true,
    encaixar: salvo.encaixar ?? true,
    proximo: salvo.proximo ?? 1,
  };
  if (!est.objetos.length && !salvo.objetos) {
    // exemplo: triângulo com o círculo circunscrito
    est.objetos = [
      { id: "p1", nome: "A", tipo: "ponto", x: -3, y: -1 },
      { id: "p2", nome: "B", tipo: "ponto", x: 3, y: -2 },
      { id: "p3", nome: "C", tipo: "ponto", x: 1, y: 3 },
      { id: "o4", nome: "a", tipo: "poligono", pontos: ["p1", "p2", "p3"] },
      { id: "o5", nome: "b", tipo: "circulo3", a: "p1", b: "p2", c: "p3" },
      { id: "o6", nome: "c", tipo: "angulo", a: "p2", b: "p1", c: "p3" },
    ];
    est.proximo = 7;
  }
  const historico: string[] = [];
  let ferramenta: Ferramenta = "mover";
  let escolhidos: Id[] = [];
  let geos = new Map<Id, Geo>();
  const salvar = () => estado.salvarEstadoGeometria(est);
  const guardarHistorico = () => {
    historico.push(JSON.stringify(est.objetos));
    if (historico.length > 80) historico.shift();
  };

  const { dlg, header, corpo } = criarDialogo("painel-geometria", "Geometria", "painel-geometria");

  // ---- barra de ferramentas
  const barra = document.createElement("div");
  barra.className = "geo-ferramentas";
  barra.setAttribute("role", "toolbar");
  for (const f of FERRAMENTAS) {
    const b = botao(f.rotulo, f.dica, () => escolherFerramenta(f.id));
    b.dataset.ferramenta = f.id;
    barra.append(b);
  }
  const opcoesBarra = document.createElement("div");
  opcoesBarra.className = "geo-opcoes";
  const chk = (rotulo: string, valor: boolean, mudar: (v: boolean) => void) => {
    const l = document.createElement("label");
    const i = document.createElement("input");
    i.type = "checkbox";
    i.checked = valor;
    i.addEventListener("change", () => (mudar(i.checked), salvar(), desenhar()));
    l.append(i, ` ${rotulo}`);
    return l;
  };
  opcoesBarra.append(
    chk("Grade", est.grade, (v) => (est.grade = v)),
    chk("Encaixar na grade", est.encaixar, (v) => (est.encaixar = v)),
    botao("↶ Desfazer", "Desfaz a última alteração (Ctrl+Z)", () => desfazer()),
    botao("+", "Aproximar", () => zoom(1.4)),
    botao("−", "Afastar", () => zoom(1 / 1.4)),
    botao("Centralizar", "Volta a vista para a origem", () => {
      est.vista = { cx: 0, cy: 0, escala: 50 };
      salvar();
      desenhar();
    }),
    botao("Limpar", "Apaga toda a construção", () => {
      if (!est.objetos.length) return;
      guardarHistorico();
      est.objetos = [];
      est.proximo = 1;
      alterou();
    }),
  );
  header.insertBefore(opcoesBarra, header.querySelector(".fechar"));

  const area = document.createElement("div");
  area.className = "geo-area";
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.classList.add("geo-svg");
  svg.setAttribute("role", "img");
  svg.setAttribute("aria-label", "Construção geométrica");
  const lateral = document.createElement("aside");
  lateral.className = "geo-algebra";
  const tituloAlg = document.createElement("h3");
  tituloAlg.textContent = "Álgebra";
  const lista = document.createElement("ul");
  lista.className = "geo-lista";
  lateral.append(tituloAlg, lista);
  const dica = document.createElement("div");
  dica.className = "grafico-status geo-dica";
  dica.setAttribute("role", "status");
  const centro = document.createElement("div");
  centro.className = "geo-centro";
  centro.append(svg, dica);
  area.append(centro, lateral);
  corpo.append(barra, area);

  // ---- coordenadas
  let largura = 800, altura = 600; // prettier-ignore
  const tela = (p: V): V => ({
    x: largura / 2 + (p.x - est.vista.cx) * est.vista.escala,
    y: altura / 2 - (p.y - est.vista.cy) * est.vista.escala,
  });
  const mundo = (x: number, y: number): V => ({
    x: est.vista.cx + (x - largura / 2) / est.vista.escala,
    y: est.vista.cy - (y - altura / 2) / est.vista.escala,
  });
  const passoGrade = () => {
    const alvo = 60 / est.vista.escala;
    const p10 = 10 ** Math.floor(Math.log10(alvo));
    return [1, 2, 5, 10].map((k) => k * p10).find((v) => v >= alvo) ?? p10 * 10;
  };
  const encaixar = (p: V): V => {
    if (!est.encaixar) return p;
    const passo = passoGrade() / 2;
    const q = { x: Math.round(p.x / passo) * passo, y: Math.round(p.y / passo) * passo };
    return norma(sub(q, p)) * est.vista.escala < 10 ? q : p;
  };

  function zoom(fator: number): void {
    est.vista.escala = Math.max(2, Math.min(5000, est.vista.escala * fator));
    salvar();
    desenhar();
  }

  // ---- nomes
  function novoNome(ponto: boolean): string {
    const usados = new Set(est.objetos.map((o) => o.nome));
    const letras = ponto ? LETRAS_PONTO : LETRAS_OBJ;
    for (let rodada = 0; ; rodada++)
      for (const l of letras) {
        const n = rodada ? `${l}${rodada}` : l;
        if (!usados.has(n)) return n;
      }
  }
  const novoId = () => `g${est.proximo++}`;

  // ---- acerto de clique (com o dedo, a área de toque é maior)
  let raioToque = 9;
  function acertar(sx: number, sy: number, filtro: (g: Geo) => boolean): Objeto | undefined {
    const m = mundo(sx, sy);
    let melhor: { o: Objeto; d: number } | undefined;
    for (const o of est.objetos) {
      const g = geos.get(o.id);
      if (!g || !filtro(g)) continue;
      let d = Infinity;
      if (g.kind === "ponto") d = norma(sub(tela(g.p), { x: sx, y: sy })) - 4; // pontos têm prioridade
      else if (g.kind === "linha") {
        let t = dot(sub(m, g.p), g.d) / dot(g.d, g.d);
        if (g.limite !== "reta") t = Math.max(0, g.limite === "segmento" ? Math.min(1, t) : t);
        d = norma(sub(m, soma(g.p, mul(g.d, t)))) * est.vista.escala;
      } else if (g.kind === "circulo") d = Math.abs(norma(sub(m, g.c)) - g.r) * est.vista.escala;
      else if (g.kind === "poligono") {
        d = Infinity;
        g.pts.forEach((p, k) => {
          const q = g.pts[(k + 1) % g.pts.length];
          const dd = sub(q, p);
          const t = Math.max(0, Math.min(1, dot(sub(m, p), dd) / dot(dd, dd)));
          d = Math.min(d, norma(sub(m, soma(p, mul(dd, t)))) * est.vista.escala);
        });
      } else if (g.kind === "medida") d = norma(sub(tela(g.ancora), { x: sx, y: sy })) - 2;
      if (d < raioToque && (!melhor || d < melhor.d)) melhor = { o, d };
    }
    return melhor?.o;
  }

  const ehPonto = (g: Geo) => g.kind === "ponto";
  const ehLinha = (g: Geo) => g.kind === "linha";
  const ehCurva = (g: Geo) => g.kind === "linha" || g.kind === "circulo";

  function pontoEm(sx: number, sy: number): Id {
    const o = acertar(sx, sy, ehPonto);
    if (o) return o.id;
    const p = encaixar(mundo(sx, sy));
    const novo: Objeto = { id: novoId(), nome: novoNome(true), tipo: "ponto", x: p.x, y: p.y };
    est.objetos.push(novo);
    geos = calcular(est.objetos);
    return novo.id;
  }

  // ---- construção
  function criar(tipo: Ferramenta, ids: Id[]): void {
    const nome = novoNome(false);
    const id = novoId();
    let novos: Objeto[] = [];
    switch (tipo) {
      case "segmento": case "reta": case "semirreta": case "mediatriz": case "distancia": case "circulo":
        novos = [{ id, nome, tipo, a: ids[0], b: ids[1] } as Objeto];
        break;
      case "medio":
        novos = [{ id, nome: novoNome(true), tipo: "medio", a: ids[0], b: ids[1] }];
        break;
      case "perpendicular": case "paralela":
        novos = [{ id, nome, tipo, linha: ids[0], ponto: ids[1] }];
        break;
      case "bissetriz": case "angulo": case "circulo3":
        novos = [{ id, nome, tipo, a: ids[0], b: ids[1], c: ids[2] } as Objeto];
        break;
      case "intersecao": {
        const ga = geos.get(ids[0]), gb = geos.get(ids[1]); // prettier-ignore
        const quantas = ga?.kind === "linha" && gb?.kind === "linha" ? 1 : 2;
        const usados = new Set(est.objetos.map((o) => o.nome));
        const nomes: string[] = [];
        for (const l of LETRAS_PONTO.concat(LETRAS_PONTO.map((l) => `${l}1`)))
          if (!usados.has(l) && nomes.length < quantas) nomes.push(l);
        novos = Array.from({ length: quantas }, (_, k) => ({
          id: k ? novoId() : id, nome: nomes[k], tipo: "intersecao" as const, a: ids[0], b: ids[1], k,
        })); // prettier-ignore
        break;
      }
      case "poligono":
        novos = [{ id, nome, tipo: "poligono", pontos: ids }];
        break;
    }
    est.objetos.push(...novos);
    alterou();
    const indefinidos = novos.filter((o) => !geos.get(o.id));
    if (indefinidos.length === novos.length)
      mostrarDica(tipo === "intersecao" ? "Esses objetos não se cruzam (agora): a interseção aparece quando se cruzarem" : "Objeto indefinido com esses pontos", true);
  }

  function escolherFerramenta(f: Ferramenta): void {
    ferramenta = f;
    escolhidos = [];
    for (const b of barra.querySelectorAll<HTMLButtonElement>("button"))
      b.setAttribute("aria-pressed", String(b.dataset.ferramenta === f));
    mostrarDica(FERRAMENTAS.find((x) => x.id === f)!.dica);
    desenhar();
  }

  function mostrarDica(texto: string, erro = false): void {
    dica.textContent = texto;
    dica.classList.toggle("erro", erro);
  }

  function clique(sx: number, sy: number): void {
    const def = FERRAMENTAS.find((f) => f.id === ferramenta)!;
    if (ferramenta === "ponto") {
      guardarHistorico();
      const p = encaixar(mundo(sx, sy));
      // clicar sobre um objeto não cria ponto preso a ele (por simplicidade): cria ponto livre
      est.objetos.push({ id: novoId(), nome: novoNome(true), tipo: "ponto", x: p.x, y: p.y });
      alterou();
      return;
    }
    if (ferramenta === "apagar") {
      const o = acertar(sx, sy, () => true);
      if (!o) return;
      guardarHistorico();
      const fora = dependentes(est.objetos, o.id);
      est.objetos = est.objetos.filter((x) => !fora.has(x.id));
      alterou();
      mostrarDica(`Apagado: ${o.nome}${fora.size > 1 ? ` e ${fora.size - 1} dependente(s)` : ""}`);
      return;
    }
    if (ferramenta === "poligono") {
      const existente = acertar(sx, sy, ehPonto);
      if (existente && escolhidos.length >= 3 && existente.id === escolhidos[0]) {
        criar("poligono", escolhidos);
        escolhidos = [];
        return;
      }
      if (!escolhidos.length) guardarHistorico();
      const id = pontoEm(sx, sy);
      if (!escolhidos.includes(id)) escolhidos.push(id);
      mostrarDica(`${escolhidos.length} vértice(s); clique no primeiro para fechar`);
      salvar();
      desenhar();
      return;
    }
    if (!def.passos) return;
    const passo = def.passos[escolhidos.length];
    if (!escolhidos.length) guardarHistorico();
    let id: Id | undefined;
    if (passo === "ponto") id = pontoEm(sx, sy);
    else {
      // perpendicular/paralela aceitam também o ponto primeiro
      const alvo = acertar(sx, sy, passo === "linha" ? ehLinha : ehCurva);
      if (!alvo && passo === "linha" && def.passos.includes("ponto")) {
        const p = acertar(sx, sy, ehPonto);
        if (p && !escolhidos.length) {
          // troca a ordem: guarda o ponto e espera a reta
          escolhidos = [p.id];
          mostrarDica("Agora a reta");
          desenhar();
          return;
        }
      }
      if (!alvo) return mostrarDica(passo === "linha" ? "Clique numa reta ou segmento" : "Clique numa reta, segmento ou círculo", true);
      id = alvo.id;
    }
    if (escolhidos.includes(id) && passo !== "ponto") return;
    escolhidos.push(id);
    // perpendicular com ponto primeiro: escolhidos = [ponto, linha]
    if ((ferramenta === "perpendicular" || ferramenta === "paralela") && escolhidos.length === 2 && geos.get(escolhidos[0])?.kind === "ponto")
      escolhidos.reverse();
    if (escolhidos.length === def.passos.length) {
      if (new Set(escolhidos).size < escolhidos.length && def.passos.every((p) => p === "ponto") && ferramenta !== "angulo") {
        escolhidos = [];
        return mostrarDica("Escolha pontos diferentes", true);
      }
      criar(ferramenta, escolhidos);
      escolhidos = [];
    } else {
      mostrarDica(`${def.dica}: ${escolhidos.length}/${def.passos.length}`);
      salvar();
      desenhar();
    }
  }

  function desfazer(): void {
    const anterior = historico.pop();
    if (!anterior) return;
    est.objetos = JSON.parse(anterior);
    escolhidos = [];
    alterou();
  }

  function alterou(): void {
    salvar();
    desenhar();
  }

  // ---- arrastar, deslocar, zoom
  let arraste: { tipo: "ponto"; id: Id; mudou: boolean } | { tipo: "vista"; x: number; y: number; cx: number; cy: number; mudou: boolean } | null = null;
  svg.addEventListener("pointerdown", (e) => {
    raioToque = e.pointerType === "touch" ? 20 : 9;
    const r = svg.getBoundingClientRect();
    const sx = e.clientX - r.left, sy = e.clientY - r.top; // prettier-ignore
    if (ferramenta === "mover") {
      const o = acertar(sx, sy, ehPonto);
      if (o && o.tipo === "ponto") {
        guardarHistorico();
        arraste = { tipo: "ponto", id: o.id, mudou: false };
      } else {
        if (o) mostrarDica(`${o.nome} depende de outros objetos; arraste os pontos livres`);
        arraste = { tipo: "vista", x: sx, y: sy, cx: est.vista.cx, cy: est.vista.cy, mudou: false };
      }
      svg.setPointerCapture(e.pointerId);
    } else clique(sx, sy);
    e.preventDefault();
  });
  svg.addEventListener("pointermove", (e) => {
    if (!arraste) return;
    const r = svg.getBoundingClientRect();
    const sx = e.clientX - r.left, sy = e.clientY - r.top; // prettier-ignore
    if (arraste.tipo === "ponto") {
      const o = est.objetos.find((x) => x.id === (arraste as { id: Id }).id);
      if (o?.tipo !== "ponto") return;
      const p = encaixar(mundo(sx, sy));
      o.x = p.x;
      o.y = p.y;
    } else {
      est.vista.cx = arraste.cx - (sx - arraste.x) / est.vista.escala;
      est.vista.cy = arraste.cy + (sy - arraste.y) / est.vista.escala;
    }
    arraste.mudou = true;
    desenhar();
  });
  const fimArraste = () => {
    if (arraste?.tipo === "ponto" && !arraste.mudou) historico.pop();
    if (arraste?.mudou) salvar();
    arraste = null;
  };
  svg.addEventListener("pointerup", fimArraste);
  svg.addEventListener("pointercancel", fimArraste);
  svg.addEventListener(
    "wheel",
    (e) => {
      e.preventDefault();
      const r = svg.getBoundingClientRect();
      const sx = e.clientX - r.left, sy = e.clientY - r.top; // prettier-ignore
      const antes = mundo(sx, sy);
      est.vista.escala = Math.max(2, Math.min(5000, est.vista.escala * Math.exp(-e.deltaY * 0.0015)));
      const depois = mundo(sx, sy);
      est.vista.cx += antes.x - depois.x;
      est.vista.cy += antes.y - depois.y;
      salvar();
      desenhar();
    },
    { passive: false },
  );
  dlg.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z" && !(e.target instanceof HTMLInputElement)) {
      e.preventDefault();
      desfazer();
    } else if (e.key === "Escape" && escolhidos.length) {
      e.preventDefault();
      escolhidos = [];
      mostrarDica("Seleção cancelada");
      desenhar();
    }
  });

  // ---- desenho
  const NS = "http://www.w3.org/2000/svg";
  function el<K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number>): SVGElementTagNameMap[K] {
    const e = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, String(v));
    return e;
  }

  function desenhar(): void {
    const r = svg.getBoundingClientRect();
    largura = r.width || 800;
    altura = r.height || 600;
    svg.setAttribute("viewBox", `0 0 ${largura} ${altura}`);
    geos = calcular(est.objetos);
    const cores = { texto: css("--texto"), suave: css("--suave"), borda: css("--borda"), fundo: css("--painel") };
    const filhos: SVGElement[] = [];

    // grade e eixos
    const passo = passoGrade();
    const sup = mundo(0, 0), inf = mundo(largura, altura); // prettier-ignore
    if (est.grade) {
      for (let x = Math.ceil(sup.x / passo) * passo; x <= inf.x; x += passo) {
        const sx = tela({ x, y: 0 }).x;
        filhos.push(el("line", { x1: sx, y1: 0, x2: sx, y2: altura, stroke: cores.borda, "stroke-width": 1 }));
      }
      for (let y = Math.ceil(inf.y / passo) * passo; y <= sup.y; y += passo) {
        const sy = tela({ x: 0, y }).y;
        filhos.push(el("line", { x1: 0, y1: sy, x2: largura, y2: sy, stroke: cores.borda, "stroke-width": 1 }));
      }
    }
    const o0 = tela({ x: 0, y: 0 });
    filhos.push(el("line", { x1: 0, y1: o0.y, x2: largura, y2: o0.y, stroke: cores.suave, "stroke-width": 1.2 }));
    filhos.push(el("line", { x1: o0.x, y1: 0, x2: o0.x, y2: altura, stroke: cores.suave, "stroke-width": 1.2 }));
    if (est.grade) {
      const fmt = (v: number) => num(v, 6);
      for (let x = Math.ceil(sup.x / passo) * passo; x <= inf.x; x += passo) {
        if (Math.abs(x) < passo / 2) continue;
        const t = el("text", { x: tela({ x, y: 0 }).x, y: Math.min(Math.max(o0.y + 14, 12), altura - 4), "text-anchor": "middle", class: "geo-escala" });
        t.textContent = fmt(x);
        filhos.push(t);
      }
      for (let y = Math.ceil(inf.y / passo) * passo; y <= sup.y; y += passo) {
        if (Math.abs(y) < passo / 2) continue;
        const t = el("text", { x: Math.min(Math.max(o0.x - 5, 30), largura - 4), y: tela({ x: 0, y }).y + 4, "text-anchor": "end", class: "geo-escala" });
        t.textContent = fmt(y);
        filhos.push(t);
      }
    }

    const diag = Math.hypot(largura, altura) / est.vista.escala;
    const selecionados = new Set(escolhidos);
    const corObj = (o: Objeto) => (selecionados.has(o.id) ? css("--destaque") : undefined);
    const rotulos: SVGElement[] = [];
    const pontos: SVGElement[] = [];
    const camadaCurvas: SVGElement[] = [];

    const ordem = est.objetos.map((o, k) => ({ o, k }));
    for (const { o, k } of ordem) {
      const g = geos.get(o.id);
      if (!g) continue;
      const cor = corObj(o) ?? corSlot(k % 8);
      const fino = selecionados.has(o.id) ? 3.5 : 2;
      if (g.kind === "linha") {
        let a = g.p, b = soma(g.p, g.d); // prettier-ignore
        const centroVista = mundo(largura / 2, altura / 2);
        const t0 = dot(sub(centroVista, g.p), g.d) / dot(g.d, g.d);
        const ext = diag / norma(g.d);
        if (g.limite === "reta") [a, b] = [soma(g.p, mul(g.d, t0 - ext)), soma(g.p, mul(g.d, t0 + ext))];
        else if (g.limite === "semirreta") b = soma(g.p, mul(g.d, Math.max(t0, 0) + ext));
        const A = tela(a), B = tela(b); // prettier-ignore
        camadaCurvas.push(el("line", { x1: A.x, y1: A.y, x2: B.x, y2: B.y, stroke: cor, "stroke-width": fino, "data-nome": o.nome }));
        const meio = tela(g.limite === "segmento" ? soma(g.p, mul(g.d, 0.5)) : soma(g.p, mul(g.d, Math.min(Math.max(t0, 0.5), 1e9))));
        const rot = el("text", { x: meio.x + 6, y: meio.y - 6, class: "geo-rotulo", fill: cor });
        rot.textContent = o.nome;
        rotulos.push(rot);
      } else if (g.kind === "circulo") {
        const c = tela(g.c);
        camadaCurvas.push(el("circle", { cx: c.x, cy: c.y, r: g.r * est.vista.escala, fill: "none", stroke: cor, "stroke-width": fino, "data-nome": o.nome }));
        const topo = tela({ x: g.c.x + g.r * Math.SQRT1_2, y: g.c.y + g.r * Math.SQRT1_2 });
        const rot = el("text", { x: topo.x + 6, y: topo.y - 4, class: "geo-rotulo", fill: cor });
        rot.textContent = o.nome;
        rotulos.push(rot);
      } else if (g.kind === "poligono") {
        const pts = g.pts.map(tela).map((p) => `${p.x},${p.y}`).join(" ");
        camadaCurvas.unshift(el("polygon", { points: pts, fill: cor, "fill-opacity": 0.12, stroke: cor, "stroke-width": fino, "data-nome": o.nome }));
      } else if (g.kind === "medida") {
        const p = tela(g.ancora);
        if (o.tipo === "angulo") {
          // arco no vértice
          const geoA = geos.get((o as { a: Id }).a), geoC = geos.get((o as { c: Id }).c);
          if (geoA?.kind === "ponto" && geoC?.kind === "ponto") {
            const raio = 30;
            const u = unit(sub(geoA.p, g.ancora)), v = unit(sub(geoC.p, g.ancora)); // prettier-ignore
            const ini = { x: p.x + u.x * raio, y: p.y - u.y * raio };
            const fim = { x: p.x + v.x * raio, y: p.y - v.y * raio };
            const varre = cross(u, v) > 0 ? 0 : 1;
            camadaCurvas.push(el("path", { d: `M ${p.x} ${p.y} L ${ini.x} ${ini.y} A ${raio} ${raio} 0 0 ${varre} ${fim.x} ${fim.y} Z`, fill: cor, "fill-opacity": 0.2, stroke: cor, "stroke-width": 1.5 }));
            const bis = unit(soma(u, v));
            const t = el("text", { x: p.x + (bis.x || 0) * 62, y: p.y - (bis.y || 0) * 62 + 4, class: "geo-medida", "text-anchor": "middle" });
            t.textContent = `${num(g.valor, 2)}°`;
            rotulos.push(t);
          }
        } else {
          const t = el("text", { x: p.x, y: p.y - 10, class: "geo-medida", "text-anchor": "middle" });
          t.textContent = `${o.nome} = ${num(g.valor, 3)}`;
          rotulos.push(t);
        }
      } else if (g.kind === "ponto") {
        const p = tela(g.p);
        const livre = o.tipo === "ponto";
        pontos.push(
          el("circle", {
            cx: p.x, cy: p.y, r: selecionados.has(o.id) ? 7 : livre ? 5.5 : 4.5,
            fill: livre ? cor : cores.fundo, stroke: livre ? cores.fundo : cor, "stroke-width": 2, "data-nome": o.nome,
          }),
        ); // prettier-ignore
        const rot = el("text", { x: p.x + 8, y: p.y - 8, class: "geo-rotulo", fill: cores.texto });
        rot.textContent = o.nome;
        rotulos.push(rot);
      }
    }
    // pré-visualização do polígono em construção
    if (ferramenta === "poligono" && escolhidos.length > 1) {
      const pts = escolhidos.map((id) => geos.get(id)).filter((g): g is Extract<Geo, { kind: "ponto" }> => g?.kind === "ponto");
      camadaCurvas.push(el("polyline", { points: pts.map((g) => tela(g.p)).map((p) => `${p.x},${p.y}`).join(" "), fill: "none", stroke: css("--destaque"), "stroke-width": 2, "stroke-dasharray": "6 4" }));
    }
    svg.replaceChildren(...filhos, ...camadaCurvas, ...pontos, ...rotulos);
    svg.style.cursor = ferramenta === "mover" ? "grab" : "crosshair";
    atualizarLista();
  }

  function atualizarLista(): void {
    const nomes = new Map(est.objetos.map((o) => [o.id, o.nome]));
    const itens = est.objetos.map((o, k) => {
      const li = document.createElement("li");
      const g = geos.get(o.id);
      const { texto, definicao } = descrever(o, g, nomes);
      const marca = document.createElement("span");
      marca.className = "geo-marca";
      marca.style.background = corSlot(k % 8);
      const t = document.createElement("span");
      t.className = "geo-texto";
      t.textContent = texto;
      if (!g) li.classList.add("indefinido");
      li.append(marca, t);
      if (definicao) {
        const b = botao("→", `Guardar na calculadora: ${definicao}`, async () => {
          const r = await motor.avaliar(definicao, { ...opcoes(), modo: "cas" });
          if (!r.ok) return mostrarDica(r.erro, true);
          await aoGuardar();
          mostrarDica(`Na calculadora: ${r.exato}`);
        }, "geo-guardar"); // prettier-ignore
        li.append(b);
      }
      return li;
    });
    lista.replaceChildren(...itens);
    if (!itens.length) {
      const li = document.createElement("li");
      li.className = "geo-vazio";
      li.textContent = "Nenhum objeto. Escolha uma ferramenta e clique na área de desenho.";
      lista.replaceChildren(li);
    }
  }

  const observador = new ResizeObserver(() => desenhar());
  observador.observe(svg);
  dlg.addEventListener("close", () => {
    observador.disconnect();
    salvar();
  });
  dlg.showModal();
  escolherFerramenta("mover");
}
