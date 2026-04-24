from __future__ import annotations

import requests


def direct_session() -> requests.Session:
    session = requests.Session()
    # Some Comfy/Windows environments inherit stale proxy vars. GeoLens should
    # call public APIs directly unless proxy support is explicitly added later.
    session.trust_env = False
    return session
