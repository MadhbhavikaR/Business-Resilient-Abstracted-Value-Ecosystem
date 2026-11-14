class FakeEngine:
    """Engine stub whose extension mapping can change between calls."""

    def __init__(self, extensions):
        self.extensions = extensions
