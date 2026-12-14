"""Speicher-Prognose: Parser fuer llama-fit-params, Bewertung und Endpunkt /api/fit-check."""
import pytest

import fit_check

P = "common_memory_breakdown_print: "
FIXED_ERR = f"""llama_prepare_model_devices: using device CUDA0 (NVIDIA GeForce RTX 3060) - 11467 MiB free
{P}| memory breakdown [MiB] | total    free     self   model   context   compute    unaccounted |
{P}|   - CUDA0 (RTX 3060)   | 11909 = 11467 + (17102 = 15852 +     899 +     350) +      -16660 |
{P}|   - Host               |                    369 =   321 +       0 +      48                |
common_params_fit_impl: projected to use 17102 MiB of device memory vs. 11467 MiB of free device memory
{P}| memory breakdown [MiB] | total    free     self   model   context   compute    unaccounted |
{P}|   - CUDA0 (RTX 3060)   | 11909 = 11467 + ( 3026 =  1776 +     899 +     350) +       -2584 |
{P}|   - Host               |                  14445 = 14397 +       0 +      48                |
"""
SUGGEST_OUT = '-c 32768 -ngl 48 -ot "blk\\.25\\.ffn_(gate|up).*=CPU,blk\\.26\\.ffn_(gate|up).*=CPU,blk\\.26\\.ffn_down.*=CPU"\n'
SUGGEST_ERR = ("common_params_fit_impl:   - CUDA0 (NVIDIA GeForce RTX 3060): 48 layers ( 2 overflowing),"
               "  10360 MiB used,   1107 MiB free\n")

PARAMS = {"model_path": "/m/x.gguf", "context": 32768, "gpu_layers": 99, "kv_cache_k": "q8_0",
          "kv_cache_v": "q8_0", "flash_attn": True, "batch_size": 512, "ubatch_size": 64,
          "cpu_moe": False, "n_cpu_moe": 15}


def test_parse_breakdown_takes_first_table():
    bd = fit_check.parse_breakdown(FIXED_ERR)
    assert bd["devices"] == [{"name": "CUDA0 (RTX 3060)", "total": 11909, "free": 11467, "self": 17102,
                              "model": 15852, "context": 899, "compute": 350}]
    assert bd["host"] == {"self": 369, "model": 321, "context": 0, "compute": 48}


def test_parse_breakdown_cpu_only_and_garbage():
    bd = fit_check.parse_breakdown(f"{P}| memory breakdown [MiB] |\n{P}|   - Host  |  5000 = 4800 + 100 + 100 |\n")
    assert bd["devices"] == [] and bd["host"]["self"] == 5000
    assert fit_check.parse_breakdown("error: invalid argument: --foo") is None


def test_parse_suggestion_moe():
    s = fit_check.parse_suggestion(SUGGEST_OUT, SUGGEST_ERR)
    assert s == {"ngl": 48, "n_cpu_moe": 2, "vram_mb": 10360}


def test_parse_suggestion_dense():
    assert fit_check.parse_suggestion("-c 131072 -ngl 12\n", "") == {"ngl": 12, "n_cpu_moe": None}
    assert fit_check.parse_suggestion("", "") is None


def test_build_args():
    args = fit_check.build_args("/bin/fit", {**PARAMS, "cpu_moe": True, "n_cpu_moe": 30})
    assert args[:3] == ["/bin/fit", "-m", "/m/x.gguf"]
    assert "--n-cpu-moe" in args and args[args.index("-fa") + 1] == "on"
    assert args[args.index("-ctv") + 1] == "q8_0" and args[-1] == "-v"
    free = fit_check.build_args("/bin/fit", PARAMS, ngl=False, fit_target=-4000)
    assert "-ngl" not in free and free[free.index("--fit-target") + 1] == "-4000"


def _bd(free, self_, host=300):
    return {"devices": [{"name": "GPU", "total": 12000, "free": free, "self": self_, "model": self_ - 500,
                         "context": 400, "compute": 100}],
            "host": {"self": host, "model": host, "context": 0, "compute": 0}}


@pytest.mark.parametrize("free, need, llama, status", [
    (11000, 6000, 0, "ok"),
    (11000, 10500, 0, "warn"),         # weniger als 1 GB Reserve
    (11000, 12000, 0, "fail"),
    (5000, 9000, 6000, "ok"),          # laufender llama-server wird beendet -> sein VRAM zaehlt als frei
])
def test_assess_vram(free, need, llama, status):
    assert fit_check.assess(_bd(free, need), llama_vram_mb=llama, ram_available_mb=20000)["status"] == status


def test_assess_ram_and_draft():
    res = fit_check.assess(_bd(11000, 6000, host=19000), ram_available_mb=20000)
    assert res["status"] == "warn"
    res = fit_check.assess(_bd(11000, 6000, host=25000), ram_available_mb=20000, llama_ram_mb=3000)
    assert res["status"] == "fail" and res["ram"]["free_mb"] == 23000
    res = fit_check.assess(_bd(11000, 9800), draft_mb=500, ram_available_mb=20000)
    assert res["vram"]["need_mb"] == 10300 and res["status"] == "warn"


def test_check_runs_suggestion_only_when_needed(tmp_path):
    calls = []

    def runner(args):
        calls.append(args)
        return (0, SUGGEST_OUT, SUGGEST_ERR) if "-ngl" not in args else (1, "", FIXED_ERR)

    res = fit_check.check(PARAMS, binary="/bin/fit", ram_available_mb=20000, llama_vram_mb=1000, runner=runner)
    assert res["status"] == "fail" and len(calls) == 2
    assert calls[1][calls[1].index("--fit-target") + 1] == "24"      # 1024 Reserve - 1000 laufender Server
    assert res["suggestion"]["n_cpu_moe"] == 2 and res["suggestion"]["fits"] is True

    calls.clear()
    ok_err = FIXED_ERR.replace("17102 = 15852", " 5000 =  3750")
    res = fit_check.check(PARAMS, binary="/bin/fit", ram_available_mb=20000,
                          runner=lambda a: calls.append(a) or (0, "", ok_err))
    assert res["status"] == "ok" and res["suggestion"] is None and len(calls) == 1


def test_check_without_binary():
    assert fit_check.check(PARAMS, binary=None)["available"] is False


def test_find_fit_binary_next_to_server(tmp_path):
    server = tmp_path / "llama-server"
    fit = tmp_path / "llama-fit-params"
    server.write_text("")
    fit.write_text("")
    fit.chmod(0o755)
    assert fit_check.find_fit_binary(str(server)) == str(fit)


def test_endpoint(monkeypatch, tmp_path):
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient
    import server

    model = tmp_path / "m.gguf"
    model.write_bytes(b"x")
    monkeypatch.setattr(server, "get_gpu_info", lambda: {"processes": [{"name": "llama-server", "used_mb": 6000}]})
    monkeypatch.setattr(server, "get_ram_info", lambda: {"total_mb": 32000, "used_mb": 12000,
                                                        "processes": [{"name": "llama-server", "used_mb": 700}]})
    seen = {}

    def fake_check(params, **kw):
        seen.update(params=params, **kw)
        return {"available": True, "status": "ok"}

    monkeypatch.setattr(server.fit_check, "check", fake_check)
    monkeypatch.setattr(server, "resolve_llama_server_path", lambda: str(model))   # vorhandene Datei statt echtem Build
    client = TestClient(server.app, base_url="http://localhost", client=("127.0.0.1", 50000))
    d = client.post("/api/fit-check", data={"model": "m.gguf", "folder": str(tmp_path), "context": "100000",
                                            "kv_cache_k": "q4_0", "kv_cache_v": "evil;rm", "extra_flags": "--foo"}).json()
    assert d["status"] == "ok" and d["llama_running"] is True and d["extra_flags_ignored"] is True
    assert seen["llama_vram_mb"] == 6000 and seen["llama_ram_mb"] == 700 and seen["ram_available_mb"] == 20000
    assert seen["params"]["context"] == 100000 and seen["params"]["kv_cache_k"] == "q4_0"
    assert seen["params"]["kv_cache_v"] == "f16"                      # unbekannter Typ -> Standard

    # "Experten im RAM" nur bei MoE-Modell mit aktivem CPU-MoE
    for is_moe, cpu_moe, n, expected in ((True, "true", "15", True), (True, "false", "15", False),
                                         (True, "true", "0", False), (False, "true", "15", False)):
        monkeypatch.setattr(server.gguf_meta, "is_moe", lambda path, v=is_moe: v)
        d = client.post("/api/fit-check", data={"model": "m.gguf", "folder": str(tmp_path),
                                                "cpu_moe": cpu_moe, "n_cpu_moe": n}).json()
        assert d["experts_in_ram"] is expected

    assert client.post("/api/fit-check", data={"model": "fehlt.gguf", "folder": str(tmp_path)}).json()["available"] is False
