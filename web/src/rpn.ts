// Lógica do modo RPN (notação polonesa reversa), sem interface.
// A pilha guarda resultados do motor; operar sobre ela monta uma expressão a
// partir dos valores exatos e manda avaliar, então nada perde precisão.

import type { Resultado } from "./tipos";

export type Avaliador = (expressao: string) => Promise<Resultado>;

export class PilhaRPN {
  constructor(
    public itens: Resultado[],
    private readonly avaliar: Avaliador,
    private readonly aoMudar: () => void,
  ) {}

  get tamanho(): number {
    return this.itens.length;
  }

  /** Avalia a expressão e empilha o resultado. Erros não entram na pilha. */
  async empilhar(expressao: string): Promise<Resultado> {
    const r = await this.avaliar(expressao);
    if (r.ok && !r.definiu) {
      this.itens.push(r);
      this.aoMudar();
    }
    return r;
  }

  /** Operação binária: nível 2 (y) `op` nível 1 (x). */
  async binaria(op: string): Promise<Resultado> {
    this.exigir(2);
    const [y, x] = this.itens.slice(-2);
    return this.substituir(2, `(${y.exato}) ${op} (${x.exato})`);
  }

  /** Função de um argumento; `#` no modelo é o nível 1. Ex.: "sin(#)". */
  async unaria(modelo: string): Promise<Resultado> {
    this.exigir(1);
    const x = this.itens[this.itens.length - 1];
    return this.substituir(1, modelo.replaceAll("#", `(${x.exato})`));
  }

  duplicar(): void {
    this.exigir(1);
    this.itens.push(this.itens[this.itens.length - 1]);
    this.aoMudar();
  }

  descartar(): void {
    this.exigir(1);
    this.itens.pop();
    this.aoMudar();
  }

  trocar(): void {
    this.exigir(2);
    const n = this.itens.length;
    [this.itens[n - 2], this.itens[n - 1]] = [this.itens[n - 1], this.itens[n - 2]];
    this.aoMudar();
  }

  limpar(): void {
    this.itens = [];
    this.aoMudar();
  }

  private exigir(n: number): void {
    if (this.itens.length < n) {
      throw new Error(n === 1 ? "pilha vazia" : `a operação precisa de ${n} valores na pilha`);
    }
  }

  private async substituir(n: number, expressao: string): Promise<Resultado> {
    const r = await this.avaliar(expressao);
    if (r.ok) {
      this.itens.splice(this.itens.length - n, n, r);
      this.aoMudar();
    }
    return r;
  }
}
