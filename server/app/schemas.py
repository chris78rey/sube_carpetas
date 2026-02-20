from typing import List

from pydantic import BaseModel


class FileResult(BaseModel):
    filename: str
    relative_path: str
    sha256: str
    status: str
    optimized: bool
    was_signed: bool
    message: str
    target_path: str


class UploadResponse(BaseModel):
    folder_name: str
    target_folder: str
    replace_existing: bool
    results: List[FileResult]
