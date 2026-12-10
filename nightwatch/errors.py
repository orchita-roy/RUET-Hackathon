from __future__ import annotations


class APIError(Exception):
    def __init__(self, status: int, code: str):
        super().__init__(code)
        self.status = status
        self.code = code


class CompilationError(Exception):
    pass
