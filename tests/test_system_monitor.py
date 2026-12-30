from mitra.system_monitor import get_system_info


def test_system_info_includes_cpu_memory_disk_and_processes():
    info = get_system_info()
    assert 0 <= info["cpu_percent"] <= 100
    assert info["memory"]["total_bytes"] > 0
    assert info["disk"]["total_bytes"] > 0
    assert isinstance(info["processes"], list)
    if info["processes"]:
        assert {"pid", "name", "memory_percent"} <= info["processes"][0].keys()
