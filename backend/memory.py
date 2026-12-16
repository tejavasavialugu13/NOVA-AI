"""
NOVA AI 2.0
File: backend/memory.py

Smart Memory Management:
- Save and retrieve memories
- Categorize memories
- Detect duplicate memories
- Search relevant memories
- Update existing memories
- Confirm memory deletion
- Process memory commands
"""

import logging
import re
from difflib import SequenceMatcher

from backend import database as db
from backend import config


logger = config.logger

MEMORY_CATEGORIES = getattr(
    config,
    "MEMORY_CATEGORIES",
    ["education", "skills", "preferences", "personal", "general"],
)

SIMILARITY_THRESHOLD = getattr(
    config,
    "MEMORY_SIMILARITY_THRESHOLD",
    0.78,
)

MAX_MEMORY_RESULTS = getattr(
    config,
    "MAX_MEMORY_RESULTS",
    getattr(config, "MEMORY_MAX_RESULTS", 5),
)


def normalize_text(text):
    """Normalize text for comparisons and searching."""
    if not isinstance(text, str):
        return ""

    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s]", "", text)

    return text


def calculate_similarity(first, second):
    """Calculate similarity between two memory strings."""
    first = normalize_text(first)
    second = normalize_text(second)

    if not first or not second:
        return 0.0

    return SequenceMatcher(None, first, second).ratio()


def validate_memory_content(content):
    """Validate and normalize memory content."""
    if not isinstance(content, str):
        return False, "Memory content must be text."

    content = content.strip()

    if not content:
        return False, "Memory content cannot be empty."

    if len(content) > 2000:
        return False, "Memory content cannot exceed 2000 characters."

    return True, content


def validate_category(category):
    """Validate a memory category."""
    if not isinstance(category, str):
        return False, "Invalid memory category."

    category = category.strip().lower()

    if category not in MEMORY_CATEGORIES:
        return False, (
            "Invalid category. Available categories: "
            + ", ".join(MEMORY_CATEGORIES)
        )

    return True, category


def get_all_memories():
    """Retrieve all saved memories."""
    try:
        memories = db.get_all_memories()
        return memories if isinstance(memories, list) else []
    except Exception:
        logger.exception("Could not retrieve memories.")
        return []


def search_memories(query, limit=None):
    """Search memories using case-insensitive text matching."""
    if not isinstance(query, str) or not query.strip():
        return []

    query_normalized = normalize_text(query)

    if not query_normalized:
        return []

    results = []

    for memory in get_all_memories():
        content = str(memory.get("content", ""))
        category = str(memory.get("category", ""))

        searchable = normalize_text(content + " " + category)

        if query_normalized in searchable:
            results.append(memory)

    if limit is not None:
        results = results[:max(0, int(limit))]

    return results


def find_duplicate_memory(content):
    """Find an existing memory that is very similar."""
    normalized = normalize_text(content)

    if not normalized:
        return None

    for memory in get_all_memories():
        existing = memory.get("content", "")
        similarity = calculate_similarity(normalized, existing)

        if similarity >= SIMILARITY_THRESHOLD:
            return {
                "memory": memory,
                "similarity": round(similarity, 3),
            }

    return None


def save_memory(content, category="general"):
    """Validate and save a new memory."""
    valid, content = validate_memory_content(content)

    if not valid:
        return {
            "success": False,
            "message": content,
        }

    valid, category = validate_category(category)

    if not valid:
        return {
            "success": False,
            "message": category,
        }

    duplicate = find_duplicate_memory(content)

    if duplicate:
        return {
            "success": False,
            "duplicate": True,
            "message": "A similar memory already exists.",
            "existing_memory": duplicate["memory"],
            "similarity": duplicate["similarity"],
        }

    try:
        memory_id = db.create_memory(
            content=content,
            category=category,
        )

        return {
            "success": True,
            "message": "Memory saved successfully.",
            "memory_id": memory_id,
            "content": content,
            "category": category,
        }

    except Exception as error:
        logger.exception("Failed to save memory.")

        return {
            "success": False,
            "message": str(error),
        }


def update_memory(memory_id, content=None, category=None):
    """Update an existing memory."""
    try:
        memory_id = int(memory_id)
        existing = db.get_memory(memory_id)

        if not existing:
            return {
                "success": False,
                "message": "Memory not found.",
            }

        updated_content = existing.get("content", "")
        updated_category = existing.get("category", "general")

        if content is not None:
            valid, content = validate_memory_content(content)

            if not valid:
                return {
                    "success": False,
                    "message": content,
                }

            updated_content = content

        if category is not None:
            valid, category = validate_category(category)

            if not valid:
                return {
                    "success": False,
                    "message": category,
                }

            updated_category = category

        result = db.update_memory(
            memory_id,
            content=updated_content,
            category=updated_category,
        )

        if not result:
            return {
                "success": False,
                "message": "Could not update memory.",
            }

        return {
            "success": True,
            "message": "Memory updated successfully.",
            "memory": db.get_memory(memory_id),
        }

    except (TypeError, ValueError):
        return {
            "success": False,
            "message": "Invalid memory ID.",
        }

    except Exception as error:
        logger.exception("Failed to update memory.")

        return {
            "success": False,
            "message": str(error),
        }


def request_memory_deletion(memory_ids):
    """Create a pending memory deletion confirmation."""
    if not isinstance(memory_ids, (list, tuple, set)):
        memory_ids = [memory_ids]

    try:
        ids = list(dict.fromkeys(int(item) for item in memory_ids))
    except (TypeError, ValueError):
        return {
            "success": False,
            "message": "Invalid memory ID.",
        }

    if not ids:
        return {
            "success": False,
            "message": "No memory IDs provided.",
        }

    existing_ids = []

    for memory_id in ids:
        if db.get_memory(memory_id):
            existing_ids.append(memory_id)

    if not existing_ids:
        return {
            "success": False,
            "message": "No matching memories found.",
        }

    action_type = (
        "delete_one" if len(existing_ids) == 1 else "delete_multiple"
    )

    try:
        action_id = db.create_pending_memory_action(
            action_type=action_type,
            memory_ids=existing_ids,
        )

        return {
            "success": True,
            "confirmation_required": True,
            "action_id": action_id,
            "memory_ids": existing_ids,
            "message": "Please confirm memory deletion.",
        }

    except Exception as error:
        logger.exception("Could not create memory deletion request.")

        return {
            "success": False,
            "message": str(error),
        }


def confirm_memory_deletion(action_id, confirmed=False):
    """Confirm or cancel a pending memory deletion."""
    try:
        action = db.get_pending_memory_action(action_id)

        if not action:
            return {
                "success": False,
                "message": "Pending deletion request not found.",
            }

        if not confirmed:
            db.delete_pending_memory_action(action_id)

            return {
                "success": True,
                "deleted": False,
                "message": "Memory deletion cancelled.",
            }

        action_type = action.get("action_type")
        memory_ids = action.get("memory_ids", [])

        if not isinstance(memory_ids, list):
            memory_ids = [memory_ids]

        if action_type == "delete_one":
            if memory_ids:
                db.delete_memory(int(memory_ids[0]))

        elif action_type == "delete_multiple":
            db.delete_memories(memory_ids)

        else:
            return {
                "success": False,
                "message": "Invalid memory deletion action.",
            }

        db.delete_pending_memory_action(action_id)

        return {
            "success": True,
            "deleted": True,
            "deleted_count": len(memory_ids),
            "message": "Memory deletion completed.",
        }

    except Exception as error:
        logger.exception("Memory deletion confirmation failed.")

        return {
            "success": False,
            "message": str(error),
        }


def delete_memory(memory_id):
    """Request deletion of one memory."""
    return request_memory_deletion(memory_id)


def delete_multiple_memories(memory_ids):
    """Request deletion of multiple memories."""
    return request_memory_deletion(memory_ids)


def get_relevant_memories(message, limit=None):
    """Find memories relevant to a user's current message."""
    if not isinstance(message, str) or not message.strip():
        return []

    limit = MAX_MEMORY_RESULTS if limit is None else max(0, int(limit))

    if limit == 0:
        return []

    words = set(normalize_text(message).split())

    if not words:
        return []

    scored_memories = []

    for memory in get_all_memories():
        content = memory.get("content", "")
        memory_words = set(normalize_text(content).split())

        if not memory_words:
            continue

        overlap = len(words.intersection(memory_words))
        score = overlap / max(len(words), 1)

        if score > 0:
            scored_memories.append((score, memory))

    scored_memories.sort(
        key=lambda item: item[0],
        reverse=True,
    )

    return [
        memory
        for score, memory in scored_memories[:limit]
    ]


def process_memory_command(message):
    """Recognize simple save/show/search memory commands."""
    if not isinstance(message, str):
        return None

    text = message.strip()

    if not text:
        return None

    normalized = text.lower()

    save_prefixes = (
        "remember that ",
        "remember ",
        "save this: ",
        "save that ",
        "save ",
    )

    for prefix in save_prefixes:
        if normalized.startswith(prefix):
            content = text[len(prefix):].strip()

            if content:
                return save_memory(content)

    if normalized in (
        "show memories",
        "show my memories",
        "list memories",
        "what do you remember about me",
        "what do you know about me",
    ):
        memories = get_all_memories()

        return {
            "success": True,
            "command": "show_memories",
            "memories": memories,
            "count": len(memories),
            "message": "Here are your saved memories.",
        }

    search_prefixes = (
        "search memories for ",
        "search memory for ",
        "find memory about ",
        "find memories about ",
    )

    for prefix in search_prefixes:
        if normalized.startswith(prefix):
            query = text[len(prefix):].strip()
            results = search_memories(query)

            return {
                "success": True,
                "command": "search_memories",
                "memories": results,
                "count": len(results),
                "message": "Memory search completed.",
            }

    return None


logger.info("NOVA Smart Memory module loaded.")
