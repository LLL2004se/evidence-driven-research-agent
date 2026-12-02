
from app.tools.fetch import allowed_url


def test_allowlist_requires_https_and_matching_domain():
    domains = {"example.com"}

    assert allowed_url("https://docs.example.com/page", domains)
    assert not allowed_url("http://docs.example.com/page", domains)
    assert not allowed_url(
        "https://example.com.attacker.test/page",
        domains,
    )
    assert not allowed_url("https://attacker.test/page", domains)

def test_extract_clean_text_removes_navigation_and_boilerplate():
    from app.tools.fetch import extract_clean_text

    html = """
    <html>
        <body>
            <header>Website Header</header>
            <nav>Home Documentation Pricing</nav>
            <aside>Sidebar Navigation</aside>
            <main>
                <article>
                    <h1>Retrieval Augmented Generation</h1>
                    <p>
                        Retrieval augmented generation retrieves relevant
                        documents and uses them to provide context to
                        language models during answer generation.
                    </p>
                </article>
            </main>
            <footer>Copyright 2026</footer>
            <script>unwanted_script()</script>
        </body>
    </html>
    """

    text = extract_clean_text(html, max_chars=2000)

    assert "Retrieval augmented generation" in text
    assert "Website Header" not in text
    assert "Sidebar Navigation" not in text
    assert "Copyright 2026" not in text
    assert "unwanted_script" not in text


def test_extract_clean_text_respects_max_chars():
    from app.tools.fetch import extract_clean_text

    html = f"<main><p>{'Research evidence ' * 100}</p></main>"

    text = extract_clean_text(html, max_chars=100)

    assert len(text) <= 100


def test_extract_clean_text_removes_individual_navigation_links():
    from app.tools.fetch import extract_clean_text

    html = """
    <html>
        <body>
            <main>
                <ul>
                    <li>
                        <a href="/docs/guide">
                            Read the complete documentation and setup guide
                            for advanced retrieval workflows
                        </a>
                    </li>
                </ul>
                <p>
                    Retrieval augmented generation retrieves relevant
                    documents and uses their content to provide context
                    to language models during answer generation.
                </p>
            </main>
        </body>
    </html>
    """

    text = extract_clean_text(html)

    assert "Retrieval augmented generation" in text
    assert "Read the complete documentation" not in text
