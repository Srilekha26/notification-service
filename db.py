from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from repositories.models import Base
from config import settings
 
engine = create_async_engine(settings.database_url, echo=settings.debug)
 
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)
 
 
def get_session() -> AsyncSession:
    """Returns a new async session. Caller is responsible for closing it."""
    return AsyncSessionLocal()
 
 
async def init_db():
    """Creates all tables on startup. Fine for SQLite in a 3-hour build."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)