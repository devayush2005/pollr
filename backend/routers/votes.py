from fastapi import APIRouter, Depends, HTTPException
from backend.database import get_admin_db
from backend.dependencies import get_current_user
from backend.models.schemas import VoteCreate, VoteOut, PollStats

router = APIRouter(prefix="/votes", tags=["votes"])


@router.post("", response_model=VoteOut, status_code=201)
def cast_vote(body: VoteCreate, current_user: dict = Depends(get_current_user)):
    db = get_admin_db()

    # Validate poll exists and is active
    poll = db.table("polls").select("*").eq("id", body.poll_id).single().execute().data
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    if poll["status"] != "active":
        raise HTTPException(status_code=400, detail="This poll is closed")
    if body.option_index >= len(poll["options"]):
        raise HTTPException(status_code=400, detail="Invalid option index")

    # Enforce one vote per user
    existing = (
        db.table("votes")
        .select("id")
        .eq("poll_id", body.poll_id)
        .eq("voter_id", current_user["user_id"])
        .execute()
        .data
    )
    if existing:
        raise HTTPException(status_code=409, detail="You have already voted on this poll")

    row = {
        "poll_id": body.poll_id,
        "voter_id": current_user["user_id"],
        "option_index": body.option_index,
    }
    result = db.table("votes").insert(row).execute()
    return result.data[0]


@router.get("/stats/{poll_id}", response_model=PollStats)
def poll_stats(poll_id: str, current_user: dict = Depends(get_current_user)):
    db = get_admin_db()

    poll = db.table("polls").select("*").eq("id", poll_id).single().execute().data
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")

    votes = db.table("votes").select("option_index, voter_id").eq("poll_id", poll_id).execute().data

    counts = [0] * len(poll["options"])
    user_vote = None
    for v in votes:
        idx = v["option_index"]
        if 0 <= idx < len(counts):
            counts[idx] += 1
        if v["voter_id"] == current_user["user_id"]:
            user_vote = idx

    total = sum(counts)
    pcts = [round(c / total * 100, 1) if total else 0.0 for c in counts]

    return PollStats(
        poll_id=poll_id,
        question=poll["question"],
        options=poll["options"],
        vote_counts=counts,
        total_votes=total,
        percentages=pcts,
        status=poll["status"],
        user_vote=user_vote,
    )


@router.get("/my/{poll_id}")
def my_vote(poll_id: str, current_user: dict = Depends(get_current_user)):
    db = get_admin_db()
    result = (
        db.table("votes")
        .select("option_index, voted_at")
        .eq("poll_id", poll_id)
        .eq("voter_id", current_user["user_id"])
        .execute()
        .data
    )
    if not result:
        return {"voted": False, "option_index": None}
    return {"voted": True, "option_index": result[0]["option_index"], "voted_at": result[0]["voted_at"]}
