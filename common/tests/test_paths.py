from pathlib import Path

from common.paths import (
    ALIGN_DIR_NAME, ALIGN_FILES, LEGACY_DIR_NAME, POISE_DIR_NAME, POISE_FILES,
    align_data_dir, align_data_path, is_frozen, legacy_data_dir,
    migrate_legacy_data, poise_data_dir, poise_data_path, resource_path,
    resource_root,
)


def test_resource_root_points_at_the_repository_from_source():
    assert not is_frozen()
    assert (resource_root() / "common" / "paths.py").is_file()


def test_resource_path_joins_parts():
    assert resource_path("models", "x.task") == resource_root() / "models" / "x.task"


def test_the_two_apps_do_not_share_a_directory():
    """The whole point of the split: uninstalling one app must not be able
    to take the other's history with it."""
    assert poise_data_dir() != align_data_dir()
    assert poise_data_dir().name == POISE_DIR_NAME
    assert align_data_dir().name == ALIGN_DIR_NAME


def test_data_paths_sit_inside_their_own_directory():
    assert poise_data_path("a.json").parent == poise_data_dir()
    assert align_data_path("b.json").parent == align_data_dir()


def test_file_ownership_does_not_overlap():
    """A file owned by both apps would be migrated twice and deleted by
    whichever uninstaller ran first."""
    assert not set(POISE_FILES) & set(ALIGN_FILES)


def test_legacy_dir_is_not_created_just_by_asking_for_it(monkeypatch, tmp_path):
    """An empty PostureGuardian folder appearing on a clean machine would
    look like leftover state from an install that never happened."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    path = legacy_data_dir()
    assert path.name == LEGACY_DIR_NAME
    assert not path.exists()


def _legacy_with(tmp_path: Path, **files) -> Path:
    legacy = tmp_path / LEGACY_DIR_NAME
    legacy.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (legacy / name).write_text(content, encoding="utf-8")
    return legacy


def test_migration_copies_only_the_files_the_app_owns(tmp_path):
    legacy = _legacy_with(
        tmp_path,
        **{"widget_position.json": "{}", "practice_log.jsonl": "{}\n",
           "preferences.json": "{}"})
    destination = tmp_path / "Poise"
    destination.mkdir()

    migrated = migrate_legacy_data(POISE_DIR_NAME, legacy, destination)

    assert migrated == ["widget_position.json"]
    assert (destination / "widget_position.json").is_file()
    assert not (destination / "practice_log.jsonl").exists(), \
        "Poise must not inherit Align's practice log"


def test_migration_never_overwrites_existing_data(tmp_path):
    legacy = _legacy_with(tmp_path, **{"preferences.json": "OLD"})
    destination = tmp_path / "Align"
    destination.mkdir()
    (destination / "preferences.json").write_text("CURRENT", encoding="utf-8")

    migrated = migrate_legacy_data(ALIGN_DIR_NAME, legacy, destination)

    assert migrated == []
    assert (destination / "preferences.json").read_text(encoding="utf-8") == "CURRENT"


def test_migration_is_idempotent(tmp_path):
    legacy = _legacy_with(tmp_path, **{"practice_log.jsonl": "{}\n"})
    destination = tmp_path / "Align"
    destination.mkdir()

    first = migrate_legacy_data(ALIGN_DIR_NAME, legacy, destination)
    second = migrate_legacy_data(ALIGN_DIR_NAME, legacy, destination)

    assert first == ["practice_log.jsonl"]
    assert second == []


def test_migration_leaves_the_legacy_folder_intact(tmp_path):
    """If a migration goes wrong, that folder is the only copy left."""
    legacy = _legacy_with(tmp_path, **{"practice_log.jsonl": "{}\n"})
    destination = tmp_path / "Align"
    destination.mkdir()

    migrate_legacy_data(ALIGN_DIR_NAME, legacy, destination)

    assert (legacy / "practice_log.jsonl").is_file()


def test_migration_on_a_clean_machine_is_a_silent_no_op(tmp_path):
    destination = tmp_path / "Align"
    destination.mkdir()
    assert migrate_legacy_data(ALIGN_DIR_NAME, tmp_path / "nothing_here",
                               destination) == []


def test_migration_never_raises(tmp_path):
    """Failing to bring across old history must not stop the app starting."""
    legacy = _legacy_with(tmp_path, **{"preferences.json": "{}"})
    assert migrate_legacy_data(ALIGN_DIR_NAME, legacy,
                               Path("Z:/does/not/exist")) == []
