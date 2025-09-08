from framework.router import Router
from framework.types import Response


product_router = Router(prefix="/products")

@product_router.get("/:id<int>")
async def get_product(req):
    return Response(200, f"Product {req.params['id']}")