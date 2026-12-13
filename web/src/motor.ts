// Cliente do worker Python. Se um cálculo passar do tempo limite, o worker é
// descartado e recriado, para a interface nunca ficar travada.

import type { Opcoes, Pedido, Resposta, Resultado } from "./tipos";

type Pendente = { resolver: (v: unknown) => void; rejeitar: (e: Error) => void };
// Omit não distribui sobre uniões; esta versão sim.
type SemId<T> = T extends unknown ? Omit<T, "id"> : never;

export class Motor {
  private worker!: Worker;
  private pendentes = new Map<number, Pendente>();
  private proximoId = 1;
  private pronto!: Promise<string>;

  constructor(
    private readonly base: string,
    private readonly limiteMs = 30_000,
  ) {
    this.criarWorker();
  }

  /** Resolve com a descrição da versão quando o Python termina de carregar. */
  iniciado(): Promise<string> {
    return this.pronto;
  }

  async avaliar(entrada: string, opcoes: Opcoes): Promise<Resultado> {
    await this.pronto;
    return (await this.enviar({ tipo: "avaliar", entrada, opcoes }, this.limiteMs)) as Resultado;
  }

  private criarWorker(): void {
    this.worker = new Worker(new URL("./motor.worker.ts", import.meta.url), { type: "module" });
    this.worker.onmessage = (evento: MessageEvent<Resposta>) => {
      const r = evento.data;
      const p = this.pendentes.get(r.id);
      if (!p) return;
      this.pendentes.delete(r.id);
      if (r.ok) p.resolver(r.valor);
      else p.rejeitar(new Error(r.erro));
    };
    this.pronto = this.enviar({ tipo: "iniciar", base: this.base }) as Promise<string>;
  }

  private enviar(pedido: SemId<Pedido>, limiteMs?: number): Promise<unknown> {
    const id = this.proximoId++;
    return new Promise((resolver, rejeitar) => {
      let timer: ReturnType<typeof setTimeout> | undefined;
      this.pendentes.set(id, {
        resolver: (v) => (clearTimeout(timer), resolver(v)),
        rejeitar: (e) => (clearTimeout(timer), rejeitar(e)),
      });
      if (limiteMs) {
        timer = setTimeout(() => {
          this.pendentes.delete(id);
          this.reiniciar();
          rejeitar(new Error(`cálculo interrompido após ${limiteMs / 1000} s`));
        }, limiteMs);
      }
      this.worker.postMessage({ ...pedido, id } as Pedido);
    });
  }

  private reiniciar(): void {
    this.worker.terminate();
    for (const p of this.pendentes.values()) p.rejeitar(new Error("motor reiniciado"));
    this.pendentes.clear();
    this.criarWorker();
  }
}
