// Copia para public/ os arquivos que bibliotecas carregam em tempo de execução,
// para que nada precise vir da internet. Hoje: as fontes do MathLive (modo Textbook).

import { cp, rm } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const raiz = join(dirname(fileURLToPath(import.meta.url)), "..");
const destino = join(raiz, "public", "mathlive", "fonts");

await rm(destino, { recursive: true, force: true });
await cp(join(raiz, "node_modules", "mathlive", "fonts"), destino, { recursive: true });
console.log("Fontes do MathLive copiadas para public/mathlive/fonts.");
