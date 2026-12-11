from typing import Literal
from pydantic import BaseModel, Field, field_validator


class Login(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=12, max_length=128)

    @field_validator('email')
    @classmethod
    def email_format(cls, value):
        value = value.strip().lower()
        if value.count('@') != 1 or '.' not in value.split('@')[-1] or any(c.isspace() for c in value):
            raise ValueError('Enter a valid email address.')
        return value


class Register(Login):
    name: str = Field(min_length=1, max_length=80)


class QuestionRequest(BaseModel):
    database_id: str | None = None
    question: str = Field(min_length=3, max_length=2000)


class SQLRequest(BaseModel):
    database_id: str | None = None
    sql: str = Field(min_length=1, max_length=20000)


class ExecuteRequest(SQLRequest):
    approved: Literal[True]
    query_id: str | None = None


class FeedbackRequest(BaseModel):
    feedback: str = Field(max_length=500)
