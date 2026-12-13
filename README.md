# Calculadora de Engenharia

Calculadora de engenharia completa, inspirada nas capacidades da HP Prime, com foco em
**telecomunicações e antenas**. Funciona **100% offline** e só usa ferramentas gratuitas e de
código aberto.

> Estado: **F0 – Fundação** concluída. Veja o [plano de execução](docs/PLANO.md).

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

`npm run dev` e `npm run build` executam antes `scripts/preparar-python.mjs`. Esse script copia o
Pyodide, baixa os pacotes Python com conferência de SHA-256 e empacota `core/calceng`. É o único
passo que usa a internet, e só na primeira vez.

## Usando

Digite expressões como `2^10`, `diff(x^3, x)`, `integrate(x*sin(x), x)`, `(1+2j)(3-j)`,
`dbm2w(30)`, `w2dbm(2)`, `wavelength(2.4e9, 4.4)`. Os botões **RAD/DEG** e **EXATO/APROX**
mudam o modo de ângulo e o resultado em destaque.

Convenções: `log(x)` é base 10, `ln(x)` é natural, `log(x, b)` usa a base `b`; `i` e `j` são
a unidade imaginária.
