"""
Tujuan:
    Provide unit tests for Advanced Taxonomy Entities (Animator, Identity).
Masalah:
    Advanced entities have modular behaviors and complex metadata that must remain consistent.
Solusi:
    Implement comprehensive tests for AnimatorEntity and PersistentIdentity.
"""

from datetime import datetime
from uuid import uuid4

from src.bootstrap._03_testing.test_domain_bridge import (
    AnimatorEntity,
    IdentityMetadata,
    IdentityStatus,
    LayerAnimState,
    PersistentIdentity,
    Rect2D as Rect,
    Uuid,
    WorldId,
)


class TestPersistentIdentity:
    def test_identity_creation(self):
        now = datetime.now()
        meta = IdentityMetadata(created_at=now, updated_at=now, version=1)
        ident = PersistentIdentity(
            uuid=Uuid(uuid4()),
            name="Test Object",
            category="asset",
            status=IdentityStatus.ACTIVE,
            metadata=meta,
        )
        assert ident.name == "Test Object"
        assert ident.status == IdentityStatus.ACTIVE

    def test_serialization_cycle(self):
        now = datetime.now()
        meta = IdentityMetadata(created_at=now, updated_at=now, version=1)
        ident = PersistentIdentity(
            uuid=Uuid(uuid4()),
            name="Cycle Test",
            category="actor",
            status=IdentityStatus.ARCHIVED,
            metadata=meta,
        )
        data = ident.to_dict()
        assert data["name"] == "Cycle Test"

        new_ident = PersistentIdentity.from_dict(data)
        assert new_ident.uuid == ident.uuid
        assert new_ident.status == IdentityStatus.ARCHIVED


class TestLayerAnimState:
    def test_normalization(self):
        # Test caster from raw dict
        state = LayerAnimState(
            opacity=1.5,  # Should be clamped to 1.0
            position={"x": 10, "y": 20},
            bounds=[0, 0, 100, 100],
        )
        assert state.opacity == 1.0
        assert state.position.x == 10
        assert isinstance(state.bounds, Rect)

    def test_serialization(self):
        state = LayerAnimState(reveal_progress=0.5)
        data = state.to_dict()
        assert data["reveal"]["value"] == 0.5

        new_state = LayerAnimState.from_dict(data)
        assert new_state.reveal_progress == 0.5


class TestAnimatorEntity:
    def test_animator_properties(self):
        animator = AnimatorEntity(world_id=WorldId("w1"), animator_id=Uuid(uuid4()))
        assert not animator.is_playing
        assert animator.current_frame == 0
        assert animator.playback_speed == 1.0

    def test_playback_controls(self):
        animator = AnimatorEntity(world_id=WorldId("w1"), total_frames=100)
        animator.calculate_play()
        assert animator.is_playing

        animator.calculate_pause()
        assert not animator.is_playing

        animator.calculate_seek_to_frame(50)
        assert animator.current_frame == 50

        animator.calculate_stop()
        assert not animator.is_playing
        assert animator.current_frame == 0

    def test_layer_state_management(self):
        animator = AnimatorEntity(world_id=WorldId("w1"))
        state = LayerAnimState(visible=False)
        animator.calculate_register_layer_state("layer1", state)

        assert animator.get_layer_state("layer1").visible is False
        assert animator.registry_size == 1

        animator.calculate_remove_layer_state("layer1")
        assert animator.registry_size == 0

    def test_serialization_cycle(self):
        animator = AnimatorEntity(world_id=WorldId("w-cycle"), total_frames=100)
        data = animator.to_dict()
        assert data["total"] == 100

        new_animator = AnimatorEntity.from_dict(data)
        assert new_animator.world_id == WorldId("w-cycle")
        assert new_animator.total_frames == 100
