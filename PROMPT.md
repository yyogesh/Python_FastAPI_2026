Create a CLAUDE.md file in the project root for ShopAPI, a FastAPI e-commerce backend we are building in a 20-day course.

Include these sections:
- Stack: Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.0 async with asyncpg, Alembic, PostgreSQL in Docker Compose. Learners use Windows and PowerShell.
- Layout: app/core for shared pieces; app/modules/<module>/ with models.py, schemas.py, service.py, router.py.
- Rules:
  - Routers speak HTTP only: read the request, call one service function, return its result. No queries, no business rules, no try/except.
  - Services hold the business rules. They never import FastAPI, never raise HTTPException, never use status codes.
  - Services raise domain exceptions (NotFoundError, ConflictError, BusinessRuleError from app/core/exceptions.py, or module subclasses). One handler in app/core/errors.py maps them to 404 / 409 / 400.
  - Public service functions return Pydantic Read schemas, never SQLAlchemy models. Private helpers start with an underscore.
  - Other modules use a module only through its service.py.
  - Pydantic v2 and SQLAlchemy 2.0 style only.
  - Every schema change is an Alembic migration; always name constraints explicitly.
  - Never run alembic upgrade or downgrade, git commit, or anything that deletes data unless I ask. Show me the command instead.
- Commands: how to run the app and create a migration.

Keep it short: plain bullet points, no explanations of FastAPI itself.



Create app/core/exceptions.py with the base exceptions every ShopAPI module will use to signal a business rule failure.

- DomainError(Exception): takes a message string, passes it to Exception, and keeps it as self.message.
- Three subclasses with a one-line docstring each and no other body: NotFoundError (the thing does not exist), ConflictError (clashes with existing data), BusinessRuleError (well-formed request that breaks a rule).

No FastAPI imports and no status codes in this file. Do not change any other file.



Create app/core/errors.py with one FastAPI exception handler for DomainError from app/core/exceptions.py.

- Keep a single dict STATUS_CODES that maps NotFoundError to 404, ConflictError to 409 and BusinessRuleError to 400. This dict must be the only place in the project that links an error type to a status code.
- The handler picks the code with isinstance, so subclasses match their parent. A plain DomainError gets 400.
- Respond with JSONResponse and the body {"detail": exc.message}, the same shape HTTPException uses.
- Expose register_exception_handlers(app) that registers the handler for DomainError.

Then call register_exception_handlers(app) in app/main.py right after the app is created. Change nothing else in main.py.



Create app/modules/catalog/exceptions.py with the Catalog's own domain exceptions, built on app/core/exceptions.py. Each takes the facts as arguments and builds its own message:

- ProductNotFound(product_id) -> NotFoundError, "Product {id} not found"
- CategoryNotFound(category_id) -> NotFoundError, "Category {id} not found"
- CategoryAlreadyExists(name) -> ConflictError, "Category '{name}' already exists"
- CategoryHasProducts(category_id, count) -> ConflictError, "Category {id} still has {count} product(s); move or delete them first"
- PriceBelowCost() -> BusinessRuleError, "price must be higher than cost_price"

Also add a CategoryUpdate schema to app/modules/catalog/schemas.py, below CategoryCreate: name is optional, with the same length limits as CategoryCreate. Do not change the existing schemas.




Move all Catalog business logic from app/modules/catalog/router.py into app/modules/catalog/service.py, which is empty today. Do not change router.py yet; that is the next step.

What the service must contain:
- Private helpers: _get_product and _get_category (load by id or raise ProductNotFound / CategoryNotFound), _ensure_category_name_free(db, name, exclude_id=None) that raises CategoryAlreadyExists, and _check_price(price, cost_price) that raises PriceBelowCost when cost_price is set and price <= cost_price.
- Categories: list_categories, get_category, create_category, update_category, delete_category.
- Products: list_products (category_id filter, skip, limit, ordered by id), get_product, create_product, update_product, delete_product.

Rules:
- Every function takes db: AsyncSession as its first argument. Full type hints.
- Public functions return CategoryRead / ProductRead (or lists of them) via model_validate, never models.
- Creating or renaming a category checks the name first; also catch IntegrityError on commit, roll back, and raise CategoryAlreadyExists, in case two requests race.
- delete_category raises CategoryHasProducts with the count if the category still has products.
- create_product and update_product check the category exists and apply _check_price. On update, use the stored price or cost_price for whichever the client did not send.
- No FastAPI imports, no HTTPException, no status codes.

Show me the plan first: the list of functions with one line each on what they check and raise.




Rewrite app/modules/catalog/router.py so every endpoint is a thin wrapper around app/modules/catalog/service.py.

- Each endpoint body is one line: return await service.<function>(...) (or await without return for deletes).
- Keep every existing URL, response_model and success status code exactly as they are today.
- Add GET, PATCH and DELETE for /categories/{category_id}, using CategoryUpdate for PATCH and 204 for DELETE.
- Path ids use Annotated[int, Path(gt=0)] through two aliases, ProductId and CategoryId, like the DB alias.
- Import the service module (from app.modules.catalog import service), not individual functions.
- No HTTPException, no select, no models, no try/except in the router.




Make product names unique in the Catalog, following the same pattern we used for category names.

- models.py: add unique=True to Product.name.
- Generate an Alembic migration with autogenerate, message "unique product name". The constraint must have an explicit name, uq_products_name, in both upgrade and downgrade. Do not run the migration.
- catalog/exceptions.py: add ProductAlreadyExists(name), a ConflictError with the message "Product '{name}' already exists".
- service.py: add _ensure_product_name_free(db, name, exclude_id=None), call it in create_product and, when the name changes, in update_product (excluding the product's own id). In create_product also catch IntegrityError on commit, roll back, and raise ProductAlreadyExists.
- Do not change router.py or errors.py.

Done when: the migration file uses uq_products_name, and you tell me the exact commands to check for existing duplicate names and to apply the migration.



Create seed.py in the project root. It adds sample products using only the Catalog service functions (no SQL).
Three categories: shoes, bags, watches. Reuse a category if it already exists (compare names in lower case).
About 25 products with prices between 299 and 8999. Some products have stock 0.
If a product name already exists, skip it. At the end, print how many products the shop has.


In app/modules/catalog/schemas.py, add two schemas at the end. Do not change the others.
1. ProductSearch with optional fields: q and category (text, 2 to 50 chars), min_price and max_price (0 or more),
   in_stock (bool, default false), sort (only "newest", "price", "-price", "name"; default "newest"),
   page (at least 1, default 1), size (1 to 50, default 10).
   If min_price is bigger than max_price, fail with "min_price cannot be greater than max_price".
2. ProductPage with items (list of ProductRead), total, page, size, pages.



In app/modules/catalog/service.py, replace list_products with search_products(db, search: ProductSearch) -> ProductPage.
1. A private helper _apply_filters(stmt, search) adds one WHERE per filter that is set:
   q = name contains q (ignore case), category = join Category and compare names ignoring case,
   min_price / max_price, in_stock = stock > 0.
2. Count the matching rows before paging (total).
3. Sort with a dict SORT_ORDER (sort word -> column order). Always add Product.id as a second sort.
4. offset (page - 1) * size, limit size.
5. Return ProductPage. pages = total / size, rounded up.
Follow CLAUDE.md. No caching yet.



In app/modules/catalog/router.py, replace GET /products (list_products) with search_products.
Read all query parameters into one ProductSearch using Annotated[ProductSearch, Query()],
call service.search_products and return a ProductPage. Do not change other endpoints.



1. In app/core/config.py add redis_url = "redis://localhost:6379/0" and cache_ttl_seconds = 60.
2. Create app/core/cache.py with one Redis client (redis.asyncio, decode_responses=True, socket_connect_timeout=1)
   and async functions: cache_get(key), cache_set(key, value, ttl_seconds), cache_delete(key),
   cache_delete_prefix(prefix) using scan_iter.
If Redis is down, each function quietly does nothing (cache_get returns None). Catch RedisError only.



In app/modules/catalog/service.py add caching with app/core/cache.py.
1. search_products: cache only page 1. Key = PRODUCT_LIST_PREFIX + search.model_dump_json(),
   with PRODUCT_LIST_PREFIX = "products:list:". If found, return ProductPage.model_validate_json(cached).
   Otherwise read the database and save page.model_dump_json() for settings.cache_ttl_seconds.
2. Add _clear_product_list_cache() that deletes every key with PRODUCT_LIST_PREFIX.
3. Call it after a successful commit in create_product, update_product, delete_product and update_category.