import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from bot.config import settings


async def clear_database():
    """
    Clear all data from the database tables (except alembic_version)
    """
    # Create engine
    engine = create_async_engine(settings.database_url.replace("postgresql+asyncpg://", "postgresql://", 1))
    
    try:
        async with engine.begin() as conn:
            # Disable foreign key checks temporarily
            await conn.execute("SET session_replication_role = replica;")
            
            # Get all table names (excluding system tables and alembic_version)
            result = await conn.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename != 'alembic_version';"
            )
            tables = [row[0] for row in result.fetchall()]
            
            print(f"Found tables to clear: {tables}")
            
            # Clear each table
            for table in tables:
                await conn.execute(f"TRUNCATE TABLE {table} RESTART IDENTITY CASCADE;")
                print(f"Cleared table: {table}")
            
            # Re-enable foreign key checks
            await conn.execute("SET session_replication_role = DEFAULT;")
            
        print("Database cleared successfully!")
        
    except Exception as e:
        print(f"Error clearing database: {e}")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(clear_database())