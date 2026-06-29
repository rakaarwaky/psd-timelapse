"""
Tujuan:
    Provide unit tests for Persistence ORM models (SQLAlchemy).
Masalah:
    Database models must correctly map to the schema and maintain valid relationships.
Solusi:
    Implement tests using in-memory SQLite to verify ProjectModel and RenderJobModel.
"""

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.bootstrap._03_testing.test_domain_bridge import (
    Base,
    ProjectModel,
    RenderJobModel,
)


class TestPersistenceORM:
    @pytest.fixture
    def db_session(self):
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            yield session
        Base.metadata.drop_all(engine)

    def test_project_model_creation(self, db_session):
        project = ProjectModel(
            name="Test Project",
            psd_file_uri="s3://bucket/input.psd",
            render_config={"quality": "high"},
        )
        db_session.add(project)
        db_session.commit()

        assert project.id is not None
        assert project.status == "queued"
        assert project.render_config["quality"] == "high"

    def test_project_job_relationship(self, db_session):
        project = ProjectModel(name="Rel Test")
        db_session.add(project)
        db_session.flush()  # Get project.id

        job = RenderJobModel(project_id=project.id, status="PROCESSING")
        db_session.add(job)
        db_session.commit()

        # Test back-population
        assert len(project.jobs) == 1
        assert project.jobs[0].status == "PROCESSING"

    def test_cascade_delete(self, db_session):
        project = ProjectModel(name="Delete Test")
        db_session.add(project)
        db_session.flush()

        job = RenderJobModel(project_id=project.id)
        db_session.add(job)
        db_session.commit()

        job_id = job.id
        db_session.delete(project)
        db_session.commit()

        # Verify job is deleted (cascade)
        deleted_job = db_session.get(RenderJobModel, job_id)
        assert deleted_job is None
