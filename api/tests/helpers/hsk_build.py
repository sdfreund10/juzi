from __future__ import annotations

from importlib import util as importlib_util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BUILD_SCRIPT = ROOT / "scripts" / "build_card_data.py"


def sample_entries() -> list:
    return [
        {
            "simplified": "百",
            "forms": [
                {
                    "traditional": "百",
                    "transcriptions": {"pinyin": "Bǎi"},
                    "meanings": ["surname Bai"],
                },
                {
                    "traditional": "百",
                    "transcriptions": {"pinyin": "bǎi"},
                    "meanings": ["hundred; numerous"],
                },
            ],
        },
        {
            "simplified": "看",
            "forms": [
                {
                    "traditional": "看",
                    "transcriptions": {"pinyin": "kān"},
                    "meanings": ["to look after"],
                },
                {
                    "traditional": "看",
                    "transcriptions": {"pinyin": "kàn"},
                    "meanings": ["to see; to look at"],
                },
            ],
        },
        {
            "simplified": "那",
            "forms": [
                {
                    "traditional": "那",
                    "transcriptions": {"pinyin": "nuó"},
                    "meanings": ["(archaic) many", "beautiful"],
                },
                {
                    "traditional": "那",
                    "transcriptions": {"pinyin": "nà"},
                    "meanings": ["(specifier) that; the; those"],
                },
            ],
        },
        {
            "simplified": "北京",
            "forms": [
                {
                    "traditional": "北京",
                    "transcriptions": {"pinyin": "Běi jīng"},
                    "meanings": ["Beijing", "capital of People's Republic of China"],
                },
            ],
        },
        {
            "simplified": "姓",
            "forms": [
                {
                    "traditional": "姓",
                    "transcriptions": {"pinyin": "xìng"},
                    "meanings": ["family name", "surname", "to be surnamed"],
                },
            ],
        },
    ]


def load_build_module():
    spec = importlib_util.spec_from_file_location("build_card_data", BUILD_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib_util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_build_cli(tmp_path: Path) -> list:
    import json

    raw = tmp_path / "raw"
    raw.mkdir()
    payload = json.dumps(sample_entries(), ensure_ascii=False)
    (raw / "1.json").write_text(payload, encoding="utf-8")
    out = tmp_path / "cards.json"
    args = ["--raw-dir", str(raw), "--out", str(out), "--levels", "1"]
    build = load_build_module()
    assert build.main(args) == 0
    return json.loads(out.read_text(encoding="utf-8"))
