from datetime import datetime, timezone
from typing import Optional

import firebase_admin
from firebase_admin import storage


class FirebaseStorageService:
    @staticmethod
    def upload_csv_backup(user_id: int, file_bytes: bytes, original_filename: str) -> Optional[str]:
        """
        Upload CSV bytes to Firebase Storage.
        Returns a gs:// URL if successful, otherwise None.
        """
        try:
            app = firebase_admin.get_app()
            bucket = storage.bucket(app=app)
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            path = f"users/{user_id}/task_uploads/{timestamp}_{original_filename}"

            blob = bucket.blob(path)
            blob.upload_from_string(file_bytes, content_type="text/csv")
            return f"gs://{bucket.name}/{path}"
        except Exception:
            return None
