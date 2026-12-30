from mitra.memory.database import LocalMemoryDatabase


def test_memory_and_command_history_round_trip(tmp_path):
    database = LocalMemoryDatabase(tmp_path / "assistant.db")

    saved = database.add_memory("  Remember this  ")
    assert saved["content"] == "Remember this"
    assert database.list_memories()[0]["id"] == saved["id"]
    assert database.delete_memory(saved["id"]) is True
    assert database.delete_memory(saved["id"]) is False

    command = database.record_command("hello", "Hi", "success")
    assert command["status"] == "success"
    assert database.list_history()[0]["response"] == "Hi"
