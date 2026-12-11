"""Account-scoped notes; teaching content remains in the frontend course catalog."""
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Path
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .auth import current_user
from .db import get_db
from .models import StudyNote, now

router = APIRouter(prefix='/api/study/notes', tags=['study'])
Chapter = Annotated[str, Path(pattern=r'^[a-z][a-z0-9-]{0,79}$')]


class NoteUpdate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    notes: str = Field(max_length=20000)
    doubts: str = Field(max_length=10000)
    revision: int = Field(ge=0, le=2147483646)


def present(note):
    if note is None:
        return {'notes': '', 'doubts': '', 'revision': 0, 'updated_at': None}
    return {'notes': note.notes, 'doubts': note.doubts, 'revision': note.revision,
            'updated_at': note.updated_at.isoformat() + 'Z'}


@router.get('/{chapter_id}')
def read_note(chapter_id: Chapter, user=Depends(current_user), db: Session = Depends(get_db)):
    return present(db.get(StudyNote, (user.id, chapter_id)))


@router.post('/{chapter_id}')
def save_note(chapter_id: Chapter, body: NoteUpdate, user=Depends(current_user), db: Session = Depends(get_db)):
    # Compare-and-swap prevents an older tab overwriting a newer saved version.
    if body.revision == 0:
        note = StudyNote(user_id=user.id, chapter_id=chapter_id, notes=body.notes,
                         doubts=body.doubts, revision=1, updated_at=now())
        db.add(note)
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(409, 'Saved notes changed in another tab. Keep your draft and reload the saved version before merging.')
    else:
        result = db.execute(update(StudyNote).where(
            StudyNote.user_id == user.id, StudyNote.chapter_id == chapter_id,
            StudyNote.revision == body.revision).values(
                notes=body.notes, doubts=body.doubts,
                revision=body.revision + 1, updated_at=now()))
        if result.rowcount != 1:
            db.rollback()
            raise HTTPException(409, 'Saved notes changed in another tab. Keep your draft and reload the saved version before merging.')
        db.commit()
    return present(db.scalar(select(StudyNote).where(StudyNote.user_id == user.id, StudyNote.chapter_id == chapter_id).execution_options(populate_existing=True)))
