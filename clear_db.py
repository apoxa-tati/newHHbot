import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from bot.config import settings


async def clear_database():
    """
    Clear all data from the database tables (except alembic_version)
    """
    # Create engine
    # If the URL already contains asyncpg, use it as-is; otherwise, ensure it uses asyncpg
    db_url = settings.database_url
    if "postgresql+asyncpg://" not in db_url:
        db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

    # Remove unsupported parameters for asyncpg
    if "sslmode=" in db_url:
        # Remove sslmode parameter
        import re
        db_url = re.sub(r'(\?|&)sslmode=[^&]*', '', db_url)
        db_url = re.sub(r'(\?|&)channel_binding=[^&]*', '', db_url)
        # Ensure proper URL formatting after parameter removal
        db_url = db_url.replace('?&', '?')

    engine = create_async_engine(db_url)

    try:
        async with engine.begin() as conn:
            # Define the order of table clearing to handle foreign key constraints properly
            # Start with tables that have foreign keys to other tables, then move to parent tables
            ordered_tables = [
                'user_search_results',  # This table likely has foreign keys to search_queries
                'search_queries',       # This table might have foreign keys to users
                'vacancies',            # This table might have foreign keys to users
                'users'                 # Users is likely a parent table with no incoming foreign keys
            ]

            # Get all table names to check for any missing tables
            result = await conn.execute(
                text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename != 'alembic_version';")
            )
            all_tables = [row[0] for row in result.fetchall()]

            print(f"Found tables in database: {all_tables}")

            # Remove any tables from ordered_tables that don't exist in the database
            existing_ordered_tables = [table for table in ordered_tables if table in all_tables]
            # Add any tables not in the ordered list at the end
            remaining_tables = [table for table in all_tables if table not in ordered_tables]
            processing_order = existing_ordered_tables + remaining_tables

            print(f"Processing tables in order: {processing_order}")

            # Clear each table using DELETE (since TRUNCATE may require special permissions)
            # Process in the correct order to avoid foreign key constraint errors
            for table in processing_order:
                await conn.execute(text(f"DELETE FROM {table};"))
                print(f"Cleared table: {table}")

        print("Database cleared successfully!")

    except Exception as e:
        print(f"Error clearing database: {e}")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(clear_database())