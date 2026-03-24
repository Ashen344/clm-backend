import logging
from datetime import datetime
from typing import Optional
from bson import ObjectId
from app.database import get_db
from app.exceptions import CLMException
from app.models.workflow import (
    COLLECTION, WorkflowStatus, StepStatus, WorkflowTrigger,
)
from app.models.contract import ContractStatus

logger = logging.getLogger(__name__)


class WorkflowEngine:

    # ── CREATE WORKFLOW ──
    async def create_workflow(self, data: dict, user_id: str) -> dict:
        try:
            db = get_db()

            # Verify contract exists
            contract = await db["contracts"].find_one({"_id": ObjectId(data["contract_id"])})
            if not contract:
                raise CLMException(404, "Contract not found")

            now = datetime.utcnow()
            steps = []
            for i, step_data in enumerate(data.get("steps", [])):
                steps.append({
                    "step_number": i + 1,
                    "name": step_data["name"],
                    "step_type": step_data["step_type"],
                    "status": StepStatus.PENDING.value if i > 0 else StepStatus.IN_PROGRESS.value,
                    "assigned_to": step_data.get("assigned_to", []),
                    "completed_by": None,
                    "due_date": step_data.get("due_date"),
                    "started_at": now if i == 0 else None,
                    "completed_at": None,
                    "comments": None,
                    "decision": None,
                })

            doc = {
                "contract_id": data["contract_id"],
                "trigger": data["trigger"],
                "status": WorkflowStatus.ACTIVE.value,
                "steps": steps,
                "current_step": 0,
                "escalation_rules": [],
                "initiated_by": user_id,
                "completed_at": None,
                "created_at": now,
                "updated_at": now,
            }

            result = await db[COLLECTION].insert_one(doc)
            doc["_id"] = str(result.inserted_id)

            # Link workflow to contract
            await db["contracts"].update_one(
                {"_id": ObjectId(data["contract_id"])},
                {"$set": {"current_workflow_id": str(result.inserted_id), "updated_at": now}}
            )

            logger.info("Created workflow %s for contract %s (trigger: %s)",
                         doc["_id"], data["contract_id"], data["trigger"])
            return self._serialize(doc)

        except CLMException:
            raise
        except Exception as e:
            logger.error("Failed to create workflow: %s", e)
            raise CLMException(500, "Failed to create workflow")

    # ── GET WORKFLOW ──
    async def get_workflow(self, workflow_id: str) -> dict:
        try:
            db = get_db()
            doc = await db[COLLECTION].find_one({"_id": ObjectId(workflow_id)})
            if not doc:
                raise CLMException(404, "Workflow not found")
            return self._serialize(doc)
        except CLMException:
            raise
        except Exception as e:
            logger.error("Error getting workflow %s: %s", workflow_id, e)
            raise CLMException(500, "Failed to get workflow")

    # ── GET BY CONTRACT ──
    async def get_workflows_by_contract(self, contract_id: str) -> list[dict]:
        try:
            db = get_db()
            cursor = db[COLLECTION].find({"contract_id": contract_id}).sort("created_at", -1)
            return [self._serialize(doc) async for doc in cursor]
        except Exception as e:
            logger.error("Error getting workflows for contract %s: %s", contract_id, e)
            raise CLMException(500, "Failed to get workflows")

    # ── ADVANCE STEP ──
    async def advance_step(self, workflow_id: str, user_id: str, decision: str = None, comments: str = None) -> dict:
        try:
            db = get_db()
            doc = await db[COLLECTION].find_one({"_id": ObjectId(workflow_id)})
            if not doc:
                raise CLMException(404, "Workflow not found")

            if doc["status"] != WorkflowStatus.ACTIVE.value:
                raise CLMException(400, "Workflow is not active")

            steps = doc["steps"]
            current = doc["current_step"]
            now = datetime.utcnow()

            if current >= len(steps):
                raise CLMException(400, "Workflow already completed")

            # Complete current step
            steps[current]["status"] = StepStatus.COMPLETED.value
            steps[current]["completed_by"] = user_id
            steps[current]["completed_at"] = now
            steps[current]["decision"] = decision
            steps[current]["comments"] = comments

            next_step = current + 1
            update = {"steps": steps, "updated_at": now}

            if next_step >= len(steps):
                # All steps done — complete workflow
                update["status"] = WorkflowStatus.COMPLETED.value
                update["completed_at"] = now
                update["current_step"] = next_step

                # Update contract status based on trigger
                await self._update_contract_on_completion(doc, user_id)
                logger.info("Workflow %s completed", workflow_id)
            else:
                # Activate next step
                steps[next_step]["status"] = StepStatus.IN_PROGRESS.value
                steps[next_step]["started_at"] = now
                update["current_step"] = next_step

            await db[COLLECTION].update_one(
                {"_id": ObjectId(workflow_id)},
                {"$set": update}
            )

            updated = await db[COLLECTION].find_one({"_id": ObjectId(workflow_id)})
            return self._serialize(updated)

        except CLMException:
            raise
        except Exception as e:
            logger.error("Error advancing workflow %s: %s", workflow_id, e)
            raise CLMException(500, "Failed to advance workflow")

    # ── REJECT STEP ──
    async def reject_step(self, workflow_id: str, user_id: str, comments: str = None) -> dict:
        try:
            db = get_db()
            doc = await db[COLLECTION].find_one({"_id": ObjectId(workflow_id)})
            if not doc:
                raise CLMException(404, "Workflow not found")

            steps = doc["steps"]
            current = doc["current_step"]
            now = datetime.utcnow()

            steps[current]["status"] = StepStatus.REJECTED.value
            steps[current]["completed_by"] = user_id
            steps[current]["completed_at"] = now
            steps[current]["comments"] = comments
            steps[current]["decision"] = "rejected"

            await db[COLLECTION].update_one(
                {"_id": ObjectId(workflow_id)},
                {"$set": {
                    "steps": steps,
                    "status": WorkflowStatus.CANCELLED.value,
                    "updated_at": now,
                }}
            )

            # Revert contract to draft
            await db["contracts"].update_one(
                {"_id": ObjectId(doc["contract_id"])},
                {"$set": {"status": ContractStatus.DRAFT.value, "updated_at": now}}
            )

            logger.info("Workflow %s rejected at step %d", workflow_id, current + 1)
            updated = await db[COLLECTION].find_one({"_id": ObjectId(workflow_id)})
            return self._serialize(updated)

        except CLMException:
            raise
        except Exception as e:
            logger.error("Error rejecting workflow %s: %s", workflow_id, e)
            raise CLMException(500, "Failed to reject workflow step")

    # ── PRIVATE: Update contract on workflow completion ──
    async def _update_contract_on_completion(self, workflow_doc: dict, user_id: str):
        db = get_db()
        contract_id = workflow_doc["contract_id"]
        trigger = workflow_doc["trigger"]
        now = datetime.utcnow()

        new_status_map = {
            WorkflowTrigger.CREATION.value: ContractStatus.ACTIVE.value,
            WorkflowTrigger.MODIFICATION.value: ContractStatus.AMENDED.value,
            WorkflowTrigger.RENEWAL.value: ContractStatus.RENEWED.value,
        }
        new_status = new_status_map.get(trigger, ContractStatus.ACTIVE.value)

        await db["contracts"].update_one(
            {"_id": ObjectId(contract_id)},
            {
                "$set": {"status": new_status, "updated_at": now},
                "$push": {"status_history": {
                    "from_status": "executing",
                    "to_status": new_status,
                    "changed_by": user_id,
                    "changed_at": now,
                    "reason": f"Workflow completed ({trigger})",
                }}
            }
        )

    @staticmethod
    def _serialize(doc: dict) -> dict:
        if doc and "_id" in doc:
            doc["_id"] = str(doc["_id"])
        for key in ("created_at", "updated_at", "completed_at"):
            if key in doc and isinstance(doc[key], datetime):
                doc[key] = doc[key].isoformat()
        return doc


workflow_engine = WorkflowEngine()
