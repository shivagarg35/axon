import pytest
from conftest import make_request
from framework.router import Router
from framework.types import Response


async def test_parse_param_int():
    router = Router()
    assert router._parse_param(":id<int>") == ("id", int)


async def test_parse_param_str():
    router = Router()
    assert router._parse_param(":slug<str>") == ("slug", str)


async def test_parse_param_no_type():
    router = Router()
    assert router._parse_param(":name") == ("name", str)


async def test_parse_param_unknown_type():
    router = Router()
    assert router._parse_param(":x<unknown>") == ("x", str)


async def test_parse_type_int():
    router = Router()
    assert router._parse_type("int") == int


async def test_parse_type_str():
    router = Router()
    assert router._parse_type("str") == str


async def test_parse_type_float_fallback():
    router = Router()
    assert router._parse_type("float") == str


async def test_parse_type_bool_fallback():
    router = Router()
    assert router._parse_type("bool") == str


async def test_static_get_users():
    router = Router()

    @router.get("/users")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/users")
    resp = await router.handle(req)
    assert resp.status == 200
    assert req.params == {}


async def test_static_post_users():
    router = Router()

    @router.post("/users")
    async def handler(req):
        return Response(201, "created")

    req = make_request(method="POST", path="/users")
    resp = await router.handle(req)
    assert resp.status == 201


async def test_static_nested_path():
    router = Router()

    @router.get("/a/b/c")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/a/b/c")
    resp = await router.handle(req)
    assert resp.status == 200


async def test_static_root_path():
    router = Router()

    @router.get("/")
    async def handler(req):
        return Response(200, "root")

    req = make_request(method="GET", path="/")
    resp = await router.handle(req)
    assert resp.status == 200


async def test_method_not_allowed_post_on_get_route():
    router = Router()

    @router.get("/users")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="POST", path="/users")
    resp = await router.handle(req)
    assert resp.status == 405


async def test_method_not_allowed_delete_on_get_route():
    router = Router()

    @router.get("/users")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="DELETE", path="/users")
    resp = await router.handle(req)
    assert resp.status == 405


async def test_method_not_allowed_no_routes():
    router = Router()
    req = make_request(method="GET", path="/anything")
    resp = await router.handle(req)
    assert resp.status == 405


async def test_dynamic_int_coercion():
    router = Router()

    @router.get("/items/:id<int>")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/items/42")
    resp = await router.handle(req)
    assert resp.status == 200
    assert req.params["id"] == 42
    assert isinstance(req.params["id"], int)


async def test_dynamic_int_negative():
    router = Router()

    @router.get("/items/:id<int>")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/items/-5")
    resp = await router.handle(req)
    assert resp.status == 200
    assert req.params["id"] == -5


async def test_dynamic_int_zero():
    router = Router()

    @router.get("/items/:id<int>")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/items/0")
    resp = await router.handle(req)
    assert resp.status == 200
    assert req.params["id"] == 0


async def test_dynamic_int_invalid_abc():
    router = Router()

    @router.get("/items/:id<int>")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/items/abc")
    resp = await router.handle(req)
    assert resp.status == 400
    assert b"Invalid value for id" in resp.body


async def test_dynamic_int_invalid_float_string():
    router = Router()

    @router.get("/items/:id<int>")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/items/3.14")
    resp = await router.handle(req)
    assert resp.status == 400


async def test_dynamic_str_coercion():
    router = Router()

    @router.get("/posts/:slug<str>")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/posts/hello-world")
    resp = await router.handle(req)
    assert resp.status == 200
    assert req.params["slug"] == "hello-world"


async def test_dynamic_no_type_annotation():
    router = Router()

    @router.get("/users/:name")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/users/alice")
    resp = await router.handle(req)
    assert resp.status == 200
    assert isinstance(req.params["name"], str)


async def test_static_beats_dynamic_profile():
    router = Router()

    @router.get("/users/profile")
    async def static_handler(req):
        return Response(200, "profile")

    @router.get("/users/:id<int>")
    async def dynamic_handler(req):
        return Response(200, "dynamic")

    req = make_request(method="GET", path="/users/profile")
    resp = await router.handle(req)
    assert resp.status == 200
    assert resp.body == b"profile"
    assert req.params == {}


async def test_static_beats_dynamic_numeric():
    router = Router()

    @router.get("/users/profile")
    async def static_handler(req):
        return Response(200, "profile")

    @router.get("/users/:id<int>")
    async def dynamic_handler(req):
        return Response(200, "dynamic")

    req = make_request(method="GET", path="/users/123")
    resp = await router.handle(req)
    assert resp.status == 200
    assert resp.body == b"dynamic"
    assert req.params["id"] == 123


async def test_404_no_matching_path():
    router = Router()

    @router.get("/a")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/b")
    resp = await router.handle(req)
    assert resp.status == 404


async def test_404_sibling_path():
    router = Router()

    @router.get("/a")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/b")
    resp = await router.handle(req)
    assert resp.status == 404


async def test_404_parent_of_registered_path():
    router = Router()

    @router.get("/a/b")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/a")
    resp = await router.handle(req)
    assert resp.status == 404


async def test_404_path_too_deep():
    router = Router()

    @router.get("/a/b")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/a/b/c")
    resp = await router.handle(req)
    assert resp.status == 404


async def test_params_mutation_static():
    router = Router()

    @router.get("/users")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/users")
    await router.handle(req)
    assert req.params == {}


async def test_params_mutation_dynamic():
    router = Router()

    @router.get("/items/:id<int>")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/items/42")
    await router.handle(req)
    assert req.params == {"id": 42}


async def test_async_handler_dispatch():
    router = Router()

    @router.get("/async")
    async def handler(req):
        return Response(200, "async")

    req = make_request(method="GET", path="/async")
    resp = await router.handle(req)
    assert resp.status == 200
    assert resp.body == b"async"


async def test_sync_handler_dispatch():
    router = Router()

    @router.get("/sync")
    def handler(req):
        return Response(200, "sync")

    req = make_request(method="GET", path="/sync")
    resp = await router.handle(req)
    assert resp.status == 200
    assert resp.body == b"sync"


async def test_include_router_static_path():
    main = Router()
    sub = Router(prefix="/users")

    @sub.get("/items")
    async def handler(req):
        return Response(200, "items")

    main.include_router(sub)
    req = make_request(method="GET", path="/users/items")
    resp = await main.handle(req)
    assert resp.status == 200


async def test_include_router_dynamic_path():
    main = Router()
    sub = Router(prefix="/products")

    @sub.get("/:id<int>")
    async def handler(req):
        return Response(200, "product")

    main.include_router(sub)
    req = make_request(method="GET", path="/products/5")
    resp = await main.handle(req)
    assert resp.status == 200
    assert req.params["id"] == 5


async def test_include_router_handler_invoked():
    main = Router()
    sub = Router(prefix="/api")
    called = []

    @sub.get("/ping")
    async def handler(req):
        called.append(True)
        return Response(200, "pong")

    main.include_router(sub)
    req = make_request(method="GET", path="/api/ping")
    resp = await main.handle(req)
    assert resp.status == 200
    assert called == [True]


async def test_include_router_preserves_existing_routes():
    main = Router()

    @main.get("/users/profile")
    async def profile_handler(req):
        return Response(200, "profile")

    sub = Router(prefix="/users")

    @sub.get("/:id<int>")
    async def dynamic_handler(req):
        return Response(200, "dynamic")

    main.include_router(sub)

    req_profile = make_request(method="GET", path="/users/profile")
    resp_profile = await main.handle(req_profile)
    assert resp_profile.status == 200
    assert resp_profile.body == b"profile"

    req_dynamic = make_request(method="GET", path="/users/99")
    resp_dynamic = await main.handle(req_dynamic)
    assert resp_dynamic.status == 200
    assert resp_dynamic.body == b"dynamic"


async def test_include_router_different_methods():
    main = Router()
    sub_get = Router(prefix="/things")
    sub_post = Router(prefix="/things")

    @sub_get.get("/")
    async def get_handler(req):
        return Response(200, "got")

    @sub_post.post("/")
    async def post_handler(req):
        return Response(201, "posted")

    main.include_router(sub_get)
    main.include_router(sub_post)

    req_get = make_request(method="GET", path="/things/")
    resp_get = await main.handle(req_get)
    assert resp_get.status == 200

    req_post = make_request(method="POST", path="/things/")
    resp_post = await main.handle(req_post)
    assert resp_post.status == 201


async def test_router_prefix_builds_full_path():
    router = Router(prefix="/api")

    @router.get("/users")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/api/users")
    resp = await router.handle(req)
    assert resp.status == 200


async def test_router_prefix_no_match_without_prefix():
    router = Router(prefix="/api")

    @router.get("/users")
    async def handler(req):
        return Response(200, "ok")

    req = make_request(method="GET", path="/users")
    resp = await router.handle(req)
    assert resp.status == 404
