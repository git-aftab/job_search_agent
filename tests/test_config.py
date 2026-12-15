from jobagent import config


def test_config_has_llm_settings():
    assert config.LLM_PROVIDER in ("groq", "openai", "anthropic", "fake")
    assert isinstance(config.LLM_MODEL, str)
    assert isinstance(config.LLM_TEMPERATURE, float)


def test_config_has_api_urls():
    assert "remoteok.com" in config.REMOTEOK_API
    assert "remotive.com" in config.REMOTIVE_API
    assert "arbeitnow.com" in config.ARBEITNOW_API
    assert "themuse.com" in config.THEMUSE_API
    assert "jsearch" in config.JSEARCH_API


def test_config_has_company_lists():
    assert isinstance(config.GREENHOUSE_COMPANIES, list)
    assert isinstance(config.LEVER_COMPANIES, list)
    assert isinstance(config.ASHBY_COMPANIES, list)


def test_config_has_search_queries():
    assert len(config.SEARCH_QUERIES) > 0
    assert all(isinstance(q, str) for q in config.SEARCH_QUERIES)
