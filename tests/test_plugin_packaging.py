"""Verify shared and Codex plugin installations outside the source checkout."""
import json
from pathlib import Path
import re
import shutil
import tempfile
import unittest
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SKILLS = {
    "project-guidelines", "code-quality-setup", "tdd-tidy-first", "deepen",
    "grill", "competitor-review", "contradiction-audit", "decision-questions",
    "moon-orchestration",
}
EXPLICIT_SKILLS = ("tdd-tidy-first", "deepen")


def bundle_files():
    return [
        ROOT / "README.md", ROOT / "AGENTS.md",
        *(path for directory in (".codex-plugin", "skills")
          for path in (ROOT / directory).rglob("*") if path.is_file()),
    ]


class PluginPackaging(unittest.TestCase):
    def test_manifest_and_marketplace_identify_the_bundle(self):
        plugin = json.loads((ROOT / ".codex-plugin/plugin.json").read_text())
        self.assertEqual(plugin["name"], "moondex")
        self.assertEqual(plugin["skills"], "./skills/")
        self.assertFalse({"hooks", "agents", "mcpServers", "apps"} & plugin.keys())
        self.assertTrue(set(plugin) <= {
            "name", "version", "description", "author", "homepage", "repository",
            "license", "keywords", "skills", "interface",
        })
        self.assertRegex(plugin["version"], r"^\d+\.\d+\.\d+$")
        names = set()
        for prompt in plugin["interface"]["defaultPrompt"]:
            match = re.match(r"\$moondex:([a-z-]+)\b", prompt)
            self.assertIsNotNone(match)
            names.add(match.group(1))
        self.assertEqual(names, SKILLS)
        marketplace_path = ROOT / ".codex-plugin/marketplace.json"
        marketplace = json.loads(marketplace_path.read_text())
        self.assertEqual(marketplace["name"], plugin["name"])
        self.assertEqual(len(marketplace["plugins"]), 1)
        entry = marketplace["plugins"][0]
        self.assertEqual(entry["name"], plugin["name"])
        self.assertEqual(entry["source"], {"source": "local", "path": "../"})
        self.assertEqual((marketplace_path.parent / entry["source"]["path"]).resolve(), ROOT)

    def assert_installed_skills(self, skills_directory):
        self.assertEqual({p.name for p in skills_directory.iterdir()}, SKILLS)
        self.assertEqual(
            {p.parent.name for p in skills_directory.glob("*/SKILL.md")}, SKILLS,
        )
        for name in sorted(SKILLS):
            with self.subTest(skill=name, installation=skills_directory):
                skill_directory = skills_directory / name
                source_directory = ROOT / "skills" / name
                source_files = {
                    p.relative_to(source_directory) for p in source_directory.rglob("*")
                    if p.is_file()
                }
                installed_files = {
                    p.relative_to(skill_directory) for p in skill_directory.rglob("*")
                    if p.is_file()
                }
                self.assertEqual(installed_files, source_files)
                for relative in source_files:
                    self.assertEqual(
                        (skill_directory / relative).read_bytes(),
                        (source_directory / relative).read_bytes(),
                    )
                text = (skill_directory / "SKILL.md").read_text(encoding="utf-8")
                frontmatter = re.match(r"\A---\n(.*?)\n---(?:\n|$)", text, re.DOTALL)
                self.assertIsNotNone(frontmatter, name)
                # The bundle uses single-line YAML scalars; no YAML dependency is needed.
                for key in ("name", "description"):
                    values = re.findall(rf"(?m)^{key}:[ \t]*([^\n]+)$", frontmatter[1])
                    self.assertEqual(len(values), 1, (name, key))
                    value = values[0].strip()
                    if value.startswith(('"', "'")):
                        self.assertEqual(value[-1], value[0], (name, key))
                        value = value[1:-1].strip()
                    self.assertTrue(value and not value.startswith("#"), (name, key))
                    if key == "name":
                        self.assertEqual(value, name)
                # References can contain links too. Every local link stays in its own skill.
                for document in skill_directory.rglob("*.md"):
                    content = document.read_text(encoding="utf-8")
                    links = re.findall(r"\]\(([^)]+)\)", content)
                    links += re.findall(r"(?m)^\s*\[[^\]]+\]:\s*(\S+)", content)
                    for link in links:
                        destination = link.split(maxsplit=1)[0].strip("<>")
                        parsed = urlsplit(destination)
                        if parsed.scheme in ("https", "http", "mailto"):
                            continue
                        self.assertFalse(parsed.scheme or parsed.netloc, link)
                        if not parsed.path:
                            continue
                        target = (document.parent / unquote(parsed.path)).resolve()
                        self.assertTrue(target.is_relative_to(skill_directory.resolve()), link)
                        self.assertTrue(target.is_file(), link)
                        self.assertTrue(target.read_bytes().strip(), link)
        for name in ("code-quality-setup", "tdd-tidy-first"):
            references = skills_directory / name / "references"
            self.assertEqual({p.name for p in references.iterdir()}, {
                "typescript.md", "python.md", "rust.md", "cpp.md",
            })
        for name in EXPLICIT_SKILLS:
            policy = skills_directory / name / "agents/openai.yaml"
            self.assertTrue(policy.is_file())
            self.assertRegex(policy.read_text(), r"(?m)^policy:\n  allow_implicit_invocation: false$")
        for name in sorted(SKILLS - set(EXPLICIT_SKILLS)):
            self.assertFalse((skills_directory / name / "agents/openai.yaml").exists(), name)

    def test_codex_plugin_installation_is_self_contained(self):
        with tempfile.TemporaryDirectory(prefix="moondex-plugin-") as temporary:
            installation = Path(temporary) / "unrelated path" / "moondex"
            shutil.copytree(ROOT / ".codex-plugin", installation / ".codex-plugin")
            shutil.copytree(ROOT / "skills", installation / "skills")
            plugin = json.loads((installation / ".codex-plugin/plugin.json").read_text())
            marketplace = json.loads((installation / ".codex-plugin/marketplace.json").read_text())
            plugin_root = (
                installation / ".codex-plugin" / marketplace["plugins"][0]["source"]["path"]
            ).resolve()
            self.assertEqual(plugin_root, installation.resolve())
            self.assert_installed_skills(plugin_root / plugin["skills"])

    def test_flat_shared_skill_installation_is_self_contained(self):
        with tempfile.TemporaryDirectory(prefix="moondex-shared-") as temporary:
            shared = Path(temporary) / "unrelated home" / ".agents" / "skills"
            for name in sorted(SKILLS):
                shutil.copytree(ROOT / "skills" / name, shared / name)
            self.assertFalse((shared.parent / ".codex-plugin").exists())
            self.assert_installed_skills(shared)

    def test_retired_skill_is_absent(self):
        for path in bundle_files():
            with self.subTest(path=path.relative_to(ROOT)):
                self.assertNotIn("deeper-prompt", str(path.relative_to(ROOT)))
                self.assertNotIn("deeper-prompt", path.read_text(encoding="utf-8"))
        self.assertFalse((ROOT / "skills/deeper-prompt").exists())

    def test_source_attributions_are_preserved(self):
        deepen_text = (ROOT / "skills/deepen/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Felix Rieseberg", deepen_text)
        for name in ("competitor-review", "contradiction-audit", "decision-questions"):
            text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("alexconia", text, name)

    def test_moon_orchestration_routes_tasks_and_preserves_approval_gates(self):
        text = (ROOT / "skills/moon-orchestration/SKILL.md").read_text(encoding="utf-8")
        sections = {}
        for section in text.split("\n## ")[1:]:
            heading, body = section.split("\n", 1)
            sections[heading] = body
        required = {
            "사용 조건 및 운영 원칙": (
                "/moon-orchestration", "$moondex:moon-orchestration",
                "멀티 에이전트 오케스트레이션", "PR 머지", "배포", "릴리스",
                "외부 게시", "외부 공개 액션은 반드시 사용자 최종 승인",
                "현재 호스트", "의존하지 않는다", "권장 보완 스킬",
            ),
            "작업 유형 분기": (
                "신규 기능", "리팩토링", "소규모 버그", "영향 분석",
                "설계·HTML 승인 게이트를 생략", "교차 리뷰 1회", "최종 승인 대기",
            ),
            "1단계 — 설계": (
                "deepen", "grill", "ASD-STE100", "영어", "한국어",
                "능동태", "한 문장 한 지시", "into", "visualize",
                "인터랙티브 HTML", "미설치 시", "전문가가 더 할 일",
                "원천 자료", "방법·도구", "외부 검증", "추천 답",
                "아키텍처", "흐름", "트레이드오프", "제외 범위", "검증 기준",
            ),
            "2단계 — HTML 승인 게이트 (하드 게이트)": (
                "사용자에게 제출", "명시적 승인", "구현에 착수하지 않는다",
                "코드 수정", "구현 워커 실행", "PR 생성", "금지",
                "조건부 동의는 승인이 아니다", "갱신한 뒤 다시 명시적 승인",
            ),
            "3단계 — 구현 · 검증": (
                "독립 워크트리", "git worktree", "구현 CLI", "실제 검증",
                "종료 코드", "푸시", "Draft PR", "자동 머지 금지",
                "Draft 상태로 유지", "사용자 최종 승인 없이 PR을 머지하지 않는다",
            ),
            "4단계 — 교차 리뷰": (
                "신규 기능 및 리팩토링", "구현과 다른 리뷰 CLI", "핵심 diff",
                "교차 리뷰 1회", "무한 리뷰 루프", "정확성", "보안", "회귀",
                "요구사항 누락", "재검증", "Draft PR URL", "테스트 명령·결과",
                "반영 사항", "사용자 최종 승인 대기",
            ),
        }
        for heading, terms in required.items():
            with self.subTest(section=heading):
                self.assertIn(heading, sections)
                for term in terms:
                    self.assertIn(term, sections[heading], (heading, term))

    def test_bundle_has_no_local_paths_or_harness_leaks(self):
        local_user_paths = re.compile(
            r"/Users/|/home/|[A-Z]:\\Users\\",
            re.IGNORECASE,
        )
        skill_harness_leaks = re.compile(
            r"\bsubagent_type\b|/loop\b|\bcode-mapper\b|"
            r"~/\.(?:codex|claude|gemini)/(?:skills|agents)/",
            re.IGNORECASE,
        )
        for path in bundle_files():
            with self.subTest(path=path.relative_to(ROOT)):
                text = path.read_text(encoding="utf-8")
                self.assertNotRegex(text, local_user_paths)
                if path.is_relative_to(ROOT / "skills"):
                    self.assertNotRegex(text, skill_harness_leaks)

    def test_bundle_has_no_retired_execution_dependencies(self):
        for name in ("agents", "hooks", "harness_core", "runtime", "legacy", "scripts"):
            self.assertFalse((ROOT / name).exists(), name)
        for path in bundle_files():
            with self.subTest(path=path.relative_to(ROOT)):
                text = path.read_text(encoding="utf-8")
                self.assertNotIn("<moondex-runtime>", text)
                self.assertNotIn("python3 -m harness_core", text)
                self.assertNotRegex(text, r"\$moondex:(execute|harness|pr-converge|self-improve|handoff|idea-workshop|code-mapper|git-worktree|adversarial-review)\b")


if __name__ == "__main__":
    unittest.main()
