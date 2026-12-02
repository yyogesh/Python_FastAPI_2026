"""Seed the shop with sample categories and products.

Uses only the Catalog service functions, so every business rule still applies.
Safe to run more than once: existing categories are reused, existing products are skipped.

Run:  python seed.py
"""

import asyncio

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import SessionLocal, engine
from app.modules.catalog import service
from app.modules.catalog.exceptions import ProductAlreadyExists
from app.modules.catalog.schemas import CategoryCreate, ProductCreate, ProductSearch

# (name, description, price, stock)
PRODUCTS: dict[str, list[tuple[str, str, float, int]]] = {
    "shoes": [
        ("Classic White Sneakers", "Everyday leather sneakers", 2499, 40),
        ("Trail Running Shoes", "Grippy sole for rough paths", 4599, 18),
        ("Canvas Slip-Ons", "Light canvas, no laces", 999, 0),
        ("Formal Oxford Shoes", "Polished leather, office ready", 3999, 12),
        ("Rubber Flip-Flops", "Beach and bathroom basics", 299, 120),
        ("High-Top Basketball Shoes", "Ankle support for the court", 6499, 0),
        ("Suede Chelsea Boots", "Elastic sides, pull-on fit", 5299, 7),
        ("Kids Velcro Trainers", "Easy straps for small feet", 1299, 25),
    ],
    "bags": [
        ("Laptop Backpack 15 inch", "Padded sleeve, two side pockets", 1899, 30),
        ("Leather Messenger Bag", "Full-grain leather, adjustable strap", 7499, 5),
        ("Canvas Tote Bag", "Roomy tote for daily shopping", 499, 60),
        ("Travel Duffel 40L", "Weekend trips, water resistant", 2999, 0),
        ("Mini Crossbody Bag", "Phone, keys and cards", 1199, 22),
        ("Hard Shell Cabin Trolley", "Four wheels, fits overhead bins", 8999, 9),
        ("Gym Drawstring Bag", "Lightweight sack for gym kit", 349, 0),
        ("Camera Sling Bag", "Padded dividers for one body and two lenses", 2299, 11),
        ("Office Laptop Briefcase", "Slim, fits 14 inch laptops", 3499, 14),
    ],
    "watches": [
        ("Digital Sports Watch", "Stopwatch, alarm, 50m water resistant", 1499, 35),
        ("Classic Analog Steel Watch", "Stainless steel strap, date window", 4999, 8),
        ("Smart Fitness Band", "Steps, heart rate and sleep tracking", 2799, 0),
        ("Leather Strap Dress Watch", "Thin case, brown leather strap", 3299, 16),
        ("Chronograph Diver Watch", "Rotating bezel, 200m water resistant", 8499, 3),
        ("Kids Cartoon Watch", "Bright colours, easy-read dial", 399, 50),
        ("Minimalist Mesh Watch", "Mesh strap, no numbers", 2199, 0),
        ("Solar Field Watch", "Charges in daylight, no battery swaps", 6999, 6),
    ],
}


async def _get_or_create_category(db: AsyncSession, name: str) -> int:
    for category in await service.list_categories(db):
        if category.name.lower() == name.lower():
            print(f"Category '{category.name}' exists (id {category.id}), reusing it")
            return category.id
    category = await service.create_category(db, CategoryCreate(name=name))
    print(f"Category '{category.name}' created (id {category.id})")
    return category.id


async def main() -> None:
    created = skipped = 0
    async with SessionLocal() as db:
        for category_name, products in PRODUCTS.items():
            category_id = await _get_or_create_category(db, category_name)
            for name, description, price, stock in products:
                data = ProductCreate(
                    name=name,
                    description=description,
                    price=price,
                    stock=stock,
                    category_id=category_id,
                )
                try:
                    await service.create_product(db, data)
                    created += 1
                    print(f"  + {name}")
                except ProductAlreadyExists:
                    skipped += 1
                    print(f"  = {name} (already exists, skipped)")

        total = (await service.search_products(db, ProductSearch(size=1))).total

    await engine.dispose()
    print(f"\nCreated {created}, skipped {skipped}.")
    print(f"The shop now has {total} products.")


if __name__ == "__main__":
    asyncio.run(main())
