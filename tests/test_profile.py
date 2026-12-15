import tempfile
from pathlib import Path
from unittest.mock import patch

from jobagent.profile import UserProfile, ProfileStore, ResumeProfile, parse_resume_text


def test_default_profile():
    p = UserProfile()
    assert p.experience_level == "fresher"
    assert p.engineering_discipline == "Software"
    assert "paid training" in p.exclude_keywords


def test_to_candidate_profile():
    p = UserProfile(skills=["React", "Node.js"], roles=["Frontend"], experience_level="fresher", locations=["Remote"])
    text = p.to_candidate_profile()
    assert "React" in text
    assert "Frontend" in text
    assert "fresher" in text
    assert "Remote" in text
    assert "Software" in text


def test_to_candidate_profile_mechanical():
    p = UserProfile(engineering_discipline="Mechanical", skills=["SolidWorks", "CAD"],
                    roles=["Design Engineer"], experience_level="fresher", locations=["India"])
    text = p.to_candidate_profile()
    assert "Mechanical" in text
    assert "SolidWorks" in text
    assert "Design Engineer" in text


def test_to_search_queries():
    p = UserProfile(roles=["Backend", "Full Stack"], locations=["India", "Remote"], experience_level="fresher")
    queries = p.to_search_queries()
    assert len(queries) > 0
    assert all(isinstance(q, str) for q in queries)
    assert any("backend" in q for q in queries)


def test_to_search_queries_non_software():
    p = UserProfile(engineering_discipline="Mechanical", roles=["Mechanical Engineer"],
                    locations=["India"], experience_level="fresher")
    queries = p.to_search_queries()
    assert any("mechanical" in q for q in queries)
    assert any("intern" in q for q in queries)


def test_to_filter_config():
    p = UserProfile(skills=["Python", "Django"], locations=["Mumbai", "Remote"], experience_level="fresher")
    config = p.to_filter_config()
    assert "python" in config["wanted_stack"]
    assert "mumbai" in config["wanted_locations"]
    assert any("3" in pat for pat in config["exclude_patterns"])


def test_to_filter_config_discipline_keywords():
    p = UserProfile(engineering_discipline="Mechanical", skills=["SolidWorks"])
    config = p.to_filter_config()
    assert "solidworks" in config["wanted_stack"]
    assert "mechanical" in config["wanted_stack"]
    assert "cad" in config["wanted_stack"]


def test_profile_store_save_load():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    ps = ProfileStore(Path(tmp.name))
    profile = UserProfile(skills=["Go", "Rust"], roles=["Backend"], locations=["Remote"])
    ps.save(profile)
    loaded = ps.load()
    assert loaded is not None
    assert loaded.skills == ["Go", "Rust"]
    assert loaded.roles == ["Backend"]
    ps.close()


def test_profile_store_overwrite():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    ps = ProfileStore(Path(tmp.name))
    ps.save(UserProfile(skills=["Python"]))
    ps.save(UserProfile(skills=["Go"]))
    loaded = ps.load()
    assert loaded.skills == ["Go"]
    ps.close()


def test_profile_store_empty():
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    ps = ProfileStore(Path(tmp.name))
    assert ps.load() is None
    ps.close()


def test_parse_resume_text():
    mock_result = ResumeProfile(
        engineering_discipline="Software",
        skills=["Python", "React"], roles=["Full Stack"], experience_level="0-1 years", locations=["India"]
    )
    with patch("jobagent.llm.complete_structured", return_value=mock_result):
        profile = parse_resume_text("Fake resume text with Python and React experience")
        assert "Python" in profile.skills
        assert profile.experience_level == "0-1 years"
        assert profile.engineering_discipline == "Software"
