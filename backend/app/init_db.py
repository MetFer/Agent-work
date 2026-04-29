from __future__ import annotations

from sqlalchemy import text

from app.db import engine
from app.db import SessionLocal
from app.models.base import Base

# Ensure model modules are imported so Base.metadata is populated
from app.models import event as _event  # noqa: F401
from app.models import kb as _kb  # noqa: F401
from app.models import memory as _memory  # noqa: F401
from app.models import task as _task  # noqa: F401
from app.models import template as _template  # noqa: F401


def init_db() -> None:
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=engine)

    # Seed basic templates if empty.
    from sqlalchemy import select

    from app.models.template import TaskTemplate

    db = SessionLocal()
    try:
        existing = db.execute(select(TaskTemplate).limit(1)).scalar_one_or_none()
        if not existing:
            db.add_all(
                [
                    TaskTemplate(
                        name="技术资料精读总结",
                        description="上传/入库资料后，自动检索证据并输出精读总结+引用。",
                        template_json={
                            "title": "技术资料精读总结",
                            "goal_prefix": "你需要优先基于我的私有知识库证据回答；没有证据时再建议我补充资料。",
                        },
                    ),
                    TaskTemplate(
                        name="面试知识点整理",
                        description="将主题拆解成面试题清单、要点、反问与复盘记忆。",
                        template_json={
                            "title": "面试知识点整理",
                            "goal_prefix": "请输出：知识点大纲、常见面试题、标准回答要点、易错点、延伸阅读建议（能引用知识库则引用）。",
                        },
                    ),
                ]
            )
            db.commit()
    finally:
        db.close()
