// Roda o Gradle do projeto Android (gradlew no Linux/macOS, gradlew.bat no Windows) e diz
// onde ficou o APK. Requer JDK 21 (JAVA_HOME) e o Android SDK (ANDROID_HOME ou local.properties).
import { spawnSync } from "node:child_process";
import { existsSync, readdirSync } from "node:fs";
import { join } from "node:path";

const tarefa = process.argv[2] ?? "assembleDebug";
if (!/^[A-Za-z:]+$/.test(tarefa)) throw new Error(`tarefa do Gradle inválida: ${tarefa}`);
const pasta = join(import.meta.dirname, "..", "android");
const windows = process.platform === "win32";
const gradlew = join(pasta, windows ? "gradlew.bat" : "gradlew");
// no Windows o .bat precisa do cmd; a tarefa já foi validada acima
const r = windows
  ? spawnSync(`"${gradlew}" ${tarefa}`, { cwd: pasta, stdio: "inherit", shell: true })
  : spawnSync(gradlew, [tarefa], { cwd: pasta, stdio: "inherit" });
if (r.status !== 0) process.exit(r.status ?? 1);

const tipo = tarefa.toLowerCase().includes("release") ? "release" : "debug";
const saida = join(pasta, "app", "build", "outputs", "apk", tipo);
if (existsSync(saida)) {
  for (const f of readdirSync(saida).filter((n) => n.endsWith(".apk"))) console.log(`APK: ${join(saida, f)}`);
}
