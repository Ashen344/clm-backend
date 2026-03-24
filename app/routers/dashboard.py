import logging
from fastapi import APIRouter
from app.database import get_db
from app.exceptions import CLMException

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get("/stats")
async def get_dashboard_stats():
    """Summary statistics for the dashboard cards."""
    try:
        db = get_db()

        total = await db["contracts"].count_documents({})
        active = await db["contracts"].count_documents({"status": "active"})
        draft = await db["contracts"].count_documents({"status": "draft"})
        in_review = await db["contracts"].count_documents({"status": "in_review"})
        pending_approval = await db["contracts"].count_documents({"status": "pending_approval"})
        expired = await db["contracts"].count_documents({"status": "expired"})

        pending_approvals = await db["approvals"].count_documents({"overall_decision": "pending"})
        active_workflows = await db["workflows"].count_documents({"status": "active"})

        return {
            "contracts": {
                "total": total,
                "active": active,
                "draft": draft,
                "in_review": in_review,
                "pending_approval": pending_approval,
                "expired": expired,
            },
            "approvals_pending": pending_approvals,
            "active_workflows": active_workflows,
        }
    except Exception as e:
        logger.error("Failed to get dashboard stats: %s", e)
        raise CLMException(500, "Failed to get dashboard stats")


@router.get("/contracts-by-type")
async def contracts_by_type():
    """Contract count grouped by type — for pie charts."""
    try:
        db = get_db()
        pipeline = [
            {"$group": {"_id": "$contract_type", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
        ]
        results = []
        async for doc in db["contracts"].aggregate(pipeline):
            results.append({"type": doc["_id"], "count": doc["count"]})
        return results
    except Exception as e:
        logger.error("Failed to get contracts by type: %s", e)
        raise CLMException(500, "Failed to get analytics")


@router.get("/contracts-by-status")
async def contracts_by_status():
    """Contract count grouped by status — for bar charts."""
    try:
        db = get_db()
        pipeline = [
            {"$group": {"_id": "$status", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}},
        ]
        results = []
        async for doc in db["contracts"].aggregate(pipeline):
            results.append({"status": doc["_id"], "count": doc["count"]})
        return results
    except Exception as e:
        logger.error("Failed to get contracts by status: %s", e)
        raise CLMException(500, "Failed to get analytics")


@router.get("/expiring-soon")
async def expiring_contracts():
    """Contracts expiring within 30 days."""
    try:
        from datetime import datetime, timedelta
        db = get_db()
        now = datetime.utcnow()
        threshold = now + timedelta(days=30)

        cursor = db["contracts"].find({
            "status": "active",
            "expiry_date": {"$gte": now, "$lte": threshold},
        }).sort("expiry_date", 1).limit(20)

        results = []
        async for doc in cursor:
            doc["_id"] = str(doc["_id"])
            results.append({
                "id": doc["_id"],
                "title": doc.get("title"),
                "contract_number": doc.get("contract_number"),
                "expiry_date": doc.get("expiry_date"),
                "days_remaining": (doc.get("expiry_date") - now.date()).days if doc.get("expiry_date") else None,
            })
        return results
    except Exception as e:
        logger.error("Failed to get expiring contracts: %s", e)
        raise CLMException(500, "Failed to get expiring contracts")
