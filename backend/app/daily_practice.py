"""Date-gated, durable daily releases. GETs reveal due questions; no running cron needed."""
from datetime import datetime, time, timedelta, timezone
import hashlib
import json
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
import sqlglot
from .models import PracticeCalendar, DailyQuestion
from .daily_catalog import DAILY_QUESTIONS
from .questions import QUESTIONS, QUESTION_BY_ID

IST = timezone(timedelta(hours=5, minutes=30))


def current_day():
    return datetime.now(timezone.utc).astimezone(IST).date()


def sql_hash(sql):
    return hashlib.sha256(sqlglot.parse_one(sql, read='mysql').sql(normalize=True).encode()).hexdigest()


def initialize_calendar(db):
    if db.get(PracticeCalendar, 1):
        return
    start = current_day()
    # Close the preceding read snapshot before acquiring the queue's write lock.
    # Concurrent first visitors then serialize on the unique calendar row.
    db.commit()
    try:
        db.add(PracticeCalendar(id=1, started_on=start))
        db.flush()
        for offset, question in enumerate(DAILY_QUESTIONS):
            db.add(DailyQuestion(id=question['id'], publish_on=start + timedelta(days=offset), content=json.dumps(question), sql_hash=sql_hash(question['solution'])))
        db.commit()
    except IntegrityError:
        db.rollback()
        if not db.get(PracticeCalendar, 1):
            raise


def released_questions(db):
    initialize_calendar(db)
    rows = db.scalars(select(DailyQuestion).where(DailyQuestion.publish_on <= current_day()).order_by(DailyQuestion.id)).all()
    return QUESTIONS + [json.loads(row.content) | {'published_on': row.publish_on.isoformat()} for row in rows]


def released_question(db, question_id):
    if question_id in QUESTION_BY_ID:
        return QUESTION_BY_ID[question_id]
    initialize_calendar(db)
    row = db.get(DailyQuestion, question_id)
    if not row or row.publish_on > current_day():
        raise ValueError('Question not found.')
    return json.loads(row.content) | {'published_on': row.publish_on.isoformat()}


def daily_status(db):
    initialize_calendar(db)
    today = current_day()
    current = db.scalar(select(DailyQuestion).where(DailyQuestion.publish_on == today))
    upcoming = db.scalar(select(DailyQuestion).where(DailyQuestion.publish_on > today).order_by(DailyQuestion.publish_on).limit(1))
    question = json.loads(current.content) if current else None
    return {'date': today.isoformat(), 'timezone': 'Asia/Kolkata', 'question': {k: question[k] for k in ('id', 'title', 'difficulty', 'topics')} if question else None, 'next_release_at': datetime.combine(upcoming.publish_on, time.min, IST).isoformat() if upcoming else None}


def append_question(db, question):
    """Administrator-only local import. Never accepts question content from browser submissions."""
    from .practice import grade
    required = {'title', 'description', 'difficulty', 'topics', 'solution', 'hint', 'explanation', 'ordered'}
    if not isinstance(question, dict) or not required <= question.keys():
        raise ValueError('Question requires title, description, difficulty, topics, solution, hint, explanation and ordered.')
    if question['difficulty'] not in ('Easy', 'Medium', 'Hard') or type(question['ordered']) is not bool:
        raise ValueError('Invalid difficulty or ordered flag.')
    if not isinstance(question['topics'], list) or not question['topics'] or any(not isinstance(t, str) or not t.strip() or len(t) > 50 for t in question['topics']):
        raise ValueError('Supply nonempty topic names of at most 50 characters.')
    for field in required - {'topics', 'ordered'}:
        if not isinstance(question[field], str) or not question[field].strip() or len(question[field]) > (150 if field == 'title' else 10000):
            raise ValueError('Invalid question text: ' + field)
    if grade(question, question['solution'])['status'] != 'Accepted':
        raise ValueError('Reference SQL must pass all four sandbox datasets.')
    initialize_calendar(db)
    digest = sql_hash(question['solution'])
    if digest in {sql_hash(q['solution']) for q in QUESTIONS} or db.scalar(select(DailyQuestion.id).where(DailyQuestion.sql_hash == digest)):
        raise ValueError('This reference query is already in the question bank.')
    if question['title'].casefold() in {q['title'].casefold() for q in QUESTIONS} | {json.loads(s)['title'].casefold() for s in db.scalars(select(DailyQuestion.content))}:
        raise ValueError('This question title is already in the bank.')
    last = db.scalar(select(DailyQuestion).order_by(DailyQuestion.publish_on.desc()).limit(1))
    release = max(last.publish_on + timedelta(days=1), current_day() + timedelta(days=1))
    identifier = db.scalar(select(func.max(DailyQuestion.id))) + 1
    # The lesson catalog owns 10,000–999,999. Daily imports have their own
    # namespace so future content additions cannot overwrite saved progress.
    if 10000 <= identifier < 1000000:
        identifier = 1000000
    question = {key: question[key] for key in required} | {'id': identifier}
    db.add(DailyQuestion(id=question['id'], publish_on=release, content=json.dumps(question), sql_hash=digest))
    db.commit()
    return {'id': question['id'], 'publish_on': release.isoformat()}
