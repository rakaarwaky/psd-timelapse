"""
Module: initial_seeder.py

Tujuan:
    Pengisian data awal (seeding) untuk database.

Masalah:
    Lingkungan development/testing membutuhkan data awal (Admin, sample users) agar aplikasi dapat langsung dijalankan.

Solusi:
    Implementasi InitialSeeder yang memasukkan data admin dan user contoh menggunakan transaksi atomik.
"""

import asyncio
import logging

import bcrypt
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


class InitialSeeder:
    """Seeder for initial application data."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def seed_all(self):
        """Run all seeding operations."""
        logger.info("🌱 Starting database seeding...")

        try:
            await self.seed_super_admin()
            await self.seed_sample_users()
            await self.seed_sample_accounts()
            await self.session.commit()
            logger.info("✅ All seeding completed")
        except Exception as e:
            await self.session.rollback()
            logger.error(f"❌ Seeding failed: {e}")
            raise

    async def seed_super_admin(self):
        """Seed the super admin user."""
        admin_email = "admin@aes-system.com"
        admin_password = "Admin@123!"

        result = await self.session.execute(
            text("SELECT COUNT(*) FROM users WHERE email = :email"),
            {"email": admin_email},
        )
        if result.scalar() > 0:
            logger.info("👑 Super Admin already exists")
            return

        password_hash = bcrypt.hashpw(
            admin_password.encode("utf-8"), bcrypt.gensalt()
        ).decode("utf-8")

        tax_id = "TAX-ADMIN-001"

        await self.session.execute(
            text("""
                INSERT INTO users 
                (email, full_name, password_hash, tax_id, status, created_at, updated_at)
                VALUES (:email, :full_name, :password_hash, :tax_id, 'ACTIVE', NOW(), NOW())
            """),
            {
                "email": admin_email,
                "full_name": "System Administrator",
                "password_hash": password_hash,
                "tax_id": tax_id,
            },
        )
        logger.info("👑 Super Admin user created")

    async def seed_sample_users(self):
        """Seed sample users for development."""
        sample_users = [
            {
                "email": "john.doe@example.com",
                "full_name": "John Doe",
                "password": "Password123!",
                "tax_id": "TAX-JOHN-001",
            },
            {
                "email": "jane.smith@example.com",
                "full_name": "Jane Smith",
                "password": "Password123!",
                "tax_id": "TAX-JANE-001",
            },
            {
                "email": "bob.wilson@example.com",
                "full_name": "Bob Wilson",
                "password": "Password123!",
                "tax_id": "TAX-BOB-001",
            },
        ]

        for user_data in sample_users:
            result = await self.session.execute(
                text("SELECT COUNT(*) FROM users WHERE email = :email"),
                {"email": user_data["email"]},
            )
            if result.scalar() == 0:
                password_hash = bcrypt.hashpw(
                    user_data["password"].encode("utf-8"), bcrypt.gensalt()
                ).decode("utf-8")

                await self.session.execute(
                    text("""
                        INSERT INTO users 
                        (email, full_name, password_hash, tax_id, status, created_at, updated_at)
                        VALUES (:email, :full_name, :password_hash, :tax_id, 'ACTIVE', NOW(), NOW())
                    """),
                    {
                        "email": user_data["email"],
                        "full_name": user_data["full_name"],
                        "password_hash": password_hash,
                        "tax_id": user_data["tax_id"],
                    },
                )

        logger.info(f"👤 {len(sample_users)} sample users seeded")

    async def seed_sample_accounts(self):
        """Seed sample accounts for testing."""
        import random

        result = await self.session.execute(
            text("SELECT id FROM users WHERE email != 'admin@aes-system.com'")
        )
        user_ids = [row[0] for row in result.fetchall()]

        for user_id in user_ids:
            result = await self.session.execute(
                text("SELECT COUNT(*) FROM accounts WHERE user_id = :user_id"),
                {"user_id": user_id},
            )
            if result.scalar() == 0:
                balance = round(random.uniform(1000, 100000), 2)
                await self.session.execute(
                    text("""
                        INSERT INTO accounts 
                        (user_id, balance, currency, status, created_at, updated_at)
                        VALUES (:user_id, :balance, 'IDR', 'ACTIVE', NOW(), NOW())
                    """),
                    {"user_id": user_id, "balance": balance},
                )

        logger.info(f"💰 {len(user_ids)} sample accounts seeded")


async def run_seeding():
    """Main function to run the seeder."""
    from src.infrastructure._02_persistence._01_foundations.database_manager import (
        db_manager,
    )

    logger.info("🌱 Starting database seeding...")

    async for session in db_manager.get_session():
        try:
            seeder = InitialSeeder(session)
            await seeder.seed_all()
            break
        except Exception as e:
            logger.error(f"Seeding failed: {e}")
            raise


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_seeding())
