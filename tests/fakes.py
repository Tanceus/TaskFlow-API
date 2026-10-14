import fnmatch


class FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}
        self.ttls: dict[str, int] = {}
        self.fail_methods: set[str] = set()

    def _check(self, method: str) -> None:
        if method in self.fail_methods:
            raise ConnectionError(f"redis {method} failed")

    def get(self, key: str):
        self._check("get")
        return self.store.get(key)

    def setex(self, key: str, ttl: int, value: str) -> bool:
        self._check("setex")
        self.store[key] = value
        self.ttls[key] = ttl
        return True

    def delete(self, *keys: str) -> int:
        self._check("delete")
        removed = 0
        for key in keys:
            if key in self.store:
                del self.store[key]
                self.ttls.pop(key, None)
                removed += 1
        return removed

    def scan_iter(self, match: str | None = None):
        self._check("scan_iter")
        for key in list(self.store):
            if match is None or fnmatch.fnmatch(key, match):
                yield key

    def incr(self, key: str) -> int:
        self._check("incr")
        current = int(self.store.get(key, "0")) + 1
        self.store[key] = str(current)
        return current

    def expire(self, key: str, ttl: int) -> bool:
        self._check("expire")
        self.ttls[key] = ttl
        return True

    def ttl(self, key: str) -> int:
        self._check("ttl")
        if key not in self.store:
            return -2
        if key not in self.ttls:
            return -1
        return int(self.ttls[key])

    def ping(self) -> bool:
        self._check("ping")
        return True
