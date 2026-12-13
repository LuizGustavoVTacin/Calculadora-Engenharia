// Editores de entrada com a mesma interface: algébrico (campo de texto) e
// Textbook (MathLive, fórmula como no livro). Teclado, histórico e catálogo
// falam com qualquer um deles do mesmo jeito.

export interface Editor {
  readonly elemento: HTMLElement;
  /** Texto (algébrico) ou LaTeX (Textbook). */
  valor(): string;
  vazio(): boolean;
  limpar(): void;
  /** Insere no cursor. `texto`: com "|" marcando onde o cursor fica. `latex`: com #? como campo. */
  inserir(trecho: { texto: string; latex?: string }): void;
  apagar(): void;
  mover(direcao: -1 | 1): void;
  focar(): void;
  habilitar(sim: boolean): void;
}

export class EditorTexto implements Editor {
  readonly elemento: HTMLInputElement;

  constructor(campo: HTMLInputElement) {
    this.elemento = campo;
  }

  valor(): string {
    return this.elemento.value.trim();
  }

  vazio(): boolean {
    return this.valor() === "";
  }

  limpar(): void {
    this.elemento.value = "";
  }

  definir(texto: string): void {
    this.elemento.value = texto;
    this.elemento.setSelectionRange(texto.length, texto.length);
  }

  inserir({ texto }: { texto: string }): void {
    const campo = this.elemento;
    const ini = campo.selectionStart ?? campo.value.length;
    const fim = campo.selectionEnd ?? ini;
    const cursor = texto.indexOf("|");
    const limpo = texto.replace("|", "");
    campo.value = campo.value.slice(0, ini) + limpo + campo.value.slice(fim);
    const pos = ini + (cursor >= 0 ? cursor : limpo.length);
    campo.setSelectionRange(pos, pos);
    this.focar();
  }

  apagar(): void {
    const campo = this.elemento;
    const ini = campo.selectionStart ?? campo.value.length;
    const fim = campo.selectionEnd ?? ini;
    if (ini === fim && ini > 0) {
      campo.value = campo.value.slice(0, ini - 1) + campo.value.slice(fim);
      campo.setSelectionRange(ini - 1, ini - 1);
    } else {
      campo.value = campo.value.slice(0, ini) + campo.value.slice(fim);
      campo.setSelectionRange(ini, ini);
    }
    this.focar();
  }

  mover(direcao: -1 | 1): void {
    const pos = Math.max(0, (this.elemento.selectionStart ?? 0) + direcao);
    this.elemento.setSelectionRange(pos, pos);
    this.focar();
  }

  focar(): void {
    // Em telas de toque, o foco abriria o teclado do sistema por cima do nosso.
    if (!window.matchMedia("(pointer: coarse)").matches) this.elemento.focus();
  }

  habilitar(sim: boolean): void {
    this.elemento.disabled = !sim;
  }
}

/** Cria o editor Textbook. O MathLive só é carregado quando o modo é usado. */
export async function criarEditorTextbook(
  base: string,
  aoEnviar: () => void,
): Promise<Editor> {
  const { MathfieldElement } = await import("mathlive");
  MathfieldElement.fontsDirectory = new URL("mathlive/fonts/", base).href;
  MathfieldElement.soundsDirectory = null;

  const mf = new MathfieldElement();
  mf.id = "campo-textbook";
  mf.mathVirtualKeyboardPolicy = "manual";
  mf.smartFence = true;
  mf.setAttribute("aria-label", "Expressão (Textbook)");
  mf.addEventListener("beforeinput", (ev) => {
    if ((ev as InputEvent).inputType === "insertLineBreak") {
      ev.preventDefault();
      aoEnviar();
    }
  });

  return {
    elemento: mf,
    valor: () => mf.value.trim(),
    vazio: () => mf.value.trim() === "",
    limpar: () => {
      mf.value = "";
    },
    inserir: ({ texto, latex }) => {
      mf.executeCommand([
        "insert",
        latex ?? texto.replace("|", "#?"),
        { focus: true, selectionMode: "placeholder", insertionMode: "replaceSelection" },
      ]);
    },
    apagar: () => {
      mf.executeCommand("deleteBackward");
    },
    mover: (direcao) => {
      mf.executeCommand(direcao < 0 ? "moveToPreviousChar" : "moveToNextChar");
    },
    focar: () => mf.focus(),
    habilitar: (sim) => {
      mf.readOnly = !sim;
    },
  };
}
