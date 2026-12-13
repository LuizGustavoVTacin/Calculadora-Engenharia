// Painéis em diálogo: configurações, catálogo de comandos e variáveis.

import { latexEm } from "./exibicao";
import type { Config } from "./estado";
import type { ItemCatalogo, Variavel } from "./tipos";

function dialogo(id: string, titulo: string): { dlg: HTMLDialogElement; corpo: HTMLElement } {
  document.getElementById(id)?.remove();
  const dlg = document.createElement("dialog");
  dlg.id = id;
  dlg.className = "painel";
  const cabeca = document.createElement("header");
  const h = document.createElement("h2");
  h.textContent = titulo;
  const fechar = document.createElement("button");
  fechar.type = "button";
  fechar.className = "fechar";
  fechar.textContent = "×";
  fechar.title = "Fechar";
  fechar.addEventListener("click", () => dlg.close());
  cabeca.append(h, fechar);
  const corpo = document.createElement("div");
  corpo.className = "painel-corpo";
  dlg.append(cabeca, corpo);
  dlg.addEventListener("close", () => dlg.remove());
  dlg.addEventListener("click", (ev) => {
    if (ev.target === dlg) dlg.close(); // clique fora do conteúdo
  });
  document.body.append(dlg);
  return { dlg, corpo };
}

function campo(rotulo: string, controle: HTMLElement): HTMLLabelElement {
  const l = document.createElement("label");
  l.className = "campo";
  const s = document.createElement("span");
  s.textContent = rotulo;
  l.append(s, controle);
  return l;
}

function seletor<T extends string>(
  nome: string,
  opcoes: [T, string][],
  atual: T,
  aoMudar: (v: T) => void,
): HTMLSelectElement {
  const sel = document.createElement("select");
  sel.name = nome;
  for (const [valor, texto] of opcoes) {
    const o = document.createElement("option");
    o.value = valor;
    o.textContent = texto;
    o.selected = valor === atual;
    sel.append(o);
  }
  sel.addEventListener("change", () => aoMudar(sel.value as T));
  return sel;
}

function numero(nome: string, min: number, max: number, atual: number, aoMudar: (v: number) => void) {
  const inp = document.createElement("input");
  inp.type = "number";
  inp.name = nome;
  inp.min = String(min);
  inp.max = String(max);
  inp.value = String(atual);
  inp.addEventListener("change", () => {
    const v = Math.max(min, Math.min(max, Math.round(Number(inp.value)) || min));
    inp.value = String(v);
    aoMudar(v);
  });
  return inp;
}

export function abrirConfiguracoes(
  config: Config,
  aoMudar: () => void,
  acoes: { limparHistorico: () => void; limparVariaveis: () => void },
): void {
  const { dlg, corpo } = dialogo("painel-config", "Configurações");
  const mudar = <K extends keyof Config>(chave: K) => (v: Config[K]) => {
    config[chave] = v;
    aoMudar();
  };
  corpo.append(
    campo("Ângulo", seletor("angulo", [["rad", "Radianos"], ["deg", "Graus"]], config.angulo, mudar("angulo"))),
    campo(
      "Formato numérico",
      seletor(
        "formato",
        [["padrao", "Padrão"], ["fixo", "Fixo"], ["cientifico", "Científico"], ["engenharia", "Engenharia"]],
        config.formato,
        mudar("formato"),
      ),
    ),
    campo("Casas decimais (fixo/científico/engenharia)", numero("casas", 0, 15, config.casas, mudar("casas"))),
    campo("Dígitos significativos (padrão)", numero("digitos", 4, 30, config.digitos, mudar("digitos"))),
    campo(
      "Números complexos",
      seletor("complexo", [["ret", "Retangular a + b·i"], ["polar", "Polar r∠θ"]], config.complexo, mudar("complexo")),
    ),
  );
  const acoesBox = document.createElement("div");
  acoesBox.className = "painel-acoes";
  for (const [texto, fn] of [
    ["Limpar histórico", acoes.limparHistorico],
    ["Apagar todas as variáveis", acoes.limparVariaveis],
  ] as const) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = texto;
    b.addEventListener("click", () => {
      fn();
      dlg.close();
    });
    acoesBox.append(b);
  }
  corpo.append(acoesBox);
  dlg.showModal();
}

export function abrirCatalogo(
  itens: ItemCatalogo[],
  aoInserir: (texto: string) => void,
  aoExecutar: (exemplo: string) => void,
): void {
  const { dlg, corpo } = dialogo("painel-catalogo", "Catálogo de comandos");
  const busca = document.createElement("input");
  busca.type = "search";
  busca.placeholder = "Buscar comando ou descrição…";
  busca.className = "busca";
  const categorias = document.createElement("div");
  categorias.className = "categorias";
  const lista = document.createElement("ul");
  lista.className = "lista-catalogo";
  let categoria = "";

  const nomesCategorias = [...new Set(itens.map((i) => i.categoria))];
  for (const c of ["", ...nomesCategorias]) {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = c || "Todas";
    b.setAttribute("aria-pressed", String(c === categoria));
    b.addEventListener("click", () => {
      categoria = c;
      categorias.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      filtrar();
    });
    categorias.append(b);
  }

  const filtrar = () => {
    const q = busca.value.trim().toLowerCase();
    lista.replaceChildren();
    // quem casa pelo nome vem antes de quem só casa pela descrição
    const relevancia = (item: ItemCatalogo) =>
      !q ? 0 : item.nome.toLowerCase().startsWith(q) ? 0 : item.nome.toLowerCase().includes(q) ? 1 : 2;
    const achados = itens.filter((item) => {
      if (categoria && item.categoria !== categoria) return false;
      return !q || `${item.nome} ${item.descricao} ${item.sintaxe}`.toLowerCase().includes(q);
    });
    achados.sort((a, b) => relevancia(a) - relevancia(b)); // ordenação estável: mantém a ordem do catálogo
    for (const item of achados) {
      const li = document.createElement("li");
      const cab = document.createElement("div");
      cab.className = "cat-cabeca";
      const sint = document.createElement("code");
      sint.textContent = item.sintaxe;
      const cat = document.createElement("span");
      cat.className = "cat-categoria";
      cat.textContent = item.categoria;
      cab.append(sint, cat);
      const desc = document.createElement("p");
      desc.textContent = item.descricao + (item.formula ? ` — ${item.formula}` : "");
      const botoes = document.createElement("div");
      botoes.className = "cat-botoes";
      const inserir = document.createElement("button");
      inserir.type = "button";
      inserir.textContent = "Inserir";
      inserir.addEventListener("click", () => {
        const nome = /^[A-Za-z]\w*$/.test(item.nome) ? `${item.nome}(|)` : item.sintaxe;
        aoInserir(nome);
        dlg.close();
      });
      botoes.append(inserir);
      if (item.exemplo) {
        const ex = document.createElement("button");
        ex.type = "button";
        ex.textContent = `Exemplo: ${item.exemplo}`;
        ex.className = "cat-exemplo";
        ex.addEventListener("click", () => {
          aoExecutar(item.exemplo);
          dlg.close();
        });
        botoes.append(ex);
      }
      li.append(cab, desc, botoes);
      lista.append(li);
    }
    if (!lista.children.length) {
      const vazio = document.createElement("li");
      vazio.className = "vazio";
      vazio.textContent = "Nenhum comando encontrado.";
      lista.append(vazio);
    }
  };
  busca.addEventListener("input", filtrar);
  corpo.append(busca, categorias, lista);
  filtrar();
  dlg.showModal();
  busca.focus();
}

export function abrirVariaveis(
  variaveis: Variavel[],
  aoInserir: (nome: string) => void,
  aoApagar: (nome: string) => Promise<Variavel[]>,
): void {
  const { dlg, corpo } = dialogo("painel-variaveis", "Variáveis e funções");
  const lista = document.createElement("ul");
  lista.className = "lista-variaveis";

  const desenhar = (vs: Variavel[]) => {
    lista.replaceChildren();
    if (!vs.length) {
      const li = document.createElement("li");
      li.className = "vazio";
      li.innerHTML = "Nenhuma ainda. Defina com <code>R := 50</code> ou <code>f(x) := x^2</code>.";
      lista.append(li);
      return;
    }
    for (const v of vs) {
      const li = document.createElement("li");
      const nome = v.parametros.length ? `${v.nome}(${v.parametros.join(", ")})` : v.nome;
      const usar = document.createElement("button");
      usar.type = "button";
      usar.className = "var-usar";
      usar.title = "Inserir na expressão";
      const n = document.createElement("code");
      n.textContent = `${nome} :=`;
      const valor = document.createElement("span");
      latexEm(valor, v.latex, v.valor);
      usar.append(n, valor);
      usar.addEventListener("click", () => {
        aoInserir(v.parametros.length ? `${v.nome}(|)` : v.nome);
        dlg.close();
      });
      const apagar = document.createElement("button");
      apagar.type = "button";
      apagar.className = "var-apagar";
      apagar.textContent = "Apagar";
      apagar.addEventListener("click", async () => desenhar(await aoApagar(v.nome)));
      li.append(usar, apagar);
      lista.append(li);
    }
  };
  corpo.append(lista);
  desenhar(variaveis);
  dlg.showModal();
}
