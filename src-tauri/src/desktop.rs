use std::net::TcpListener;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;

use tauri::{App, AppHandle, Manager, WebviewUrl, WebviewWindowBuilder};

/// Puerto preferido (el mismo que `langgraph dev`). Si está ocupado se usa otro libre.
const PREFERRED_PORT: u16 = 2024;

pub struct ServerProcess(pub Mutex<Option<Child>>);

fn pick_port() -> u16 {
    if let Ok(port) = std::env::var("LGCHAT_PORT") {
        if let Ok(p) = port.parse() {
            return p;
        }
    }
    if TcpListener::bind(("127.0.0.1", PREFERRED_PORT)).is_ok() {
        return PREFERRED_PORT;
    }
    TcpListener::bind(("127.0.0.1", 0))
        .and_then(|l| l.local_addr())
        .map(|a| a.port())
        .unwrap_or(PREFERRED_PORT)
}

fn server_executable(app: &App) -> Option<PathBuf> {
    let exe = if cfg!(windows) { "lgchat-server.exe" } else { "lgchat-server" };
    // Instalado: <recursos>/lgchat-server/... ; desarrollo: ../server/dist/...
    let mut candidates = Vec::new();
    if let Ok(res) = app.path().resource_dir() {
        candidates.push(res.join("lgchat-server").join(exe));
    }
    candidates.push(
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../server/dist/lgchat-server")
            .join(exe),
    );
    candidates.into_iter().find(|p| p.exists())
}

fn log_file(app: &App) -> Option<std::fs::File> {
    let dir = app.path().app_log_dir().ok()?;
    std::fs::create_dir_all(&dir).ok()?;
    std::fs::File::create(dir.join("servidor.log")).ok()
}

pub fn setup(app: &mut App) -> Result<(), Box<dyn std::error::Error>> {
    let port = pick_port();
    let mut child = None;

    match server_executable(app) {
        Some(exe) => {
            let mut cmd = Command::new(&exe);
            cmd.env("LGCHAT_PORT", port.to_string())
                .env("PYTHONIOENCODING", "utf-8")
                .stdin(Stdio::piped());
            match log_file(app) {
                Some(f) => {
                    let f2 = f.try_clone()?;
                    cmd.stdout(Stdio::from(f)).stderr(Stdio::from(f2));
                }
                None => {
                    cmd.stdout(Stdio::null()).stderr(Stdio::null());
                }
            }
            #[cfg(windows)]
            {
                use std::os::windows::process::CommandExt;
                const CREATE_NO_WINDOW: u32 = 0x0800_0000;
                cmd.creation_flags(CREATE_NO_WINDOW);
            }
            match cmd.spawn() {
                Ok(c) => child = Some(c),
                Err(e) => eprintln!("[lgchat] no se pudo arrancar {}: {e}", exe.display()),
            }
        }
        None => eprintln!("[lgchat] no se encontró lgchat-server; se usa un servidor externo"),
    }
    app.manage(ServerProcess(Mutex::new(child)));

    let url = format!("loading.html?port={port}");
    WebviewWindowBuilder::new(app, "main", WebviewUrl::App(url.into()))
        .title("LangGraph Chat")
        .inner_size(1180.0, 820.0)
        .min_inner_size(420.0, 520.0)
        .build()?;
    Ok(())
}

pub fn stop_server(app: &AppHandle) {
    if let Some(state) = app.try_state::<ServerProcess>() {
        if let Ok(mut guard) = state.0.lock() {
            if let Some(mut child) = guard.take() {
                // Cerrar stdin hace que el servidor core termine; luego se mata el proceso Python.
                drop(child.stdin.take());
                let _ = child.kill();
                let _ = child.wait();
            }
        }
    }
}
