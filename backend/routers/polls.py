from fastapi import APIRouter, Depends, HTTPException, status
from backend.database import get_admin_db
from backend.dependencies import get_current_user, optional_user
from backend.models.schemas import PollCreate, PollOut, PollUpdate

router = APIRouter(prefix="/polls", tags=["polls"])


def _enrich(poll: dict, db) -> dict:
    """Attach vote_counts and total_votes to a raw poll row."""
    votes = (
        db.table("votes")
        .select("option_index")
        .eq("poll_id", poll["id"])
        .execute()
        .data
    )
    counts = [0] * len(poll["options"])
    for v in votes:
        idx = v["option_index"]
        if 0 <= idx < len(counts):
            counts[idx] += 1
    poll["vote_counts"] = counts
    poll["total_votes"] = sum(counts)
    return poll


@router.get("", response_model=list[PollOut])
def list_polls(
    status: str | None = None,
    current_user: dict | None = Depends(optional_user),
):
    db = get_admin_db()
    q = db.table("polls").select("*").eq("visibility", "public")
    if status:
        q = q.eq("status", status)
    polls = q.order("created_at", desc=True).execute().data
    return [_enrich(p, db) for p in polls]


@router.post("", response_model=PollOut, status_code=201)
def create_poll(body: PollCreate, current_user: dict = Depends(get_current_user)):
    db = get_admin_db()
    row = {
        "creator_id": current_user["user_id"],
        "question": body.question,
        "options": body.options,
        "visibility": body.visibility,
        "closes_at": body.closes_at.isoformat() if body.closes_at else None,
    }
    result = db.table("polls").insert(row).execute()
    poll = result.data[0]
    poll["vote_counts"] = [0] * len(poll["options"])
    poll["total_votes"] = 0
    return poll


@router.get("/{poll_id}", response_model=PollOut)
def get_poll(poll_id: str):
    db = get_admin_db()
    result = db.table("polls").select("*").eq("id", poll_id).single().execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Poll not found")
    return _enrich(result.data, db)


@router.patch("/{poll_id}", response_model=PollOut)
def update_poll(
    poll_id: str,
    body: PollUpdate,
    current_user: dict = Depends(get_current_user),
):
    db = get_admin_db()
    poll = db.table("polls").select("creator_id").eq("id", poll_id).single().execute().data
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    if poll["creator_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not your poll")

    updates = body.model_dump(exclude_none=True)
    if "closes_at" in updates and updates["closes_at"]:
        updates["closes_at"] = updates["closes_at"].isoformat()

    result = db.table("polls").update(updates).eq("id", poll_id).execute()
    return _enrich(result.data[0], db)


@router.delete("/{poll_id}", status_code=204)
def delete_poll(poll_id: str, current_user: dict = Depends(get_current_user)):
    db = get_admin_db()
    poll = db.table("polls").select("creator_id").eq("id", poll_id).single().execute().data
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    if poll["creator_id"] != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Not your poll")
    db.table("polls").delete().eq("id", poll_id).execute()
