import logging
from datetime import datetime
from bson import ObjectId
from app.database import get_db
from app.exceptions import CLMException
from app.models.approval import COLLECTION, ApprovalDecision, ApprovalType

logger = logging.getLogger(__name__)


class ApprovalService:

    async def create_approval(self, data: dict) -> dict:
        try:
            db = get_db()
            now = datetime.utcnow()

            votes = [
                {
                    "user_id": uid,
                    "user_name": None,
                    "decision": ApprovalDecision.PENDING.value,
                    "comments": None,
                    "decided_at": None,
                }
                for uid in data["required_approvers"]
            ]

            doc = {
                **data,
                "votes": votes,
                "overall_decision": ApprovalDecision.PENDING.value,
                "decided_at": None,
                "is_escalated": False,
                "escalated_to": None,
                "created_at": now,
                "updated_at": now,
            }

            result = await db[COLLECTION].insert_one(doc)
            doc["_id"] = str(result.inserted_id)

            logger.info("Created approval %s (type: %s, approvers: %d)",
                         doc["_id"], data["approval_type"], len(data["required_approvers"]))
            return self._serialize(doc)

        except Exception as e:
            logger.error("Failed to create approval: %s", e)
            raise CLMException(500, "Failed to create approval")

    async def get_approval(self, approval_id: str) -> dict:
        try:
            db = get_db()
            doc = await db[COLLECTION].find_one({"_id": ObjectId(approval_id)})
            if not doc:
                raise CLMException(404, "Approval not found")
            return self._serialize(doc)
        except CLMException:
            raise
        except Exception as e:
            logger.error("Error getting approval %s: %s", approval_id, e)
            raise CLMException(500, "Failed to get approval")

    async def cast_vote(self, approval_id: str, user_id: str, decision: str, comments: str = None) -> dict:
        try:
            db = get_db()
            doc = await db[COLLECTION].find_one({"_id": ObjectId(approval_id)})
            if not doc:
                raise CLMException(404, "Approval not found")

            if doc["overall_decision"] != ApprovalDecision.PENDING.value:
                raise CLMException(400, "Approval already decided")

            # Find user's vote
            votes = doc["votes"]
            voter = next((v for v in votes if v["user_id"] == user_id), None)
            if not voter:
                raise CLMException(403, "You are not an approver for this request")
            if voter["decision"] != ApprovalDecision.PENDING.value:
                raise CLMException(400, "You have already voted")

            now = datetime.utcnow()
            voter["decision"] = decision
            voter["comments"] = comments
            voter["decided_at"] = now

            # Evaluate overall decision
            overall = self._evaluate(doc["approval_type"], votes, doc["required_approvers"])

            update = {
                "votes": votes,
                "overall_decision": overall,
                "updated_at": now,
            }
            if overall != ApprovalDecision.PENDING.value:
                update["decided_at"] = now

            await db[COLLECTION].update_one(
                {"_id": ObjectId(approval_id)},
                {"$set": update}
            )

            logger.info("Vote cast on approval %s by %s: %s (overall: %s)",
                         approval_id, user_id, decision, overall)

            updated = await db[COLLECTION].find_one({"_id": ObjectId(approval_id)})
            return self._serialize(updated)

        except CLMException:
            raise
        except Exception as e:
            logger.error("Error casting vote on %s: %s", approval_id, e)
            raise CLMException(500, "Failed to cast vote")

    async def get_pending_for_user(self, user_id: str) -> list[dict]:
        try:
            db = get_db()
            cursor = db[COLLECTION].find({
                "overall_decision": ApprovalDecision.PENDING.value,
                "required_approvers": user_id,
                "votes": {"$elemMatch": {
                    "user_id": user_id,
                    "decision": ApprovalDecision.PENDING.value,
                }}
            }).sort("created_at", -1)
            return [self._serialize(doc) async for doc in cursor]
        except Exception as e:
            logger.error("Error getting pending approvals for %s: %s", user_id, e)
            raise CLMException(500, "Failed to get pending approvals")

    # ── Core decision logic (mirrors Approval.evaluate_decision) ──
    @staticmethod
    def _evaluate(approval_type: str, votes: list[dict], required: list[str]) -> str:
        cast = [v for v in votes if v["decision"] != ApprovalDecision.PENDING.value]
        if not cast:
            return ApprovalDecision.PENDING.value

        if approval_type == ApprovalType.FIRST_PERSON.value:
            return cast[0]["decision"]

        approved = sum(1 for v in cast if v["decision"] == ApprovalDecision.APPROVED.value)
        rejected = sum(1 for v in cast if v["decision"] == ApprovalDecision.REJECTED.value)
        total = len(required)

        if approval_type == ApprovalType.ALL.value:
            if rejected > 0:
                return ApprovalDecision.REJECTED.value
            if approved == total:
                return ApprovalDecision.APPROVED.value
            return ApprovalDecision.PENDING.value

        if approval_type == ApprovalType.MAJORITY.value:
            threshold = total / 2
            if approved > threshold:
                return ApprovalDecision.APPROVED.value
            if rejected > threshold:
                return ApprovalDecision.REJECTED.value
            if len(cast) >= total:
                return ApprovalDecision.REJECTED.value
            return ApprovalDecision.PENDING.value

        return ApprovalDecision.PENDING.value

    @staticmethod
    def _serialize(doc: dict) -> dict:
        if doc and "_id" in doc:
            doc["_id"] = str(doc["_id"])
        for key in ("created_at", "updated_at", "decided_at"):
            if key in doc and isinstance(doc[key], datetime):
                doc[key] = doc[key].isoformat()
        return doc


approval_service = ApprovalService()
