import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "dingteam_progress_ui.py"


def load_module():
    spec = importlib.util.spec_from_file_location("dingteam_progress_ui", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_sanitize_entry_url_removes_auth_parameters():
    module = load_module()
    url = (
        "https://dingokr.dingteam.com/web/okr/pc/index.html"
        "?corpid=dingx&appid=1&code=secret&authCode=secret&state=secret#/okr/cycle"
    )
    out = module.sanitize_entry_url(url)
    assert "corpid=dingx" in out
    assert "appid=1" in out
    assert "secret" not in out
    assert out.endswith("#/okr/cycle")


def test_find_target_uses_objective_id_to_disambiguate_titles():
    module = load_module()
    live = {
        "objectives": [
            {
                "objectiveId": "o-q4",
                "keyResults": [{"keyResultId": "kr-q4", "title": "AI时代原生能力"}],
            }
        ]
    }
    assert module.find_target(live, "kr-q4") == ("o-q4", "AI时代原生能力")


def test_build_note_uses_named_evidence_without_raw_url():
    module = load_module()
    update = {
        "note": "已完成阶段推进。",
        "risk": "尚缺验收。",
        "nextStep": "完成复核。",
        "evidence": [
            {"display": "项目验收记录", "url": "https://example.com/private"},
        ],
    }
    note = module.build_note(update)
    assert "项目验收记录（待补可读链接）" in note
    assert "https://" not in note


def test_same_progress_with_updated_note_is_not_an_exact_duplicate():
    module = load_module()
    live = {
        "processed": {
            "okrRows": [
                {
                    "krId": "kr-1",
                    "krProgress": 70,
                    "krDetailsUpdatesAggregated": "旧进展说明",
                }
            ]
        }
    }
    assert not module.exact_update_already_recorded(live, "kr-1", 70, "新的进展说明")


def test_same_progress_and_same_note_is_an_exact_duplicate():
    module = load_module()
    live = {
        "processed": {
            "okrRows": [
                {
                    "krId": "kr-1",
                    "krProgress": 70,
                    "krDetailsUpdatesAggregated": "2026-11-24 | 由 70% 更新为 70% | 新的进展说明",
                }
            ]
        }
    }
    assert module.exact_update_already_recorded(live, "kr-1", 70, "新的进展说明")
