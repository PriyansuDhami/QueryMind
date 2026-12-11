import json
import logging
from typing import Literal
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from .auth import current_user
from .db import get_db
from .models import Connection, Conversation, Message, Audit
from .connections import resolve, default_access, public_access, create_sqlite, OPERATIONS
from .schema import inspect_schema
from .operations import prepare, approve_and_execute, redact_error
from .conversations import ChatRequest, respond, owned_conversation, message_json, execution_plan
from .sql import UnsafeSQL

router = APIRouter(prefix='/api')
log = logging.getLogger('querymind.assistant')


class NewWorkspace(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class ConnectionUpdate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    permissions: list[str] | None = None


class PreviewRequest(BaseModel):
    sql: str = Field(min_length=1, max_length=20000)
    database_id: str | None = None
    question: str = Field(default='SQL workspace query', max_length=2000)


class ApprovalRequest(BaseModel):
    approval_token: str = Field(min_length=20, max_length=200)
    approved: Literal[True]
    confirmation: str = Field(default='', max_length=180)


class Documentation(BaseModel):
    title: str = Field(min_length=1, max_length=150)
    content: str = Field(min_length=1, max_length=8000)


@router.post('/connections/{database_id}/documentation', status_code=201)
def save_documentation(database_id: str, body: Documentation, user=Depends(current_user), db: Session = Depends(get_db)):
    from .rag import save_document
    access = resolve(db, user.id, database_id)
    metadata = inspect_schema(access)
    try:
        document_id = save_document(user.id, access.id, metadata['fingerprint'], body.title, body.content)
    except Exception:
        log.exception('Scoped documentation indexing failed')
        raise HTTPException(503, 'Documentation could not be indexed. Check Ollama embeddings and Qdrant.')
    db.add(Audit(user_id=user.id, action='documentation.saved', resource_id=document_id))
    db.commit()
    return {'id': document_id, 'schema_hash': metadata['fingerprint'], 'message': 'Documentation saved for this user, database and schema version. Live schema and permissions remain authoritative.'}


@router.get('/connections')
def list_connections(user=Depends(current_user), db: Session = Depends(get_db)):
    accesses = [public_access(default_access())]
    for record in db.scalars(select(Connection).where(Connection.owner_id == user.id).order_by(Connection.created_at)):
        accesses.append(public_access(resolve(db, user.id, record.id)))
    return accesses


@router.post('/connections', status_code=201)
def new_connection(body: NewWorkspace, user=Depends(current_user), db: Session = Depends(get_db)):
    record = create_sqlite(db, user.id, body.name.strip())
    db.add(Audit(user_id=user.id, action='connection.created', resource_id=record.id))
    db.commit()
    return public_access(resolve(db, user.id, record.id))


@router.patch('/connections/{database_id}')
def change_connection(database_id: str, body: ConnectionUpdate, user=Depends(current_user), db: Session = Depends(get_db)):
    access = resolve(db, user.id, database_id)
    record = db.get(Connection, database_id)
    if not record or record.owner_id != user.id:
        raise HTTPException(403, 'The shared connection is administrator-managed.')
    if body.permissions is not None:
        permissions = set(body.permissions)
        if not permissions or not permissions <= OPERATIONS:
            raise HTTPException(422, 'Choose valid SQL permissions.')
        if not access.managed and not permissions <= access.permissions:
            raise HTTPException(403, 'An administrator must provision additional external database privileges.')
        record.permissions = json.dumps(sorted(permissions))
    record.name = body.name.strip()
    db.add(Audit(user_id=user.id, action='connection.permissions_updated', resource_id=record.id))
    db.commit()
    return public_access(resolve(db, user.id, database_id))


@router.post('/connections/{database_id}/test')
def test_connection(database_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    access = resolve(db, user.id, database_id)
    try:
        metadata = inspect_schema(access)
        return {'connected': True, 'database_id': access.id, 'tables': len(metadata['tables']), 'dialect': access.dialect}
    except Exception as exc:
        raise HTTPException(503, 'Connection test failed: ' + redact_error(exc, access))


@router.post('/operations/preview')
def preview_operation(body: PreviewRequest, user=Depends(current_user), db: Session = Depends(get_db)):
    return prepare(db, user, body.database_id, body.sql, body.question)


@router.post('/operations/execute')
def execute_operation(body: ApprovalRequest, user=Depends(current_user), db: Session = Depends(get_db)):
    return approve_and_execute(db, user, body.approval_token, body.confirmation)


@router.post('/assistant/chat')
def chat(body: ChatRequest, user=Depends(current_user), db: Session = Depends(get_db)):
    try:
        return respond(db, user, body)
    except (HTTPException, UnsafeSQL):
        raise
    except Exception:
        db.rollback()
        log.exception('Conversational model or schema service failed')
        raise HTTPException(503, 'The assistant could not complete this turn. Check Ollama, the installed models, MCP schema inspection and the selected connection. No SQL was executed.')


@router.get('/conversations')
def conversations(database_id: str | None = None, user=Depends(current_user), db: Session = Depends(get_db)):
    access = resolve(db, user.id, database_id)
    return [{'id': c.id, 'title': c.title, 'database_id': c.database_id, 'created_at': c.created_at.isoformat() + 'Z'} for c in db.scalars(select(Conversation).where(Conversation.user_id == user.id, Conversation.database_id == access.id).order_by(Conversation.created_at.desc()).limit(50))]


@router.get('/conversations/{conversation_id}')
def conversation(conversation_id: str, user=Depends(current_user), db: Session = Depends(get_db)):
    c = owned_conversation(db, user.id, conversation_id)
    return {'id': c.id, 'database_id': c.database_id, 'title': c.title, 'messages': [message_json(m) for m in db.scalars(select(Message).where(Message.conversation_id == c.id).order_by(Message.position))]}


@router.post('/assistant/plan')
def explain_plan(body: PreviewRequest, user=Depends(current_user), db: Session = Depends(get_db)):
    try:
        return execution_plan(db, user, body.database_id, body.sql)
    except (UnsafeSQL, HTTPException):
        raise
    except Exception:
        log.exception('Plan inspection failed')
        raise HTTPException(503, 'Plan inspection or explanation failed. No benchmark or successful plan is fabricated.')
