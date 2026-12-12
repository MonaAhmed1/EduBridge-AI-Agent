from config import Settings


def test_model_and_embedding_models_are_configurable(monkeypatch, tmp_path):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-custom")
    monkeypatch.setenv("EMBEDDING_MODEL", "local-model")
    monkeypatch.setenv("VECTOR_DB_DIR", str(tmp_path / "vectors"))
    monkeypatch.setenv("UPLOADS_DIR", str(tmp_path / "uploads"))

    settings = Settings.from_env()

    assert settings.gemini_model == "gemini-custom"
    assert settings.embedding_model == "local-model"
    assert settings.vector_db_dir == tmp_path / "vectors"
    assert settings.uploads_dir == tmp_path / "uploads"
