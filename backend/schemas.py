from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class UserBase(BaseModel):
    username: str = Field(min_length=3, max_length=50)


class UserCreate(UserBase):
    password: str = Field(min_length=6, max_length=100)


class UserResponse(UserBase):
    id: int

    class Config:
        from_attributes = True


class OptionCreate(BaseModel):
    text: str = Field(min_length=1, max_length=255)


class OptionResponse(BaseModel):
    id: int
    text: str
    votes_count: int
    percentage: Optional[float] = None

    class Config:
        from_attributes = True


class PollBase(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    description: Optional[str] = None
    is_anonymous: bool = False
    deadline: datetime


class PollCreate(PollBase):
    options: List[OptionCreate] = Field(min_length=2, max_length=10)


class PollResponse(BaseModel):
    id: int
    title: str
    description: Optional[str]
    is_anonymous: bool
    creator: Optional[UserResponse]
    deadline: datetime
    created_at: datetime
    is_active: bool
    options: List[OptionResponse]
    total_votes: int = 0
    has_voted: bool = False
    is_creator: bool = False

    class Config:
        from_attributes = True


class PollListResponse(BaseModel):
    id: int
    title: str
    is_anonymous: bool
    deadline: datetime
    created_at: datetime
    is_active: bool
    creator: Optional[UserResponse]
    total_votes: int = 0

    class Config:
        from_attributes = True


class VoteCreate(BaseModel):
    option_id: int


class VoteDetailResponse(BaseModel):
    id: int
    user: Optional[UserResponse]
    option_text: str
    voted_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
