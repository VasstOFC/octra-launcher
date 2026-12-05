#![cfg_attr(
	all(not(debug_assertions), target_os = "windows"),
	windows_subsystem = "windows"
)]
#![allow(unexpected_cfgs)]

mod install;

use tauri::Manager;

fn main() {
	tracing_subscriber::fmt()
		.with_env_filter("info")
		.with_target(false)
		.init();

	let mode = if let Some(install_dir) = install::parse_uninstall_request() {
		match install::engine::relaunch_uninstaller_from_temp(&install_dir) {
			Ok(true) => return,
			Ok(false) => {}
			Err(error) => tracing::warn!("uninstaller relaunch failed: {error}"),
		}
		install::InstallerMode::Uninstall { install_dir }
	} else {
		install::parse_update_request()
			.map(|install_dir| install::InstallerMode::Update { install_dir })
			.unwrap_or(install::InstallerMode::Fresh)
	};

	tauri::Builder::default()
		.plugin(tauri_plugin_dialog::init())
		.plugin(tauri_plugin_opener::init())
		.manage(mode)
		.invoke_handler(tauri::generate_handler![
			install::default_install_dir,
			install::run_install,
			install::launch_installed_app,
			install::installer_mode,
			install::run_update,
			install::run_uninstall,
		])
		.setup(|app| {
			let window = app.get_webview_window("main").expect("main window");
			let _ = window.show();
			let _ = window.set_focus();
			Ok(())
		})
		.run(tauri::generate_context!())
		.expect("error while running Lumen installer");
}
