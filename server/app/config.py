import os
from ipaddress import ip_network
from pathlib import Path


class Settings(object):
    def __init__(self) -> None:
        self.host = os.getenv("APP_HOST", "0.0.0.0")
        self.port = int(os.getenv("APP_PORT", "8000"))
        self.base_storage = Path(os.getenv("BASE_STORAGE_DIR", "./storage")).resolve()
        self.db_path = Path(os.getenv("DB_PATH", "./storage/audit.db")).resolve()
        self.max_workers = int(os.getenv("MAX_WORKERS", "4"))
        self.size_threshold_bytes = int(os.getenv("SIZE_THRESHOLD_BYTES", str(60 * 1024)))
        self.celery_broker_url = os.getenv("CELERY_BROKER_URL", "")
        self.celery_result_backend = os.getenv("CELERY_RESULT_BACKEND", "")
        self.allow_insecure_http = os.getenv("ALLOW_INSECURE_HTTP", "true").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }
        self.client_api_token = os.getenv("CLIENT_API_TOKEN", "").strip()
        raw_networks = os.getenv("ALLOWED_CLIENT_NETWORKS", "").strip()
        self.allowed_client_networks = []
        if raw_networks:
            for item in raw_networks.split(","):
                value = item.strip()
                if value:
                    self.allowed_client_networks.append(ip_network(value, strict=False))


settings = Settings()
