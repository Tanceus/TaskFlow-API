from app.models.task import Task
from app.models.user import User


def test_user_email_is_unique_and_indexed():
    email = User.__table__.c.email
    assert email.unique is True
    assert email.index is True


def test_task_owner_foreign_key_cascades():
    foreign_keys = list(Task.__table__.c.owner_id.foreign_keys)
    assert len(foreign_keys) == 1
    foreign_key = foreign_keys[0]
    assert foreign_key.column.table.name == "users"
    assert foreign_key.ondelete == "CASCADE"


def test_task_indexes_cover_owner_filters_and_sorting():
    names = {index.name for index in Task.__table__.indexes}
    assert "ix_tasks_owner_id" in names
    assert "ix_tasks_owner_id_status" in names
    assert "ix_tasks_owner_id_created_at" in names
