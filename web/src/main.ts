import "katex/dist/katex.min.css";
import "./estilo.css";

import katex from "katex";
import { registerSW } from "virtual:pwa-register";

import { Motor } from "./motor";
import type { Opcoes, Resultado } from "./tipos";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const historico = $<HTMLElement>("historico");
const formulario = $<HTMLFormElement>("formulario");
const campo = $<HTMLInputElement>("expressao");
const botaoCalcular = $<HTMLButtonElement>("calcular");
const botaoAngulo = $<HTMLButtonElement>("modo-angulo");
const botaoResultado = $<HTMLButtonElement>("modo-resultado");
const estado = $<HTMLSpanElement>("estado");

const opcoes: Opcoes = { angulo: "rad", digitos: 12 };
let mostrarExato = true;
const entradasAnteriores: string[] = [];
let posicaoHistorico = 0;

registerSW({ immediate: true });

const motor = new Motor(new URL("./", document.baseURI).href);
motor
  .iniciado()
  .then((versao) => {
    definirEstado("pronto", "Pronto", versao);
    campo.disabled = botaoCalcular.disabled = false;
    campo.focus();
  })
  .catch((erro: Error) => definirEstado("erro", "Falha ao carregar", erro.message));

function definirEstado(classe: string, texto: string, detalhe = ""): void {
  estado.className = `estado ${classe}`;
  estado.textContent = texto;
  estado.title = detalhe;
}

botaoAngulo.addEventListener("click", () => {
  opcoes.angulo = opcoes.angulo === "rad" ? "deg" : "rad";
  botaoAngulo.textContent = opcoes.angulo === "rad" ? "RAD" : "DEG";
});

botaoResultado.addEventListener("click", () => {
  mostrarExato = !mostrarExato;
  botaoResultado.textContent = mostrarExato ? "EXATO" : "APROX";
  historico.classList.toggle("so-aproximado", !mostrarExato);
});

formulario.addEventListener("submit", async (evento) => {
  evento.preventDefault();
  const entrada = campo.value.trim();
  if (!entrada) return;
  entradasAnteriores.push(entrada);
  posicaoHistorico = entradasAnteriores.length;
  campo.value = "";

  const item = adicionarItem(entrada);
  try {
    preencherItem(item, await motor.avaliar(entrada, { ...opcoes }));
  } catch (erro) {
    preencherItem(item, falha(entrada, (erro as Error).message));
  }
});

campo.addEventListener("keydown", (evento) => {
  if (evento.key !== "ArrowUp" && evento.key !== "ArrowDown") return;
  evento.preventDefault();
  const passo = evento.key === "ArrowUp" ? -1 : 1;
  posicaoHistorico = Math.max(0, Math.min(entradasAnteriores.length, posicaoHistorico + passo));
  campo.value = entradasAnteriores[posicaoHistorico] ?? "";
});

function falha(entrada: string, erro: string): Resultado {
  return { ok: false, entrada, exato: "", aproximado: "", latex: "", erro, avisos: [] };
}

function adicionarItem(entrada: string): HTMLElement {
  historico.querySelector(".dica")?.remove();
  const item = document.createElement("article");
  item.className = "item calculando";
  const e = document.createElement("div");
  e.className = "item-entrada";
  e.textContent = entrada;
  const r = document.createElement("div");
  r.className = "item-resultado";
  r.textContent = "…";
  item.append(e, r);
  historico.append(item);
  item.scrollIntoView({ block: "end" });
  return item;
}

function preencherItem(item: HTMLElement, r: Resultado): void {
  item.classList.remove("calculando");
  const destino = item.querySelector<HTMLElement>(".item-resultado")!;
  destino.replaceChildren();
  if (!r.ok) {
    item.classList.add("com-erro");
    destino.textContent = `Erro: ${r.erro}`;
    return;
  }
  item.dataset.exato = r.exato;
  item.dataset.aproximado = r.aproximado;

  const exato = document.createElement("div");
  exato.className = "valor-exato";
  try {
    katex.render(r.latex, exato, { throwOnError: true, displayMode: false });
  } catch {
    exato.textContent = r.exato;
  }
  destino.append(exato);

  if (r.aproximado !== r.exato) {
    const aprox = document.createElement("div");
    aprox.className = "valor-aproximado";
    aprox.textContent = `≈ ${r.aproximado}`;
    destino.append(aprox);
  }

  // Clique no resultado: insere o valor no campo (exato ou aproximado, conforme o modo).
  destino.addEventListener("click", () => {
    campo.value += mostrarExato ? r.exato : r.aproximado;
    campo.focus();
  });
  item.scrollIntoView({ block: "end" });
}
