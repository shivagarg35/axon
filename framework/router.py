import asyncio
from framework.types import Response


class TrieNode:
    def __init__(self):
        self.children = {}
        self.handler = None
        self.param_name = None
        self.param_type = str  # default: str


class Router:
    def __init__(self, prefix: str = ""):
        self.routes = {}
        self.prefix = prefix.rstrip("/")

    def _route(self, method: str, path: str):
        """Decorator to register a route"""
        def decorator(func):
            self._add(method, path, func)
            return func
        return decorator

    def get(self, path: str):
        return self._route("GET", path)

    def post(self, path: str):
        return self._route("POST", path)

    def put(self, path: str):
        return self._route("PUT", path)

    def delete(self, path: str):
        return self._route("DELETE", path)

    def _add(self, method: str, path: str, handler, prefix: str = ""):
        """Register a route into the trie with optional prefix and type-checked params"""
        method = method.upper()
        if method not in self.routes:
            self.routes[method] = TrieNode()

        node = self.routes[method]
        full_path = f"{self.prefix}{prefix.rstrip('/')}{path}"

        for segment in full_path.strip("/").split("/"):
            if segment.startswith(":"):  
                key = ":"
                param_name, param_type = self._parse_param(segment)

                if key not in node.children:
                    node.children[key] = TrieNode()
                    node.children[key].param_name = param_name
                    node.children[key].param_type = param_type
                node = node.children[key]
            else:  # static
                if segment not in node.children:
                    node.children[segment] = TrieNode()
                node = node.children[segment]

        node.handler = handler

    def include_router(self, other: "Router"):
        """Attach another router's trie into this one (deep merge, no shared references)."""
        for method, root in other.routes.items():
            if method not in self.routes:
                self.routes[method] = TrieNode()
            self._merge_nodes(self.routes[method], root)

    def _merge_nodes(self, target: "TrieNode", source: "TrieNode"):
        """Recursively merge source trie into target trie."""
        if source.handler is not None:
            target.handler = source.handler
        for segment, child in source.children.items():
            if segment not in target.children:
                new_node = TrieNode()
                new_node.param_name = child.param_name
                new_node.param_type = child.param_type
                target.children[segment] = new_node
            self._merge_nodes(target.children[segment], child)


    async def handle(self, request):
        """Find matching handler and execute it"""
        method = request.method.upper()
        if method not in self.routes:
            return Response(405, "Method Not Allowed")

        path_segments = [seg for seg in request.path.strip("/").split("/") if seg]
        params = {}
        node = self.routes[method]

        # Root path ("/") produces an empty segment list; the handler is stored
        # under the empty-string child key produced by `"".split("/")` in _add.
        if not path_segments:
            root_handler_node = node.children.get("")
            if root_handler_node and root_handler_node.handler:
                request.params = params
                handler = root_handler_node.handler
                if asyncio.iscoroutinefunction(handler):
                    return await handler(request)
                return handler(request)
            return Response(404, "Not Found")

        for seg in path_segments:
            if seg in node.children:  # static
                node = node.children[seg]
            elif ":" in node.children:  # dynamic
                dyn_node = node.children[":"]
                try:
                    params[dyn_node.param_name] = dyn_node.param_type(seg)
                except ValueError:
                    return Response(400, body = f"Invalid value for {dyn_node.param_name}")
                node = dyn_node
            else:
                return Response(404, "Not Found")

        request.params = params

        if node.handler:
            handler = node.handler
            if asyncio.iscoroutinefunction(handler):
                return await handler(request)
            else:
                return handler(request)

        return Response(404, "Not Found")

    def _parse_param(self, segment: str):
        """
        Parse a dynamic param like ':id<int>' or ':slug<str>'.
        Default type = str.
        """
        # strip leading ":"
        content = segment[1:]

        if "<" in content and content.endswith(">"):
            name, type_str = content[:-1].split("<", 1)
            param_type = self._parse_type(type_str)
        else:
            name = content
            param_type = str
        return name, param_type

    def _parse_type(self, type_str: str):
        """Convert type string to Python callable"""
        if type_str == "int":
            return int
        return str
