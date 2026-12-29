from app.quota import parse_claude, parse_codex


def test_claude_usage_text_is_read():
    text = (
        "Current session: 30% used · 1h 23m of 5h · resets Dec 29 at 8:30pm (Asia/Almaty)\n"
        "Current week (all models): 17% used · day 3 of 7 · resets Jan 3 at 6am (Asia/Almaty)\n"
        "  90%  Check which models your subagents use\n"
    )
    assert parse_claude(text) == [
        {"window": "session", "used": 30, "resets": "Dec 29 at 8:30pm"},
        {"window": "week (all models)", "used": 17, "resets": "Jan 3 at 6am"},
    ]


def test_codex_windows_are_named_by_length():
    limits = {
        "primary": {"usedPercent": 23, "windowDurationMins": 300},
        "secondary": None,
    }
    assert parse_codex({"rateLimits": limits}) == [
        {"window": "5-hour", "used": 23, "resets": ""}
    ]
