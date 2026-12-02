from app.tools.fetch import allowed_url

def test_allowlist_requires_https_and_matching_domain():
    domains = {"example.com"}
    assert allowed_url("https://docs.example.com/page", domains)
    assert not allowed_url("http://docs.example.com/page", domains)
    assert not allowed_url("https://example.com.attacker.test/page", domains)
    assert not allowed_url("https://attacker.test/page", domains)
