"""Token-Anzeige: In = Prompt der letzten Anfrage (mit neu verarbeitetem Anteil), Out = Summe aller
Runden, Speed = Schreibgeschwindigkeit laut llama-server."""
import re

import pytest

import backend
import chat_fakes
from chat_fakes import server_stats

READ = [("read_file", {"path": "a.txt"})]


def run(tmp_path, monkeypatch, rounds, stats):
    be, llm = chat_fakes.make_backend(tmp_path, monkeypatch, rounds)
    (tmp_path / "a.txt").write_text("Inhalt\n", encoding="utf-8")
    llm.stats = list(stats)
    return be, llm, [item[1] for item in chat_fakes.start_chat(be)]


def final(statuses):
    return [s for s in statuses if s.startswith("Fertig")][-1]


def test_answer_without_tools_shows_the_server_numbers(tmp_path, monkeypatch):
    be, _, statuses = run(tmp_path, monkeypatch, [], [server_stats(14423, 600, 615, 10250)])
    for status in (statuses[0], final(statuses)):
        assert "(59.9 t/s)" in status and "Tokens: In:14423 (neu 600) Out:615 |" in status
    assert statuses[0].startswith("Generiere")
    assert (be.session_input_tokens, be.session_output_tokens) == (14423, 615)


def test_rounds_add_up_output_and_keep_the_last_prompt(tmp_path, monkeypatch):
    stats = [server_stats(15012, 700, 313, 5000), server_stats(20397, 5385, 795, 15000),
             server_stats(21300, 900, 92, 2000)]
    be, llm, statuses = run(tmp_path, monkeypatch, [READ, READ], stats)
    assert len(llm.requests) == 3
    # Speed: Raten des Servers über 22 s Schreibzeit gemittelt
    assert "Fertig (54.4 t/s) | Tokens: In:21300 (neu 900) Out:1200 |" in final(statuses)
    assert be.total_output_tokens == 1200


def test_streaming_requests_ask_for_the_numbers(tmp_path, monkeypatch):
    _, llm, _ = run(tmp_path, monkeypatch, [READ], [])
    assert "stream_options" not in llm.requests[0]
    assert llm.requests[1]["stream_options"] == {"include_usage": True}


def test_next_task_starts_at_zero(tmp_path, monkeypatch):
    be, llm, _ = run(tmp_path, monkeypatch, [], [server_stats(100, 100, 50, 1000)])
    llm.stats = [server_stats(180, 30, 7, 100)]
    statuses = [item[1] for item in chat_fakes.start_chat(be)]
    assert "(60.0 t/s) | Tokens: In:180 (neu 30) Out:7 |" in final(statuses)


@pytest.mark.parametrize("rounds", [[], [READ]])
def test_without_server_numbers_it_is_marked_as_estimate(tmp_path, monkeypatch, rounds):
    be, _, statuses = run(tmp_path, monkeypatch, rounds, [])
    match = re.search(r"Tokens \(geschätzt\): In:(\d+) Out:(\d+) \|", final(statuses))
    assert match, final(statuses)
    # die Tool-Definitionen gehören zum Prompt, und auch die letzte Runde zählt beim Out mit
    assert int(match[1]) > be._tools_tokens() > 0
    assert int(match[2]) > 0


def test_one_missing_round_marks_the_whole_task_as_estimate(tmp_path, monkeypatch):
    _, _, statuses = run(tmp_path, monkeypatch, [READ], [None, server_stats(500, 20, 10, 100)])
    assert "Tokens (geschätzt): In:500 (neu 20) Out:" in final(statuses)


def test_aborted_task_still_shows_the_numbers(tmp_path, monkeypatch):
    cut = chat_fakes.Cut([("write_file", '{"path": "a.txt", "cont')])
    stats = [server_stats(1000, 1000, 1024, 20000)] * 3
    _, _, statuses = run(tmp_path, monkeypatch, [cut, cut, cut], stats)
    assert statuses[-1] == "Abgebrochen: Aufruf unvollständig | Tokens: In:1000 (neu 1000) Out:3072"


def test_round_limit_ends_with_the_numbers(tmp_path, monkeypatch):
    _, llm, statuses = run(tmp_path, monkeypatch, [READ] * 40, [server_stats(10, 1, 2, 10)] * 40)
    assert len(llm.requests) == 25
    assert statuses[-1] == "Abgebrochen: 25 Tool-Runden | Tokens: In:10 (neu 1) Out:50"


def test_timings_alone_are_enough():
    stats = backend.TokenStats()
    stats.add(None, {"prompt_n": 4, "cache_n": 262, "predicted_n": 40, "predicted_ms": 8000},
              lambda: pytest.fail("keine Schätzung nötig"), 999, 99.0)
    assert stats.text() == "Tokens: In:266 (neu 4) Out:40" and stats.speed == 5.0


def test_usage_alone_uses_the_measured_time():
    stats = backend.TokenStats()
    stats.add({"prompt_tokens": 300, "completion_tokens": 40}, None, lambda: 1, 999, 2.0)
    assert stats.text() == "Tokens: In:300 Out:40" and stats.speed == 20.0


def test_no_output_and_no_time_gives_zero_speed():
    stats = backend.TokenStats()
    stats.add(None, None, lambda: 12, 0, 0.0)
    assert stats.text() == "Tokens (geschätzt): In:12 Out:0" and stats.speed == 0.0
