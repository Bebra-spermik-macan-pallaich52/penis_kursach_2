from app.models.journal_event import JournalEvent


def record_event(db, user, action, entity, entity_id):
    db.add(JournalEvent(actor_id=user.id, action=action, entity=entity, entity_id=entity_id))
