// Janela única que carrega o app web (pasta dist): todo o cálculo roda no Pyodide, dentro da
// WebView. O lado Rust não expõe nenhum comando.
#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("erro ao iniciar a Calculadora de Engenharia");
}
