// Painel do Solve: escolha uma fórmula, preencha todas as variáveis menos uma e
// resolva para a que falta (ou marque qual é a incógnita).

import { latexEm } from "./exibicao";
import * as estado from "./estado";
import type { Formula, RespostaSolve } from "./tipos";

export interface AcoesSolve {
  resolver: (id: string, valores: Record<string, string>, alvo: string) => Promise<RespostaSolve>;
  /** Registra a solução no histórico. */
  registrar: (formula: Formula, alvo: string, latexAlvo: string, valor: string, latex: string) => void;
  usar: (valor: string) => void;
  guardar: (nome: string, valor: string) => Promise<string | null>;
}

export function abrirSolve(formulas: Formula[], acoes: AcoesSolve): void {
  document.getElementById("painel-solve")?.remove();
  const dlg = document.createElement("dialog");
  dlg.id = "painel-solve";
  dlg.className = "painel";
  dlg.innerHTML = `
    <header><h2>Solve — fórmulas</h2>
      <button type="button" class="fechar" title="Fechar">×</button></header>
    <div class="painel-corpo">
      <label class="campo"><span>Fórmula</span><select name="formula"></select></label>
      <div class="solve-equacao"></div>
      <p class="solve-dica">Preencha todas as variáveis menos uma, ou marque a incógnita.
        Aceita prefixos SI (<code>2.4G</code>, <code>47p</code>, <code>10k</code>) e expressões
        com suas variáveis.</p>
      <form class="solve-form" autocomplete="off">
        <table class="solve-tabela"><tbody></tbody></table>
        <div class="painel-acoes">
          <button type="submit" class="primario">Resolver</button>
          <button type="button" data-acao="limpar">Limpar</button>
        </div>
      </form>
      <div class="solve-resultado" role="status"></div>
    </div>`;
  document.body.append(dlg);

  const seletor = dlg.querySelector<HTMLSelectElement>("select[name=formula]")!;
  const equacao = dlg.querySelector<HTMLDivElement>(".solve-equacao")!;
  const corpo = dlg.querySelector<HTMLTableSectionElement>(".solve-tabela tbody")!;
  const form = dlg.querySelector<HTMLFormElement>(".solve-form")!;
  const resultado = dlg.querySelector<HTMLDivElement>(".solve-resultado")!;

  dlg.querySelector(".fechar")!.addEventListener("click", () => dlg.close());
  dlg.addEventListener("close", () => dlg.remove());
  dlg.addEventListener("click", (ev) => {
    if (ev.target === dlg) dlg.close();
  });

  const categorias = new Map<string, Formula[]>();
  for (const f of formulas) categorias.set(f.categoria, [...(categorias.get(f.categoria) ?? []), f]);
  for (const [cat, fs] of categorias) {
    const grupo = document.createElement("optgroup");
    grupo.label = cat;
    for (const f of fs) {
      const o = document.createElement("option");
      o.value = f.id;
      o.textContent = f.nome;
      grupo.append(o);
    }
    seletor.append(grupo);
  }

  let atual: Formula = formulas.find((f) => f.id === estado.ultimaFormula()) ?? formulas[0];
  seletor.value = atual.id;

  const entradas = () => [...corpo.querySelectorAll<HTMLInputElement>("input[type=text]")];
  const valores = () => Object.fromEntries(entradas().map((i) => [i.name, i.value.trim()]));
  const alvoMarcado = () => corpo.querySelector<HTMLInputElement>("input[type=radio]:checked")?.value ?? "";

  function montar(f: Formula): void {
    atual = f;
    estado.salvarUltimaFormula(f.id);
    latexEm(equacao, f.latex, f.equacao);
    resultado.replaceChildren();
    corpo.replaceChildren();
    const salvos = estado.valoresFormula(f.id);
    for (const v of f.variaveis) {
      const tr = document.createElement("tr");
      tr.dataset.variavel = v.nome;
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = "alvo";
      radio.value = v.nome;
      radio.title = "Resolver para esta variável";
      const simbolo = document.createElement("span");
      latexEm(simbolo, v.latex, v.nome);
      const rotulo = document.createElement("label");
      rotulo.className = "solve-var";
      rotulo.title = v.descricao;
      rotulo.append(radio, simbolo);
      const desc = document.createElement("small");
      desc.textContent = v.descricao;
      const entrada = document.createElement("input");
      entrada.type = "text";
      entrada.name = v.nome;
      entrada.value = salvos[v.nome] ?? "";
      entrada.spellcheck = false;
      entrada.setAttribute("aria-label", `${v.descricao} (${v.nome})`);
      const unidade = document.createElement("span");
      unidade.className = "solve-unidade";
      unidade.textContent = v.unidade;
      const c1 = document.createElement("td");
      c1.append(rotulo, desc);
      const c2 = document.createElement("td");
      c2.append(entrada);
      const c3 = document.createElement("td");
      c3.append(unidade);
      tr.append(c1, c2, c3);
      corpo.append(tr);
      radio.addEventListener("change", () => {
        corpo.querySelectorAll("tr").forEach((linha) => linha.classList.toggle("incognita", linha === tr));
      });
    }
  }

  seletor.addEventListener("change", () => montar(formulas.find((f) => f.id === seletor.value)!));

  dlg.querySelector('[data-acao="limpar"]')!.addEventListener("click", () => {
    entradas().forEach((i) => (i.value = ""));
    corpo.querySelectorAll<HTMLInputElement>("input[type=radio]").forEach((r) => (r.checked = false));
    corpo.querySelectorAll("tr").forEach((linha) => linha.classList.remove("incognita"));
    resultado.replaceChildren();
    estado.salvarValoresFormula(atual.id, {});
  });

  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const alvo = alvoMarcado();
    const vals = valores();
    if (alvo) vals[alvo] = "";
    resultado.className = "solve-resultado";
    resultado.textContent = "Resolvendo…";
    let r: RespostaSolve;
    try {
      r = await acoes.resolver(atual.id, vals, alvo);
    } catch (erro) {
      r = { ok: false, erro: (erro as Error).message };
    }
    resultado.replaceChildren();
    if (!r.ok) {
      resultado.classList.add("erro");
      resultado.textContent = `Erro: ${r.erro}`;
      return;
    }
    const v = atual.variaveis.find((x) => x.nome === r.alvo)!;
    const campo = entradas().find((i) => i.name === r.alvo)!;
    campo.value = r.solucoes[0].valor;
    estado.salvarValoresFormula(atual.id, { ...vals, [r.alvo]: "" });

    for (const s of r.solucoes) {
      const linha = document.createElement("div");
      linha.className = "solve-solucao";
      linha.dataset.valor = s.valor;
      const formula = document.createElement("span");
      latexEm(formula, `${v.latex} = ${s.latex}`, `${v.nome} = ${s.aproximado}`);
      const unidade = document.createElement("span");
      unidade.className = "solve-unidade";
      unidade.textContent = v.unidade;
      const usar = document.createElement("button");
      usar.type = "button";
      usar.textContent = "Usar no cálculo";
      usar.addEventListener("click", () => {
        acoes.usar(s.valor);
        dlg.close();
      });
      const guardar = document.createElement("button");
      guardar.type = "button";
      guardar.textContent = `Guardar em ${v.nome}`;
      guardar.addEventListener("click", async () => {
        const erro = await acoes.guardar(v.nome, s.valor);
        guardar.textContent = erro ? `Erro: ${erro}` : `Guardado: ${v.nome}`;
        guardar.disabled = !erro;
      });
      linha.append(formula, unidade, usar, guardar);
      resultado.append(linha);
      acoes.registrar(atual, v.nome, v.latex, s.valor, s.latex);
    }
  });

  montar(atual);
  dlg.showModal();
}
