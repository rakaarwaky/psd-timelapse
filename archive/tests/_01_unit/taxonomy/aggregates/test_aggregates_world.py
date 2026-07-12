"""
Tujuan:
    Provide unit tests for World aggregate and related Taxonomy models.
Masalah:
    The World aggregate is the top-level container and must have stable identity and dimensions.
Solusi:
    Implement comprehensive tests for WorldEntityBase.
"""

from datetime import datetime
from uuid import uuid4

import pytest

from src.bootstrap._03_testing.test_domain_bridge import (
    DotsPerInch,
    IdentityStatus,
    IdentityMetadata,
    PersistentIdentity,
    Resolution,
    Uuid,
    WorldEntityBase,
)


class TestWorldAggregate:
    @pytest.fixture
    def sample_identity(self):
        now = datetime.now()
        meta = IdentityMetadata(created_at=now, updated_at=now, version=1)
        return PersistentIdentity(
            uuid=Uuid(uuid4()),
            name="Test World",
            category="world",
            status=IdentityStatus.ACTIVE,
            metadata=meta,
        )

    def test_world_properties(self, sample_identity):
        world = WorldEntityBase(
            resolution=Resolution(1920, 1080),
            identity=sample_identity,
            dpi=DotsPerInch(72),
        )
        assert world.width == 1920
        assert world.height == 1080
        assert world.dimensions == (1920, 1080)
        assert world.aspect_ratio == 1920 / 1080
        assert world.center.x == 1920 / 2
        assert world.center.y == 1080 / 2
        assert world.world_id == str(sample_identity.uuid)

    def test_update_dimensions(self, sample_identity):
        world = WorldEntityBase(
            resolution=Resolution(1920, 1080), identity=sample_identity
        )
        world.calculate_update_dimensions(1080, 1920)
        assert world.width == 1080
        assert world.height == 1920
        assert world.resolution.is_portrait

    def test_serialization_cycle(self, sample_identity):
        world = WorldEntityBase(
            resolution=Resolution(800, 600),
            identity=sample_identity,
            metadata={"env": "test"},
        )
        data = world.to_dict()
        assert data["res"]["width"] == 800
        assert data["meta"]["env"] == "test"

        new_world = WorldEntityBase.from_dict(data)
        assert new_world.world_id == world.world_id
        assert new_world.resolution.width == 800
        assert new_world.metadata["env"] == "test"
