class AgentError(Exception):
    """Stable sanitized code; external text is never an event message."""

    def __init__(self, code):
        self.code = code
        super().__init__(code)
