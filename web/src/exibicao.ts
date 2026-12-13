// Renderização de resultados (histórico e pilha RPN).

import katex from "katex";

import type { Resultado, Vista } from "./tipos";

export function latexEm(destino: HTMLElement, latex: string, alternativo: string): void {
  try {
    katex.render(latex, destino, { throwOnError: true, displayMode: false });
  } catch {
    destino.textContent = alternativo;
  }
}

/** Texto a inserir no editor ao clicar num resultado. */
export function valorParaReusar(r: Resultado, vista: Vista): string {
  if (r.definiu) return r.definiu;
  return vista === "home" ? r.aproximado : r.exato;
}

export function blocoResultado(r: Resultado, vista: Vista): HTMLElement {
  const destino = document.createElement("div");
  destino.className = "item-resultado";
  if (!r.ok) {
    destino.textContent = `Erro: ${r.erro}`;
    return destino;
  }
  const principal = document.createElement("div");
  principal.className = "valor-principal";
  if (vista === "home") {
    latexEm(principal, r.latex_aproximado, r.aproximado);
    destino.append(principal);
    return destino;
  }
  latexEm(principal, r.latex, r.exato);
  destino.append(principal);
  if (r.aproximado !== r.exato) {
    const aprox = document.createElement("div");
    aprox.className = "valor-aproximado";
    aprox.textContent = `≈ ${r.aproximado}`;
    destino.append(aprox);
  }
  return destino;
}

export function itemHistorico(
  r: Resultado,
  vista: Vista,
  aoReusar: (texto: string, latex?: string) => void,
): HTMLElement {
  const item = document.createElement("article");
  item.className = "item";
  if (!r.ok) item.classList.add("com-erro");
  item.dataset.exato = r.exato;
  item.dataset.aproximado = r.aproximado;

  const entrada = document.createElement("button");
  entrada.type = "button";
  entrada.className = "item-entrada";
  entrada.textContent = r.entrada;
  entrada.title = "Reusar a expressão";
  entrada.addEventListener("click", () => aoReusar(r.entrada));

  const resultado = blocoResultado(r, vista);
  if (r.ok) {
    resultado.title = "Reusar o resultado";
    resultado.addEventListener("click", () =>
      aoReusar(valorParaReusar(r, vista), r.definiu ? undefined : vista === "home" ? r.latex_aproximado : r.latex),
    );
  }
  item.append(entrada, resultado);
  return item;
}

/** Item provisório enquanto o motor calcula. */
export function itemCalculando(entrada: string): HTMLElement {
  const item = document.createElement("article");
  item.className = "item calculando";
  const e = document.createElement("div");
  e.className = "item-entrada";
  e.textContent = entrada;
  const r = document.createElement("div");
  r.className = "item-resultado";
  r.textContent = "…";
  item.append(e, r);
  return item;
}
