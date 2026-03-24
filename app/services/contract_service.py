import logging
import math
from datetime import datetime
from typing import Optional
from bson import ObjectId
from app.database import get_db, get_es
from app.exceptions import CLMException
from app.models.contract import Contract, ContractStatus, COLLECTION

logger = logging.getLogger(__name__)


class ContractService:
    """
    Mirrors MentorServiceImpl pattern:
    - CRUD operations with proper error handling
    - Logging at appropriate levels (debug, info, warn, error)
    - Elasticsearch sync for search
    """

    # ── CREATE ──
    async def create_contract(self, data: dict, owner_id: str) -> dict:
        try:
            db = get_db()
            now = datetime.utcnow()

            # Auto-generate contract number
            count = await db[COLLECTION].count_documents({})
            contract_number = f"CLM-{now.year}-{str(count + 1).zfill(4)}"

            doc = {
                **data,
                "contract_number": contract_number,
                "status": ContractStatus.DRAFT.value,
                "owner_id": owner_id,
                "status_history": [],
                "created_at": now,
                "updated_at": now,
            }

            result = await db[COLLECTION].insert_one(doc)
            doc["_id"] = str(result.inserted_id)

            # Sync to Elasticsearch for search
            await self._sync_to_elastic(doc)

            logger.info("Created contract %s (owner: %s)", contract_number, owner_id)
            return self._serialize(doc)

        except CLMException:
            raise
        except Exception as e:
            logger.error("Failed to create contract: %s", e)
            raise CLMException(500, "Failed to create contract")

    # ── GET BY ID ──
    async def get_contract_by_id(self, contract_id: str) -> dict:
        try:
            db = get_db()
            doc = await db[COLLECTION].find_one({"_id": ObjectId(contract_id)})
            if not doc:
                logger.warning("Contract not found with id: %s", contract_id)
                raise CLMException(404, "Contract not found")
            logger.debug("Fetched contract %s", contract_id)
            return self._serialize(doc)
        except CLMException:
            raise
        except Exception as e:
            logger.error("Error getting contract %s: %s", contract_id, e)
            raise CLMException(500, "Failed to get contract")

    # ── GET ALL (paginated + filtered) ──
    async def get_all_contracts(
        self,
        page: int = 1,
        page_size: int = 10,
        status: Optional[str] = None,
        contract_type: Optional[str] = None,
        owner_id: Optional[str] = None,
        search: Optional[str] = None,
    ) -> dict:
        try:
            # If search query provided, use Elasticsearch
            if search:
                return await self._search_elastic(search, page, page_size)

            # Otherwise use MongoDB with filters
            db = get_db()
            query = {}
            if status:
                query["status"] = status
            if contract_type:
                query["contract_type"] = contract_type
            if owner_id:
                query["owner_id"] = owner_id

            skip = (page - 1) * page_size
            total = await db[COLLECTION].count_documents(query)
            cursor = db[COLLECTION].find(query).sort("created_at", -1).skip(skip).limit(page_size)
            items = [self._serialize(doc) async for doc in cursor]

            logger.debug("Fetched %d contracts (page %d)", len(items), page)
            return {
                "items": items,
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": math.ceil(total / page_size) if total > 0 else 0,
            }

        except CLMException:
            raise
        except Exception as e:
            logger.error("Failed to get contracts: %s", e)
            raise CLMException(500, "Failed to get contracts")

    # ── UPDATE ──
    async def update_contract(self, contract_id: str, data: dict) -> dict:
        try:
            db = get_db()
            existing = await db[COLLECTION].find_one({"_id": ObjectId(contract_id)})
            if not existing:
                logger.warning("Contract not found with id: %s to update", contract_id)
                raise CLMException(404, "Contract not found")

            update_data = {k: v for k, v in data.items() if v is not None}
            update_data["updated_at"] = datetime.utcnow()

            await db[COLLECTION].update_one(
                {"_id": ObjectId(contract_id)},
                {"$set": update_data}
            )

            updated = await db[COLLECTION].find_one({"_id": ObjectId(contract_id)})
            await self._sync_to_elastic(updated)

            logger.info("Updated contract %s", contract_id)
            return self._serialize(updated)

        except CLMException:
            raise
        except Exception as e:
            logger.error("Error updating contract %s: %s", contract_id, e)
            raise CLMException(500, "Failed to update contract")

    # ── DELETE ──
    async def delete_contract(self, contract_id: str) -> None:
        try:
            db = get_db()
            result = await db[COLLECTION].delete_one({"_id": ObjectId(contract_id)})
            if result.deleted_count == 0:
                raise CLMException(404, "Contract not found")

            # Remove from Elasticsearch
            es = get_es()
            if es:
                try:
                    await es.delete(index="clm_contracts", id=contract_id, ignore=[404])
                except Exception:
                    pass

            logger.info("Deleted contract %s", contract_id)
        except CLMException:
            raise
        except Exception as e:
            logger.error("Failed to delete contract %s: %s", contract_id, e)
            raise CLMException(500, "Failed to delete contract")

    # ── STATUS CHANGE ──
    async def change_status(self, contract_id: str, new_status: str, user_id: str, reason: str = None) -> dict:
        try:
            db = get_db()
            doc = await db[COLLECTION].find_one({"_id": ObjectId(contract_id)})
            if not doc:
                raise CLMException(404, "Contract not found")

            old_status = doc.get("status")
            now = datetime.utcnow()

            status_change = {
                "from_status": old_status,
                "to_status": new_status,
                "changed_by": user_id,
                "changed_at": now,
                "reason": reason,
            }

            await db[COLLECTION].update_one(
                {"_id": ObjectId(contract_id)},
                {
                    "$set": {"status": new_status, "updated_at": now},
                    "$push": {"status_history": status_change},
                }
            )

            updated = await db[COLLECTION].find_one({"_id": ObjectId(contract_id)})
            await self._sync_to_elastic(updated)

            logger.info("Contract %s status: %s → %s", contract_id, old_status, new_status)
            return self._serialize(updated)

        except CLMException:
            raise
        except Exception as e:
            logger.error("Error changing status for %s: %s", contract_id, e)
            raise CLMException(500, "Failed to change contract status")

    # ── Elasticsearch sync ──
    async def _sync_to_elastic(self, doc: dict):
        es = get_es()
        if not es:
            return
        try:
            es_doc = {
                "title": doc.get("title"),
                "contract_number": doc.get("contract_number"),
                "contract_type": doc.get("contract_type"),
                "status": doc.get("status"),
                "description": doc.get("description", ""),
                "owner_id": doc.get("owner_id"),
                "tags": doc.get("tags", []),
                "parties": [p.get("name", "") for p in doc.get("parties", [])],
                "total_value": doc.get("total_value"),
                "created_at": doc.get("created_at"),
                "updated_at": doc.get("updated_at"),
            }
            doc_id = str(doc["_id"])
            await es.index(index="clm_contracts", id=doc_id, document=es_doc)
        except Exception as e:
            logger.warning("Elastic sync failed for contract: %s", e)

    async def _search_elastic(self, query: str, page: int, page_size: int) -> dict:
        es = get_es()
        if not es:
            raise CLMException(503, "Search service unavailable")

        body = {
            "query": {
                "multi_match": {
                    "query": query,
                    "fields": ["title^3", "description", "contract_number^2", "tags", "parties"],
                    "fuzziness": "AUTO",
                }
            },
            "from": (page - 1) * page_size,
            "size": page_size,
        }

        result = await es.search(index="clm_contracts", body=body)
        hits = result["hits"]
        total = hits["total"]["value"]

        # Fetch full docs from Mongo using ES hit IDs
        db = get_db()
        items = []
        for hit in hits["hits"]:
            doc = await db[COLLECTION].find_one({"_id": ObjectId(hit["_id"])})
            if doc:
                items.append(self._serialize(doc))

        return {
            "items": items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": math.ceil(total / page_size) if total > 0 else 0,
        }

    # ── Serialization helper ──
    @staticmethod
    def _serialize(doc: dict) -> dict:
        if doc and "_id" in doc:
            doc["_id"] = str(doc["_id"])
        # Convert datetime fields for JSON
        for key in ("created_at", "updated_at", "signed_date"):
            if key in doc and isinstance(doc[key], datetime):
                doc[key] = doc[key].isoformat()
        return doc


contract_service = ContractService()
