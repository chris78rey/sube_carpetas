import os
import socket
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import json

import requests
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFileDialog,
    QLabel,
    QListView,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QTreeView,
    QVBoxLayout,
    QWidget,
)


MAX_PARALLEL_FOLDERS = 3


def app_base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def load_runtime_config() -> dict:
    defaults = {
        "api_base_url": "http://127.0.0.1:18080",
        "client_api_token": "",
    }
    config_path = app_base_dir() / "config.json"
    if config_path.exists() and config_path.is_file():
        try:
            payload = json.loads(config_path.read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                if "api_base_url" in payload and str(payload["api_base_url"]).strip():
                    defaults["api_base_url"] = str(payload["api_base_url"]).strip()
                if "client_api_token" in payload:
                    defaults["client_api_token"] = str(payload["client_api_token"]).strip()
        except Exception:
            pass

    env_url = os.getenv("API_BASE_URL", "").strip()
    env_token = os.getenv("CLIENT_API_TOKEN", "").strip()
    if env_url:
        defaults["api_base_url"] = env_url
    if env_token:
        defaults["client_api_token"] = env_token
    return defaults


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super(MainWindow, self).__init__()
        self.runtime = load_runtime_config()
        self.api_base = self.runtime["api_base_url"].rstrip("/")
        self.upload_endpoint = self.api_base + "/api/v1/upload-folder"
        self.health_endpoint = self.api_base + "/health"
        self.client_token = self.runtime["client_api_token"]

        self.setWindowTitle("Subida de Carpetas PDF")
        self.resize(900, 620)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)

        self.status_label = QLabel("Estado API: sin verificar")
        layout.addWidget(self.status_label)

        self.upload_button = QPushButton("Seleccionar carpetas y subir")
        self.upload_button.clicked.connect(self.select_and_upload)
        layout.addWidget(self.upload_button)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        layout.addWidget(self.log)

    def log_line(self, text: str) -> None:
        self.log.append(text)

    def check_api_health(self) -> bool:
        try:
            response = requests.get(self.health_endpoint, timeout=5, headers=self.request_headers())
            response.raise_for_status()
            storage = response.json().get("storage", "")
            self.status_label.setText(
                "Estado API: OK | URL: {0} | Destino: {1}".format(self.api_base, storage)
            )
            return True
        except Exception as exc:
            self.status_label.setText("Estado API: NO DISPONIBLE")
            QMessageBox.critical(self, "API no disponible", str(exc))
            return False

    def select_and_upload(self) -> None:
        if not self.check_api_health():
            return

        folders = self.pick_folders()
        if not folders:
            return

        folders_with_pdfs = [folder for folder in folders if self.has_pdfs(folder)]
        skipped = len(folders) - len(folders_with_pdfs)
        self.log_line("Carpetas seleccionadas: {0}".format(len(folders)))
        self.log_line("Carpetas con PDFs: {0}".format(len(folders_with_pdfs)))
        if skipped:
            self.log_line("Carpetas omitidas sin PDFs: {0}".format(skipped))
        if not folders_with_pdfs:
            QMessageBox.warning(self, "Sin PDFs", "Ninguna carpeta contiene PDFs.")
            return

        self.upload_button.setEnabled(False)
        try:
            results = self.upload_folders(folders_with_pdfs)
        finally:
            self.upload_button.setEnabled(True)

        ok_count = 0
        err_count = 0
        for item in sorted(results, key=lambda x: x["folder"]):
            if item["status"] == "ok":
                ok_count += 1
                self.log_line(
                    "OK {0}: total={1} optimizados={2}".format(
                        item["folder"], item["total"], item["optimized"]
                    )
                )
            else:
                err_count += 1
                self.log_line("ERROR {0}: {1}".format(item["folder"], item["error"]))
        self.log_line("Resumen -> ok={0} error={1}".format(ok_count, err_count))

    def pick_folders(self):
        dialog = QFileDialog(self, "Selecciona una o mas carpetas")
        dialog.setFileMode(QFileDialog.Directory)
        dialog.setOption(QFileDialog.ShowDirsOnly, True)
        dialog.setOption(QFileDialog.DontUseNativeDialog, True)
        for view in dialog.findChildren((QListView, QTreeView)):
            view.setSelectionMode(QAbstractItemView.ExtendedSelection)
        if not dialog.exec_():
            return []
        selected = []
        seen = set()
        for raw in dialog.selectedFiles():
            folder = Path(raw)
            if folder.exists() and folder.is_dir():
                norm = str(folder.resolve())
                if norm not in seen:
                    seen.add(norm)
                    selected.append(folder)
        return selected

    def has_pdfs(self, folder: Path) -> bool:
        for _ in folder.rglob("*.pdf"):
            return True
        return False

    def collect_pdfs(self, folder: Path):
        files = []
        for path in folder.rglob("*.pdf"):
            if path.is_file():
                rel = str(path.parent.relative_to(folder)).replace("\\", "/")
                files.append((path, "" if rel == "." else rel))
        files.sort(key=lambda item: (item[1], item[0].name))
        return files

    def upload_folders(self, folders):
        results = []
        workers = min(MAX_PARALLEL_FOLDERS, max(1, len(folders)))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(self.upload_one_folder, folder) for folder in folders]
            for future in as_completed(futures):
                results.append(future.result())
        return results

    def upload_one_folder(self, folder: Path) -> dict:
        files = self.collect_pdfs(folder)
        if not files:
            return {"folder": folder.name, "status": "error", "error": "Sin PDFs.", "total": 0, "optimized": 0}

        payload = [
            ("folder_name", folder.name),
            ("replace_existing", "false"),
            ("source_ip_reported", self.safe_ip()),
            ("source_hostname", socket.gethostname()),
        ]
        multipart = []
        handles = []
        try:
            for path, rel_parent in files:
                payload.append(("relative_paths", rel_parent))
                fh = open(str(path), "rb")
                handles.append(fh)
                multipart.append(("files", (path.name, fh, "application/pdf")))

            response = requests.post(
                self.upload_endpoint,
                data=payload,
                files=multipart,
                timeout=600,
                headers=self.request_headers(),
            )
            response.raise_for_status()
            data = response.json()
            optimized = len([r for r in data.get("results", []) if r.get("optimized")])
            return {
                "folder": folder.name,
                "status": "ok",
                "error": "",
                "total": len(data.get("results", [])),
                "optimized": optimized,
            }
        except Exception as exc:
            return {
                "folder": folder.name,
                "status": "error",
                "error": str(exc),
                "total": 0,
                "optimized": 0,
            }
        finally:
            for fh in handles:
                try:
                    fh.close()
                except Exception:
                    pass

    def safe_ip(self) -> str:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return ""

    def request_headers(self) -> dict:
        if self.client_token:
            return {"x-client-token": self.client_token}
        return {}


def main() -> int:
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())
