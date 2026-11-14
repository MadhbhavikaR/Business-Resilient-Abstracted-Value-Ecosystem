class TimeoutLock:
    def __enter__(self):
        raise TimeoutError("lock busy")

    def __exit__(self, exc_type, exc, tb):
        return None
