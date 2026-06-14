from framework.router import Router
from framework.types import Request, Response


user_router = Router(prefix="/users")

@user_router.get('/health')
async def health(req: Request) -> Response:
    return Response(status=200, headers={"content-type":"application/json"}, body={"status":"ok"})

@user_router.get('/items/:id<int>')
async def get_item(req: Request) -> Response:
    item_id = req.params.get('id')
    body = {"id": item_id, "name": f"Item {item_id}"}
    return Response(status=200, headers={"content-type":"application/json"}, body=body)