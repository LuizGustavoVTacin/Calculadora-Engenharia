/** Mensagens trocadas entre a interface e o worker que roda o Python. */

export interface Opcoes {
  angulo: "rad" | "deg";
  digitos: number;
}

/** Espelha `calceng.motor.Resultado`. */
export interface Resultado {
  ok: boolean;
  entrada: string;
  exato: string;
  aproximado: string;
  latex: string;
  erro: string;
  avisos: string[];
}

export type Pedido =
  | { id: number; tipo: "iniciar"; base: string }
  | { id: number; tipo: "avaliar"; entrada: string; opcoes: Opcoes };

export type Resposta =
  | { id: number; ok: true; valor: unknown }
  | { id: number; ok: false; erro: string };
