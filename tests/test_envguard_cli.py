import os

import pytest

import envguard_cli
from envguard_cli.cli import main
from envguard_cli.key_manager import load_key


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ENVGUARD_KEY", raising=False)
    (tmp_path / ".env").write_text('SECRET_KEY="abc=1"\nexport DB_PASSWORD=p@ss\n# comment\n')
    main(["init"])
    main(["encrypt"])
    return tmp_path


def test_round_trip(project, monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.delenv("DB_PASSWORD", raising=False)
    envguard_cli.load()
    assert os.environ["SECRET_KEY"] == "abc=1"
    assert os.environ["DB_PASSWORD"] == "p@ss"


def test_encrypted_file_has_no_plaintext(project):
    content = (project / ".env.encrypted").read_text()
    assert "abc=1" not in content and "p@ss" not in content


def test_same_value_gives_different_ciphertext(project):
    (project / ".env").write_text("A=same\nB=same\n")
    main(["encrypt"])
    lines = (project / ".env.encrypted").read_text().splitlines()
    assert lines[0].split("=", 1)[1] != lines[1].split("=", 1)[1]


def test_tampering_is_detected(project):
    path = project / ".env.encrypted"
    lines = path.read_text().splitlines()
    last = lines[0][-1]
    lines[0] = lines[0][:-1] + ("0" if last != "0" else "1")
    path.write_text("\n".join(lines))
    with pytest.raises(ValueError, match="tampered"):
        envguard_cli.read()


def test_env_key_variable(project, monkeypatch):
    monkeypatch.setenv("ENVGUARD_KEY", load_key().hex())
    os.remove(".envguard/aes.key")
    assert envguard_cli.read()["SECRET_KEY"] == "abc=1"


def test_init_refuses_to_overwrite(project):
    with pytest.raises(SystemExit):
        main(["init"])


def test_rotate(project):
    old_key = load_key()
    main(["rotate"])
    assert load_key() != old_key
    assert envguard_cli.read()["DB_PASSWORD"] == "p@ss"


def test_share_and_unlock(project, monkeypatch):
    from envguard_cli.key_sharing import generate_keypair, share_key, unlock_key

    keys_dir = str(project / "home_keys")
    private_path, _, _ = generate_keypair("alice", passphrase="pw", keys_dir=keys_dir)
    share_key(load_key())
    assert unlock_key(private_path, passphrase="pw") == load_key()

    other_private, _, _ = generate_keypair("eve", keys_dir=keys_dir, recipients_dir="elsewhere")
    with pytest.raises(PermissionError):
        unlock_key(other_private)


def test_extract_django_settings(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "settings.py").write_text(
        'import os\nSECRET_KEY = "dj-secret"\nDEBUG = True\n'
        'DATABASES = {"default": {"NAME": "db", "PASSWORD": "pw", "PORT": 5432}}\n'
        'OTHER = os.getenv("X")\n'
    )
    main(["extract", "settings.py"])
    content = (tmp_path / ".env").read_text()
    assert "SECRET_KEY=dj-secret" in content
    assert "DATABASE_PASSWORD=pw" in content
    assert "DATABASE_PORT=5432" in content
