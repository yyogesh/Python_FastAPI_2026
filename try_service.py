"""Throwaway script: call the catalog service directly, no FastAPI, no HTTP."""

import asyncio

from app.core.database import SessionLocal, engine
from app.core.exceptions import DomainError
from app.modules.catalog import service


async def main() -> None:
    async with SessionLocal() as db:
        categories = await service.list_categories(db)
        print("Categories:")
        for category in categories:
            print(f"  {category}")

        try:
            await service.get_product(db, 999)
        except DomainError as exc:
            print(f"{type(exc).__name__}: {exc.message}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
