// Prepara o Python que roda dentro do app, para funcionar 100% offline.
//
// 1. Copia o Pyodide (interpretador Python em WebAssembly) de node_modules.
// 2. Baixa da CDN do Pyodide, UMA vez, só na hora do build, os pacotes listados em
//    PACOTES e suas dependências, conferindo o SHA-256 de cada um. Os downloads
//    ficam em cache em .cache/ para não baixar de novo.
// 3. Grava um pyodide-lock.json reduzido, só com o que foi empacotado.
// 4. Empacota o núcleo (core/calceng) em public/py/calceng.zip.
//
// Depois disso o app não precisa de internet para nada.

import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { copyFile, mkdir, readFile, rm, stat, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const PACOTES = ["sympy", "numpy"];

const raiz = join(dirname(fileURLToPath(import.meta.url)), "..");
const origem = join(raiz, "node_modules", "pyodide");
const destino = join(raiz, "public", "pyodide");
const cache = join(raiz, ".cache", "pyodide");

const versao = JSON.parse(await readFile(join(origem, "package.json"), "utf8")).version;
const lock = JSON.parse(await readFile(join(origem, "pyodide-lock.json"), "utf8"));
const cdn = `https://cdn.jsdelivr.net/pyodide/v${versao}/full/`;

function resolverDependencias(nomes) {
  const todos = new Set();
  const pilha = [...nomes];
  while (pilha.length) {
    const nome = pilha.pop();
    if (todos.has(nome)) continue;
    const pacote = lock.packages[nome];
    if (!pacote) throw new Error(`pacote não existe no Pyodide ${versao}: ${nome}`);
    todos.add(nome);
    pilha.push(...pacote.depends);
  }
  return [...todos].sort();
}

async function existe(caminho) {
  try {
    await stat(caminho);
    return true;
  } catch {
    return false;
  }
}

async function sha256(caminho) {
  return createHash("sha256").update(await readFile(caminho)).digest("hex");
}

async function obterWheel(pacote) {
  const arquivo = join(cache, pacote.file_name);
  if ((await existe(arquivo)) && (await sha256(arquivo)) === pacote.sha256) return arquivo;
  console.log(`  baixando ${pacote.file_name}`);
  const resposta = await fetch(cdn + pacote.file_name);
  if (!resposta.ok) throw new Error(`falha ao baixar ${pacote.file_name}: HTTP ${resposta.status}`);
  const dados = Buffer.from(await resposta.arrayBuffer());
  const hash = createHash("sha256").update(dados).digest("hex");
  if (hash !== pacote.sha256) throw new Error(`SHA-256 não confere: ${pacote.file_name}`);
  await writeFile(arquivo, dados);
  return arquivo;
}

console.log(`Pyodide ${versao} (Python ${lock.info.python})`);
await rm(destino, { recursive: true, force: true });
await mkdir(destino, { recursive: true });
await mkdir(cache, { recursive: true });

for (const nome of [
  "pyodide.mjs",
  "pyodide.asm.mjs",
  "pyodide.asm.wasm",
  "python_stdlib.zip",
]) {
  await copyFile(join(origem, nome), join(destino, nome));
}

const nomes = resolverDependencias(PACOTES);
console.log(`Pacotes: ${nomes.join(", ")}`);
const lockReduzido = { ...lock, packages: {} };
for (const nome of nomes) {
  const pacote = lock.packages[nome];
  await copyFile(await obterWheel(pacote), join(destino, pacote.file_name));
  lockReduzido.packages[nome] = pacote;
}
await writeFile(join(destino, "pyodide-lock.json"), JSON.stringify(lockReduzido));

const python = process.env.PYTHON ?? (process.platform === "win32" ? "python" : "python3");
execFileSync(python, [join(raiz, "scripts", "empacotar_core.py")], {
  stdio: "inherit",
  env: { ...process.env, PYTHONIOENCODING: "utf-8" },
});
console.log("Python pronto para uso offline.");
