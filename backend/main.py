from fastapi import FastAPI, Depends, HTTPException, status, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, selectinload
from sqlalchemy import and_
from typing import List, Optional
from datetime import datetime, timedelta, timezone
import csv
import io
import asyncio
from fastapi.responses import StreamingResponse

def get_utc_now_naive():
    return datetime.utcnow()

def to_naive(dt):
    if dt is None:
        return None
    if dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt

from database import engine, Base, get_db
import models
import schemas
from auth import (
    verify_password, get_password_hash, create_access_token,
    get_current_user, get_current_user_optional
)
from websocket_manager import manager

Base.metadata.create_all(bind=engine)

app = FastAPI(title="在线投票系统", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/register", response_model=schemas.Token)
def register(user_create: schemas.UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(models.User).filter(
        models.User.username == user_create.username
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )
    
    hashed_password = get_password_hash(user_create.password)
    user = models.User(username=user_create.username, password=hashed_password)
    db.add(user)
    db.commit()
    db.refresh(user)
    
    access_token = create_access_token(data={"sub": str(user.id)})
    return schemas.Token(
        access_token=access_token,
        user=schemas.UserResponse.from_orm(user)
    )


@app.post("/api/login", response_model=schemas.Token)
def login(user_create: schemas.UserCreate, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(
        models.User.username == user_create.username
    ).first()
    if not user or not verify_password(user_create.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    access_token = create_access_token(data={"sub": str(user.id)})
    return schemas.Token(
        access_token=access_token,
        user=schemas.UserResponse.from_orm(user)
    )


@app.post("/api/polls", response_model=schemas.PollResponse)
def create_poll(
    poll_create: schemas.PollCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    if to_naive(poll_create.deadline) <= get_utc_now_naive():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Deadline must be in the future"
        )
    
    poll = models.Poll(
        title=poll_create.title,
        description=poll_create.description,
        is_anonymous=poll_create.is_anonymous,
        creator_id=current_user.id,
        deadline=to_naive(poll_create.deadline)
    )
    db.add(poll)
    db.flush()
    
    for option_data in poll_create.options:
        option = models.PollOption(poll_id=poll.id, text=option_data.text)
        db.add(option)
    
    db.commit()
    
    poll = db.query(models.Poll).options(
        selectinload(models.Poll.options).selectinload(models.PollOption.votes).selectinload(models.Vote.user),
        selectinload(models.Poll.creator)
    ).filter(models.Poll.id == poll.id).first()
    
    return build_poll_response(poll, current_user.id, db)


@app.get("/api/polls", response_model=List[schemas.PollListResponse])
def list_polls(
    db: Session = Depends(get_db),
    current_user: Optional[models.User] = Depends(get_current_user_optional)
):
    now = get_utc_now_naive()
    polls = db.query(models.Poll).order_by(models.Poll.created_at.desc()).all()
    
    result = []
    for poll in polls:
        poll.is_active = to_naive(poll.deadline) > now
        total_votes = sum(opt.votes_count for opt in poll.options)
        
        response_data = {
            "id": poll.id,
            "title": poll.title,
            "is_anonymous": poll.is_anonymous,
            "deadline": poll.deadline,
            "created_at": poll.created_at,
            "is_active": poll.is_active,
            "total_votes": total_votes
        }
        
        if poll.creator:
            response_data["creator"] = {
                "id": poll.creator.id,
                "username": poll.creator.username
            }
        else:
            response_data["creator"] = None
        
        result.append(schemas.PollListResponse(**response_data))
    
    db.commit()
    return result


def build_poll_response(poll: models.Poll, current_user_id: Optional[int], db: Session) -> schemas.PollResponse:
    now = get_utc_now_naive()
    poll.is_active = to_naive(poll.deadline) > now
    total_votes = sum(opt.votes_count for opt in poll.options)
    
    options_data = []
    for option in poll.options:
        percentage = (option.votes_count / total_votes * 100) if total_votes > 0 else 0
        option_dict = {
            "id": option.id,
            "text": option.text,
            "votes_count": option.votes_count,
            "percentage": round(percentage, 1)
        }
        
        if current_user_id and poll.creator_id == current_user_id and not poll.is_anonymous:
            voters = []
            for vote in option.votes:
                if vote.user:
                    voters.append({
                        "user_id": vote.user.id,
                        "username": vote.user.username,
                        "voted_at": vote.voted_at
                    })
            option_dict["voters"] = voters
        
        options_data.append(option_dict)
    
    has_voted = False
    if current_user_id:
        existing_vote = db.query(models.Vote).filter(
            and_(models.Vote.poll_id == poll.id, models.Vote.user_id == current_user_id)
        ).first()
        has_voted = existing_vote is not None
    
    is_creator = False
    if current_user_id and poll.creator_id:
        is_creator = int(current_user_id) == int(poll.creator_id)
    
    response_data = {
        "id": poll.id,
        "title": poll.title,
        "description": poll.description,
        "is_anonymous": poll.is_anonymous,
        "deadline": poll.deadline,
        "created_at": poll.created_at,
        "is_active": poll.is_active,
        "options": options_data,
        "total_votes": total_votes,
        "has_voted": has_voted,
        "is_creator": is_creator
    }
    
    if poll.creator:
        response_data["creator"] = {
            "id": poll.creator.id,
            "username": poll.creator.username
        }
    else:
        response_data["creator"] = None
    
    return schemas.PollResponse(**response_data)


@app.get("/api/polls/{poll_id}", response_model=schemas.PollResponse)
def get_poll(
    poll_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[models.User] = Depends(get_current_user_optional)
):
    poll = db.query(models.Poll).options(
        selectinload(models.Poll.options).selectinload(models.PollOption.votes).selectinload(models.Vote.user),
        selectinload(models.Poll.creator)
    ).filter(models.Poll.id == poll_id).first()
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    
    user_id = current_user.id if current_user else None
    return build_poll_response(poll, user_id, db)


@app.post("/api/polls/{poll_id}/vote", response_model=schemas.PollResponse)
async def vote_endpoint(
    poll_id: int,
    vote_data: schemas.VoteCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    poll = db.query(models.Poll).filter(models.Poll.id == poll_id).first()
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    
    if get_utc_now_naive() > to_naive(poll.deadline):
        poll.is_active = False
        db.commit()
        raise HTTPException(status_code=400, detail="Poll has expired")
    
    option = db.query(models.PollOption).filter(
        and_(models.PollOption.id == vote_data.option_id, models.PollOption.poll_id == poll_id)
    ).first()
    if not option:
        raise HTTPException(status_code=400, detail="Invalid option")
    
    existing_vote = db.query(models.Vote).filter(
        and_(models.Vote.poll_id == poll_id, models.Vote.user_id == current_user.id)
    ).first()
    if existing_vote:
        raise HTTPException(status_code=400, detail="You have already voted in this poll")
    
    db.execute(
        models.PollOption.__table__.update().
        where(models.PollOption.id == option.id).
        values(votes_count=models.PollOption.votes_count + 1)
    )
    db.flush()
    
    vote = models.Vote(
        poll_id=poll_id,
        option_id=option.id,
        user_id=current_user.id
    )
    db.add(vote)
    db.commit()
    
    poll = db.query(models.Poll).options(
        selectinload(models.Poll.options).selectinload(models.PollOption.votes).selectinload(models.Vote.user),
        selectinload(models.Poll.creator)
    ).filter(models.Poll.id == poll_id).first()
    
    response = build_poll_response(poll, current_user.id, db)
    
    await manager.broadcast(poll_id, {
        "type": "vote_update",
        "poll_id": poll_id,
        "options": [
            {"id": opt.id, "votes_count": opt.votes_count}
            for opt in poll.options
        ],
        "total_votes": response.total_votes
    })
    
    return response


@app.get("/api/polls/{poll_id}/details")
def get_poll_details(
    poll_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    poll = db.query(models.Poll).filter(models.Poll.id == poll_id).first()
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    
    if poll.creator_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the creator can view detailed results")
    
    total_votes = sum(opt.votes_count for opt in poll.options)
    
    options_detail = []
    for option in poll.options:
        percentage = (option.votes_count / total_votes * 100) if total_votes > 0 else 0
        
        voters = []
        if not poll.is_anonymous:
            for vote in option.votes:
                if vote.user:
                    voters.append({
                        "user_id": vote.user.id,
                        "username": vote.user.username,
                        "voted_at": vote.voted_at
                    })
        
        options_detail.append({
            "id": option.id,
            "text": option.text,
            "votes_count": option.votes_count,
            "percentage": round(percentage, 1),
            "voters": voters
        })
    
    return {
        "poll": {
            "id": poll.id,
            "title": poll.title,
            "deadline": poll.deadline,
            "total_votes": total_votes
        },
        "options": options_detail
    }


@app.get("/api/polls/{poll_id}/export")
def export_poll(
    poll_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user)
):
    poll = db.query(models.Poll).filter(models.Poll.id == poll_id).first()
    if not poll:
        raise HTTPException(status_code=404, detail="Poll not found")
    
    if poll.creator_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the creator can export data")
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    writer.writerow(["投票标题", poll.title])
    writer.writerow(["创建时间", poll.created_at.strftime("%Y-%m-%d %H:%M:%S")])
    writer.writerow(["截止时间", poll.deadline.strftime("%Y-%m-%d %H:%M:%S")])
    writer.writerow([])
    
    writer.writerow(["选项", "票数", "百分比"])
    total_votes = sum(opt.votes_count for opt in poll.options)
    for option in poll.options:
        percentage = (option.votes_count / total_votes * 100) if total_votes > 0 else 0
        writer.writerow([option.text, option.votes_count, f"{percentage:.1f}%"])
    
    if not poll.is_anonymous:
        writer.writerow([])
        writer.writerow(["用户名", "选项", "投票时间"])
        for vote in poll.votes:
            if vote.user and vote.option:
                writer.writerow([
                    vote.user.username,
                    vote.option.text,
                    vote.voted_at.strftime("%Y-%m-%d %H:%M:%S")
                ])
    
    output.seek(0)
    return StreamingResponse(
        io.StringIO(output.getvalue()),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=poll_{poll_id}.csv"}
    )


@app.websocket("/ws/polls/{poll_id}")
async def websocket_endpoint(websocket: WebSocket, poll_id: int):
    await manager.connect(poll_id, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            pass
    except WebSocketDisconnect:
        manager.disconnect(poll_id, websocket)


@app.get("/")
def read_root():
    return {"message": "在线投票系统 API", "version": "1.0.0"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
