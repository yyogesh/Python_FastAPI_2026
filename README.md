shopapi/
├── app/
│   ├── main.py              # creates the app, includes routers
│   ├── core/                # config, database, security, logging, errors
│   ├── modules/
│   │   ├── catalog/         # models.py, schemas.py, service.py, router.py
│   │   ├── users/
│   │   ├── basket/
│   │   ├── discount/
│   │   ├── ordering/
│   │   └── notification/
│   └── worker.py            # background jobs and outbox processor
├── migrations/              # Alembic
├── tests/
├── docker-compose.yml       # app, postgres, redis, mailpit
└── pyproject.toml


docker compose up -d
up => Create and start every service in docker-compose.yml. Already running services are left alone.
-d => Detached: run in the background and give the terminal back.

docker compose ps  
ps => List the containers with state, health and ports. Wait until both say healthy.

docker compose exec postgres psql -U shop -d shopapi -c "select version();"

docker compose exec redis redis-cli ping


fastapi dev app/main.py
dev : Development mode: auto-reload on save, listens on 127.0.0.1 only.

or 

uvicorn app.main:app --reload


The three rules FastAPI follows, in order:
1. The name appears in the path string, so it is a path parameter.
2. The type is a simple type (int, str, float, bool), so it is a query parameter. A default value makes it optional; no default makes it required.
3. The type is a Pydantic model, so it is read from the JSON body.


from pydantic import BaseModel, Field

class Product(BaseModel):
    name: str = Field(min_length=3)
    price: float = Field(gt=0)
    category: str


p = Product(name="Running shoes", price="2499", category="shoes")
p.price            # 2499.0, the string was converted to a float
p.model_dump()     # {'name': 'Running shoes', 'price': 2499.0, 'category': 'shoes'}

Product(name="ab", price=-5, category="shoes")
# ValidationError: 2 validation errors for Product
#   name: String should have at least 3 characters
#   price: Input should be greater than 0


curl.exe -i -X POST http://127.0.0.1:8000/products -H "Content-Type: application/json" --data "@product.json"


# 1. Raw SQL string, sent with a driver such as asyncpg
rows = await conn.fetch(
    "SELECT id, name, price FROM products WHERE category_id = $1 AND price < $2 ORDER BY price",
    1, 3000,
)

# 2. SQLAlchemy ORM: Python expressions, SQLAlchemy writes the SQL
stmt = (
    select(Product)
    .where(Product.category_id == 1, Product.price < 3000)
    .order_by(Product.price)
)
products = (await db.scalars(stmt)).all()   # a list of Product objects



async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        before
        yield session
        end

@router.get("/{product_id}")
async def get_product(product_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    ...

• The code before yield runs before the endpoint; the code after it (here, the end of async with, which closes the session) runs after the response is ready.


alembic init -t async migrations

alembic.ini in the project root, and env.py, script.py.mako and an empty versions folder inside the target folder.

alembic revision --autogenerate -m "create categories and products"
alembic upgrade head
alembic current


docker compose exec postgres psql -U shop -d shopapi -c "\dt"
docker compose exec postgres psql -U shop -d shopapi -c "\d products"


fastapi dev app/main.py


function api($method, $path, $body) {
    $url = "http://127.0.0.1:8000$path"
    if ($body) {
        $body | curl.exe -s -w "  -> %{http_code}`n" -X $method $url -H "Content-Type: application/json" --data "@-"
    } else {
        curl.exe -s -w "  -> %{http_code}`n" -X $method $url
    }
}

api POST /categories '{"name": "shoes"}'
api POST /categories '{"name": "shoes"}'


app.add_exception_handler(DomainError, domain_error_handler)


Customers can filter, sort and move page by page. Then we make the busiest page fast with Redis.

GET /products?category=shoes&min_price=500&max_price=3000


{
  "items": [ ...the products on this page... ],
  "total": 25,
  "page": 2,
  "size": 10,
  "pages": 3
}

skip = (page - 1) * size

page 1, size 10 -> skip 0,  take 10 -> products 1 to 10
page 2, size 10 -> skip 10, take 10 -> products 11 to 20
page 3, size 10 -> skip 20, take 10 -> products 21 to 25


OFFSET and LIMIT

curl.exe -s "http://127.0.0.1:8000/products?category=shoes&min_price=500&sort=price&page=2&size=5"


curl.exe -s "http://127.0.0.1:8000/products?category=shoes&sort=price" > $null


docker compose stop redis