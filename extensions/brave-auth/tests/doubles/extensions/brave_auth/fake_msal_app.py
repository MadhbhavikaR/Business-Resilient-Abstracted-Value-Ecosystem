class FakeMsalApp:
    """Stands in for msal.PublicClientApplication (device flow surface only)."""

    def __init__(self, client_id=None, authority=None, verify=True, results=None):
        self.client_id = client_id
        self.authority = authority
        self.verify = verify
        self.results: list[dict] = list(results or [])
        self.calls = 0
        self.last_scopes = []

    def initiate_device_flow(self, scopes=None):
        self.last_scopes = list(scopes or [])
        assert isinstance(scopes, list) and all(isinstance(s, str) for s in (scopes or []))
        return {
            "message": "to sign in, use code ABCD-1234",
            "user_code": "ABCD-1234",
            "interval": 0.0,
            "expires_in": 900,
        }

    def acquire_token_by_device_flow(self, flow):
        self.calls += 1
        if self.results:
            return dict(self.results.pop(0))
        return {
            "access_token": "dt-1",
            "expires_in": 3600,
            "refresh_token": "rf-x",
            "scope": "openid profile",
        }
