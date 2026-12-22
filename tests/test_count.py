"""Counting: which tokens of a task are counted, and how often."""
from conftest import assistant, user, write_transcript


def count(run, tmp_path, entries, *args):
    path = write_transcript(tmp_path / "session.jsonl", entries)
    code, result = run("count", "--transcript", path, *args)
    assert code == 0
    return result


TIP_CALL = user("tip", "/tip-jar")


def test_same_message_id_counted_once(run, tmp_path):
    # Claude Code writes one line per content block; the usage grows, it does not add up.
    result = count(run, tmp_path, [
        user("p1", "Fix the bug"),
        assistant("m1", output_tokens=10),
        assistant("m1", output_tokens=25),
        TIP_CALL])
    assert result["tokens"] == 25


def test_cache_reads_not_in_total(run, tmp_path):
    result = count(run, tmp_path, [
        user("p1", "Fix the bug"),
        assistant("m1", input_tokens=100, cache_creation_input_tokens=50,
                  cache_read_input_tokens=9000, output_tokens=20),
        TIP_CALL])
    assert result["tokens"] == 170
    assert result["cache_read_not_counted"] == 9000


def test_newest_prompt_is_ignored(run, tmp_path):
    result = count(run, tmp_path, [
        user("p1", "Fix the bug"), assistant("m1", output_tokens=100),
        TIP_CALL, assistant("m2", output_tokens=7)])
    assert result["tokens"] == 100
    assert result["prompts"][0]["prompt"] == "Fix the bug"


def test_tips_are_5_10_15_percent(run, tmp_path):
    result = count(run, tmp_path, [
        user("p1", "Fix the bug"), assistant("m1", output_tokens=1000), TIP_CALL])
    assert result["tips"] == {"5": 50, "10": 100, "15": 150}


def test_half_written_last_line(run, tmp_path):
    path = write_transcript(tmp_path / "session.jsonl", [
        user("p1", "Fix the bug"), assistant("m1", output_tokens=100), TIP_CALL])
    with open(path, "a", encoding="utf-8") as fh:
        fh.write('{"type": "assistant", "mess')
    code, result = run("count", "--transcript", path)
    assert code == 0
    assert result["tokens"] == 100


def test_pick_adds_up_chosen_tasks(run, tmp_path):
    result = count(run, tmp_path, [
        user("p1", "First"), assistant("m1", output_tokens=1),
        user("p2", "Second"), assistant("m2", output_tokens=20),
        user("p3", "Third"), assistant("m3", output_tokens=300),
        TIP_CALL], "--pick", "1,3")
    assert result["tokens"] == 301
