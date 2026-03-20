from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import firebase_admin
from firebase_admin import firestore


class FirestoreDBService:
    @staticmethod
    def _client() -> firestore.Client:
        try:
            firebase_admin.get_app()
        except ValueError:
            raise RuntimeError("Firebase Admin is not initialized")
        return firestore.client()

    @staticmethod
    def _user_id_value(user_id: int) -> str:
        return str(user_id)

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    @staticmethod
    def _generate_numeric_id() -> int:
        return int(datetime.now(timezone.utc).timestamp() * 1000)

    @staticmethod
    def _delete_by_user(collection_name: str, user_id: int):
        db = FirestoreDBService._client()
        uid = FirestoreDBService._user_id_value(user_id)
        docs = db.collection(collection_name).where("user_id", "==", uid).stream()
        batch = db.batch()
        count = 0
        for doc in docs:
            batch.delete(doc.reference)
            count += 1
            if count % 400 == 0:
                batch.commit()
                batch = db.batch()
        if count % 400 != 0:
            batch.commit()

    @staticmethod
    def replace_tasks_for_user(user_id: int, tasks: List[Dict[str, Any]]):
        db = FirestoreDBService._client()
        uid = FirestoreDBService._user_id_value(user_id)
        FirestoreDBService._delete_by_user("tasks", user_id)

        batch = db.batch()
        for task in tasks:
            task_id = str(task.get("task_id"))
            doc_id = f"{uid}_{task_id}"
            payload = {
                **task,
                "task_id": task_id,
                "user_id": uid,
                "created_at": FirestoreDBService._now_iso(),
            }
            batch.set(db.collection("tasks").document(doc_id), payload)
        batch.commit()

    @staticmethod
    def get_tasks_for_user(user_id: int) -> List[Dict[str, Any]]:
        db = FirestoreDBService._client()
        uid = FirestoreDBService._user_id_value(user_id)
        docs = db.collection("tasks").where("user_id", "==", uid).stream()
        tasks = [doc.to_dict() for doc in docs]
        tasks.sort(key=lambda item: item.get("task_id", ""))
        return tasks

    @staticmethod
    def create_plan(user_id: int, plan_payload: Dict[str, Any]) -> int:
        db = FirestoreDBService._client()
        uid = FirestoreDBService._user_id_value(user_id)

        plan_id = FirestoreDBService._generate_numeric_id()
        for _ in range(5):
            doc_ref = db.collection("plans").document(str(plan_id))
            if not doc_ref.get().exists:
                break
            plan_id += 1

        payload = {
            **plan_payload,
            "id": plan_id,
            "user_id": uid,
            "created_at": FirestoreDBService._now_iso(),
        }
        db.collection("plans").document(str(plan_id)).set(payload)
        return plan_id

    @staticmethod
    def get_plans_for_user(user_id: int) -> List[Dict[str, Any]]:
        db = FirestoreDBService._client()
        uid = FirestoreDBService._user_id_value(user_id)
        docs = db.collection("plans").where("user_id", "==", uid).stream()
        plans = [doc.to_dict() for doc in docs]
        plans.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        return plans

    @staticmethod
    def get_plan_for_user(user_id: int, plan_id: int) -> Optional[Dict[str, Any]]:
        db = FirestoreDBService._client()
        uid = FirestoreDBService._user_id_value(user_id)
        doc = db.collection("plans").document(str(plan_id)).get()
        if not doc.exists:
            return None
        payload = doc.to_dict()
        if payload.get("user_id") != uid:
            return None
        return payload

    @staticmethod
    def update_plan_status(user_id: int, plan_id: int, status: str) -> bool:
        db = FirestoreDBService._client()
        uid = FirestoreDBService._user_id_value(user_id)
        doc_ref = db.collection("plans").document(str(plan_id))
        doc = doc_ref.get()
        if not doc.exists:
            return False
        payload = doc.to_dict()
        if payload.get("user_id") != uid:
            return False
        doc_ref.update({"status": status})
        return True

    @staticmethod
    def create_feedback(user_id: int, feedback_payload: Dict[str, Any]) -> int:
        db = FirestoreDBService._client()
        uid = FirestoreDBService._user_id_value(user_id)

        feedback_id = FirestoreDBService._generate_numeric_id()
        for _ in range(5):
            doc_ref = db.collection("feedback").document(str(feedback_id))
            if not doc_ref.get().exists:
                break
            feedback_id += 1

        payload = {
            **feedback_payload,
            "id": feedback_id,
            "user_id": uid,
            "created_at": FirestoreDBService._now_iso(),
        }
        db.collection("feedback").document(str(feedback_id)).set(payload)
        return feedback_id

    @staticmethod
    def get_feedback_for_user(user_id: int) -> List[Dict[str, Any]]:
        db = FirestoreDBService._client()
        uid = FirestoreDBService._user_id_value(user_id)
        docs = db.collection("feedback").where("user_id", "==", uid).stream()
        records = [doc.to_dict() for doc in docs]
        records.sort(key=lambda item: item.get("created_at", ""))
        return records
