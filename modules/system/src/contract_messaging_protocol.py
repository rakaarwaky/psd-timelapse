"""
Module: messaging_protocol.py

Purpose:
    Internal facade for imports from Core/Taxonomy to Messaging module.

Problem:
    Avoid circular dependency and keep messaging module isolated from unnecessary Core implementation details.

Solution:
    Provides a single point for data contracts and interfaces required by the messaging system.
"""
# Import Taxonomy elements needed by Messaging module here

__all__ = []
