//! LangGraph Chat.
//!
//! Escritorio (Windows/Linux): arranca el servidor LangGraph empaquetado
//! (`lgchat-server`, Python + PyInstaller) como proceso hijo en un puerto libre,
//! muestra `loading.html` hasta que responde `/ok` y entonces abre el chat.
//! Al cerrar la app se termina el servidor.
//!
//! Android: la interfaz abre `loading.html?movil=1`, que espera al agente que
//! corre dentro del móvil (servicio `LgChatService`, en `android-extra/`, con
//! Node.js, FreeLLMAPI y el agente LangGraph.js). También puede conectarse por
//! red al servidor de un PC.

#[cfg(desktop)]
mod desktop;

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    let builder = tauri::Builder::default();

    #[cfg(desktop)]
    let builder = builder.setup(|app| {
        desktop::setup(app)?;
        Ok(())
    });

    let app = builder
        .build(tauri::generate_context!())
        .expect("error al iniciar LangGraph Chat");

    app.run(|_handle, _event| {
        #[cfg(desktop)]
        if let tauri::RunEvent::Exit = _event {
            desktop::stop_server(_handle);
        }
    });
}
