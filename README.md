# Calculadora de Engenharia

Calculadora de engenharia completa, inspirada nas capacidades da HP Prime, com foco em
**telecomunicações e antenas**. Funciona **100% offline** e só usa ferramentas gratuitas e de
código aberto.

> Estado: **F1 – Calculadora principal** concluída. Veja o [plano de execução](docs/PLANO.md).

## Arquitetura

```
core/   Núcleo de cálculo em Python puro (SymPy, NumPy…). Sem interface; testado com pytest.
web/    Interface web/PWA (TypeScript + Vite). Roda o núcleo no navegador via Pyodide,
        num Web Worker. O Python inteiro vai empacotado no app: nada vem da internet.
docs/   Plano e decisões.
```

A interface conversa com o núcleo só por `calceng.api` (JSON). O mesmo build web vira PWA,
app de desktop (Tauri) e app Android (Capacitor) nas fases seguintes.

## Pré-requisitos

- Python 3.12+ e Node.js 24+
- Para os testes de ponta a ponta no Windows: Microsoft Edge (já vem no Windows)

## Núcleo (Python)

```powershell
cd core
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
```

## App (web)

```powershell
cd web
npm install
npm run dev        # servidor de desenvolvimento
npm run build      # gera web/dist (baixa os pacotes Python uma única vez para web/.cache)
npm run test:e2e   # testa no Edge, inclusive em modo avião
```

`npm run dev` e `npm run build` executam antes `npm run preparar`:
- `scripts/preparar-python.mjs` copia o Pyodide, baixa os pacotes Python com conferência de
  SHA-256 e empacota `core/calceng`;
- `scripts/preparar-ativos.mjs` copia as fontes do MathLive (modo Textbook).

Baixar os pacotes é o único passo que usa a internet, e só na primeira vez.

## Usando

**Telas:** *Home* (numérica: todo nome precisa de valor, resultado decimal) e *CAS* (simbólica,
resultado exato). Cada uma tem seu histórico; variáveis e funções são compartilhadas.

**Modos de entrada:** *ALG* (texto), *TXT* (fórmula como no livro, com MathLive) e *RPN* (pilha,
como nas HP: `2` ENTER `3` `+`).

| Sintaxe | Exemplo |
|---|---|
| Variável / função | `R := 50`, `f(x) := x^2 + 1`, `2.4e9 ▶ f0`, `purge(R)` |
| Último resultado | `Ans * 2` |
| Equações | `solve(x^2 - 5x + 6 = 0, x)`, `solve({x + y = 3, x - y = 1}, {x, y})` |
| Cálculo | `diff(sin(x)^2, x)`, `integrate(x*sin(x), x, 0, pi)`, `sum(1/k^2, k, 1, oo)` |
| Listas (elemento a elemento) | `{1, 2, 3} * 2`, `w2dbm({0.001, 1, 10})`, `seq(k^2, k, 1, 5)` |
| Matrizes | `[[1, 2], [3, 4]]^-1`, `det([[1, 2], [3, 4]])` |
| Complexos | `(1 + 2j)(3 - j)`, `10∠45°`, `abs(3 + 4i)`, `arg(i)` |
| Ângulos | `sin(30°)` funciona em qualquer modo |
| RF | `dbm2w(30)`, `w2dbm(2)`, `db2lin(3)`, `lin2db(2)`, `wavelength(2.4e9, 4.4)` |

O botão **Cat** abre o catálogo com todos os comandos, descrição e exemplo. Em **⚙** ficam o
formato numérico (padrão, fixo, científico, engenharia), as casas decimais e a forma dos
complexos (retangular ou polar). Tudo (configurações, histórico, variáveis, pilha) fica salvo
no aparelho.

Convenções: `log(x)` é base 10, `ln(x)` é natural, `log(x, b)` usa a base `b`; `i` e `j` são
a unidade imaginária. Decimais digitados são tratados como frações exatas (`0.1 + 0.2` = `0.3`).
