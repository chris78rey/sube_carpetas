from celery import Celery

from .config import settings
from .service import process_file, resolve_target_folder

app = Celery("pdf_tasks")
if settings.celery_broker_url:
    app.conf.broker_url = settings.celery_broker_url
if settings.celery_result_backend:
    app.conf.result_backend = settings.celery_result_backend


@app.task(name="upload.process_batch")
def process_batch_task(payload):
    folder_name = payload.get("folder_name", "").strip()
    staged_files = payload.get("staged_files", [])
    if not folder_name:
        raise ValueError("folder_name es obligatorio.")
    if not staged_files:
        raise ValueError("staged_files es obligatorio para Celery.")

    target_folder = resolve_target_folder(settings.base_storage, folder_name)
    results = []

    for item in staged_files:
        temp_path = item["temp_path"]
        relative_path = item.get("relative_path", "")
        filename = item.get("filename", "")

        class LocalUploadFile(object):
            def __init__(self, file_path, name):
                self.file = open(file_path, "rb")
                self.filename = name

            def close(self):
                self.file.close()

        upload = LocalUploadFile(temp_path, filename)
        try:
            results.append(
                process_file(
                    folder_name=folder_name,
                    target_folder=target_folder,
                    upload_file=upload,
                    relative_path=relative_path,
                    replace_existing=bool(payload.get("replace_existing", False)),
                    source_ip_reported=payload.get("source_ip_reported", ""),
                    source_hostname=payload.get("source_hostname", ""),
                    source_ip_real=payload.get("source_ip_real", ""),
                )
            )
        finally:
            upload.close()

    return {"target_folder": str(target_folder), "results": results}
