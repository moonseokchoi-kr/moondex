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

        def section_by_prefix(prefix):
            matches = [body for heading, body in sections.items() if heading.startswith(prefix)]
            self.assertEqual(len(matches), 1, (prefix, list(sections)))
            return matches[0]

        required = {
            "사용 조건": (
                "/moon-orchestration", "$moondex:moon-orchestration",
                "멀티 에이전트 오케스트레이션", "푸시", "PR 생성", "공개 승인",
                "PR 머지", "사용자 최종 승인", "의존하지 않는다", "권장 보완 스킬",
            ),
            "작업 유형 분기": (
                "신규 기능", "리팩토링", "소규모 버그", "영향 분석",
                "설계·HTML 승인 게이트를 생략", "공개 승인", "자동 머지 금지",
                "교차 리뷰 1회", "최종 승인 대기",
            ),
            "1단계": (
                "deepen", "명시 선택", "grill", "ASD-STE100", "한국어",
                "능동태", "into", "visualize", "인터랙티브 HTML", "미설치 시",
                "전문가가 더 할 일", "원천 자료", "방법·도구", "외부 검증",
                "제외 범위", "검증 기준",
            ),
            "2단계": (
                "사용자에게 제출", "명시적 승인", "구현에 착수하지 않는다",
                "코드 수정", "구현 워커 실행", "PR 생성", "조건부 동의",
                "다시 명시적 승인",
            ),
            "3단계": (
                "독립 워크트리", "git worktree", "구현 CLI", "실제 검증",
                "푸시", "공개 승인", "Draft PR", "자동 머지 금지", "Draft 상태",
            ),
            "4단계": (
                "신규 기능 및 리팩토링", "리뷰 CLI", "핵심 diff",
                "교차 리뷰 1회", "무한 리뷰 루프", "재검증",
                "Draft PR URL", "사용자 최종 승인 대기", "사용자 최종 승인",
            ),
        }
        for prefix, terms in required.items():
            with self.subTest(section=prefix):
                body = section_by_prefix(prefix)
                for term in terms:
                    self.assertIn(term, body, (prefix, term))

    def test_moon_orchestration_assigns_model_tiers_by_difficulty_and_risk(self):
        text = (ROOT / "skills/moon-orchestration/SKILL.md").read_text(encoding="utf-8")
        sections = dict(section.split("\n", 1) for section in text.split("\n## ")[1:])
        routing = sections["작업별 모델 티어 배정 (Model Tier Routing)"]
        for term in (
            "오케스트레이터", "계획", "작업을 분할", "난이도·위험도", "직접 배정",
            "모든 태스크에 최상위 모델을 일괄 사용하지 않는다",
            "특정 벤더 모델명", "스냅샷 모델 ID", "예시로도 하드코딩하지 않는다",
            "실행 시점", "호스트 로컬 매핑", "전역 메모리", "CLI 설정",
            "실제 모델·추론 강도 플래그로 변환", "필수 의존성이 아니다",
            "로컬 매핑이 없거나", "승인된 배정을 임의로 대체하지 않는다",
        ):
            with self.subTest(term=term):
                self.assertIn(term, routing)
        criteria = {
            "Light": ("문서", "설정", "보일러플레이트", "단순 테스트"),
            "Standard (기본)": ("일반 기능 구현", "일반 PR 교차 리뷰"),
            "Deep": (
                "핵심 아키텍처 설계", "보안/ACL/동시성 로직", "복잡한 디버깅",
                "대규모 리팩토링", "중요 PR 리뷰",
            ),
        }
        for tier, terms in criteria.items():
            with self.subTest(tier=tier):
                row = re.search(rf"(?m)^\| {re.escape(tier)} \| ([^\n]+) \|$", routing)
                self.assertIsNotNone(row, tier)
                for term in terms:
                    self.assertIn(term, row[1])

    def test_moon_orchestration_connects_tiers_to_all_four_stages(self):
        text = (ROOT / "skills/moon-orchestration/SKILL.md").read_text(encoding="utf-8")
        sections = dict(section.split("\n", 1) for section in text.split("\n## ")[1:])
        required = {
            "1단계 — 설계": (
                "설계 계획", "인터랙티브 HTML 설계 문서", "각 작업(Phase/Task)",
                "[실행 CLI · 티어]", "배정 근거", "구현 작업과 교차 리뷰 작업",
            ),
            "2단계 — HTML 승인 게이트 (하드 게이트)": (
                "소유자", "각 작업", "[실행 CLI · 티어]", "설계와 함께 검토·조정하고 승인",
                "티어 배정 변경", "다시 명시적 승인",
            ),
            "3단계 — 구현 · 검증": (
                "각 작업에 배정된 티어", "실행 시점의 호스트 로컬 매핑으로 변환",
                "실제 모델·추론 강도 플래그를 구현 CLI 호출에 적용",
            ),
            "4단계 — 교차 리뷰": (
                "리뷰 작업에 배정된 티어", "일반 PR 교차 리뷰는 Standard",
                "중요 PR 리뷰는 Deep", "실행 시점의 호스트 로컬 매핑으로 변환",
                "실제 모델·추론 강도 플래그를 리뷰 CLI 호출에 적용",
            ),
        }
        for heading, terms in required.items():
            with self.subTest(stage=heading):
                for term in terms:
                    self.assertIn(term, sections[heading])

    def test_moon_orchestration_defines_roles_and_conditional_worker_routing(self):
        text = (ROOT / "skills/moon-orchestration/SKILL.md").read_text(encoding="utf-8")
        sections = dict(section.split("\n", 1) for section in text.split("\n## ")[1:])
        roles = sections["호스트별 역할 분담 및 워커 실행"]
        for term in (
            "Hide 환경 (`hide mission` 기본)",
            "별도 중간 오케스트레이터를 두지 않고",
            "직접 `hide mission` 지휘자(Conductor)",
            "hide mission create --scope pr",
            "scope: pr",
            "대화형 설계는 미션 대신 직접 대화로 진행",
            "대규모 조사·병렬 탐색",
            "선택적으로 `hide mission`을 사용",
            "미션 노드 형식",
            "`depends_on`",
            "`criteria`",
            "--agent-id",
            "--reviewer",
            "hide letter send",
            "hide mission record",
            "상위 봇(접수·브리핑·전달 창구)", "최종 결과를 수신·보고",
            "하위 구현·리뷰 워커를 직접 다루지 않는다", "워크트리 오케스트레이터",
            "직접 구현 파일을 수정하지 않는다", "하위 실행·리뷰 워커",
            "구현·테스트·검증 또는 교차 리뷰", "Orca 환경의 기본 규칙",
            "반드시 `orca orchestration worker-start`", "터미널에서 `codex exec`, `claude`",
            "직접 호출하는 것은 금지", "--environment local --worktree current",
            "`--spec` 또는 `--spec-file`", "질문·에스컬레이션·완료(`worker_done`)",
            "Orca 오케스트레이션 메일", "모든 하위 워커", "정산(settled)된 뒤",
            "순수 로컬 CLI 환경 폴백", "Hide·Orca 런타임이 없는 환경에 한해",
            "호스트 로컬 매핑의 모델·추론 강도 플래그",
            "Hide·Orca 환경에서는 터미널 직접 호출 폴백을 임의로 선택하지 않는다",
            "특정 런타임·훅·글로벌 설정을 필수 의존성으로 만들지 않는다",
        ):
            with self.subTest(term=term):
                self.assertIn(term, roles)
        for kind, intent_suffix in (("codex", ""), ("claude", ":review")):
            self.assertIn(
                f"hide agent spawn --parent here --name <{'task' if kind == 'codex' else 'review'}> "
                f"--intent <mission-id>:<node-key>{intent_suffix} "
                f"--kind {kind} --model <id> --effort <level> --brief-file <brief-path>",
                roles,
            )
        for agent in ("codex", "claude"):
            self.assertIn(
                f"orca orchestration worker-start --agent {agent} "
                "--model <id> --effort <level> --environment local "
                "--worktree current --spec-file <spec-path>",
                roles,
            )

    def test_moon_orchestration_connects_worker_routing_to_tiers_and_execution(self):
        text = (ROOT / "skills/moon-orchestration/SKILL.md").read_text(encoding="utf-8")
        sections = dict(section.split("\n", 1) for section in text.split("\n## ")[1:])
        routing = sections["작업별 모델 티어 배정 (Model Tier Routing)"]
        for term in (
            "호스트 로컬 매핑",
            "Hide 환경",
            "hide agent spawn --parent here --kind <codex|claude> --model <id> --effort <level>",
            "Orca 환경",
            "orca orchestration worker-start --agent <codex|claude> --model <id> --effort <level>",
            "`--effort`는 `--model`과 함께 전달",
            "Hide·Orca 런타임이 없는 순수 로컬 CLI 폴백",
        ):
            self.assertIn(term, routing)
        design = sections["1단계 — 설계"]
        for term in (
            "Hide 환경", "대화형 설계·인터뷰를 직접 진행", "대규모 조사·병렬 탐색",
            "선택적으로 `hide mission`", "미션 노드 형식", "`depends_on`", "`criteria`",
        ):
            self.assertIn(term, design)
        gate = sections["2단계 — HTML 승인 게이트 (하드 게이트)"]
        self.assertIn("hide mission start", gate)
        for heading, agent, bind_flag in (
            ("3단계 — 구현 · 검증", "codex", "--agent-id"),
            ("4단계 — 교차 리뷰", "claude", "--reviewer"),
        ):
            with self.subTest(stage=heading):
                body = sections[heading]
                for term in (
                    "위임", "Hide 환경", "Orca 환경", "호스트 로컬 매핑으로 변환",
                    f"--kind {agent} --model <id> --effort <level>",
                    bind_flag,
                    f"orca orchestration worker-start --agent {agent} --model <id> --effort <level>",
                    "--environment local --worktree current --spec-file <spec-path>",
                    "`--spec`", "`--effort`는 `--model`과 함께 전달",
                    "Hide·Orca 런타임이 없는 순수 로컬 CLI 폴백에서만",
                ):
                    self.assertIn(term, body)
        implementation = sections["3단계 — 구현 · 검증"]
        self.assertIn("직접 구현 파일을 수정하지 않는다", implementation)
        self.assertIn("hide mission create --scope pr", implementation)
        self.assertIn("scope: pr", implementation)
        review = sections["4단계 — 교차 리뷰"]
        fixes = review.split("\n2. ", 1)[1].split("\n3. ", 1)[0]
        for term in (
            "중요 이슈의 수정 역시 구현 워커", "위임",
            "hide letter send", "hide mission record",
            "orca orchestration worker-start --agent codex --model <id> --effort <level>",
            "재검증", "모든 하위 워커가 정산(settled)된 뒤",
        ):
            self.assertIn(term, fixes)

    def test_worker_routing_documentation_stays_aligned(self):
        for name in ("README.md", "AGENTS.md"):
            with self.subTest(document=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                for term in (
                    "hide mission", "Conductor", "scope: pr",
                    "hide agent spawn --parent here --kind <codex|claude> --model <id> --effort <level>",
                    "--agent-id", "--reviewer", "depends_on", "criteria",
                    "orca orchestration worker-start --agent <codex|claude> --model <id> --effort <level>",
                    "--agent codex", "--agent claude", "--environment local --worktree current",
                    "--spec", "--spec-file", "codex exec", "worker_done", "settled",
                ):
                    self.assertIn(term, text)
                if name == "README.md":
                    for term in (
                        "별도 중간", "오케스트레이터 없이", "대화형 설계·인터뷰",
                        "대규모 조사·병렬 탐색", "미션 노드 형식",
                        "3계층", "상위 봇", "워크트리 오케스트레이터", "하위 실행·리뷰 워커",
                        "직접 구현 파일을 수정하지 않습니다", "직접 호출하는 것은 금지",
                        "Hide·Orca 런타임이 없는 순수 로컬 CLI 환경에서만", "예외 폴백",
                        "호스트 로컬 매핑", "함께 전달", "수정·재검증도 구현 워커에 위임",
                    ):
                        self.assertIn(term, text)
                    validation = text.split("## 개발 검증\n", 1)[1]
                    for term in ("hide mission", "scope: pr", "3계층", "터미널 직접 호출 금지", "로컬 CLI 폴백", "--effort"):
                        self.assertIn(term, validation)
                else:
                    for term in (
                        "without an", "intermediate orchestrator", "interactive design",
                        "heavy research or parallel exploration", "mission-node format",
                        "hide letter send", "hide mission record",
                        "three role layers", "intake/briefing/relay bot", "worktree orchestrator",
                        "does not manage implementation/review workers directly",
                        "does not edit implementation files directly", "prohibited in Orca",
                        "Only in a non-Hide, non-Orca pure local CLI environment", "fallback",
                        "host-local model/reasoning flags", "`--model` and `--effort` together",
                        "review fixes and revalidation to implementation workers",
                    ):
                        self.assertIn(term, text)

    def test_moon_orchestration_has_no_hardcoded_vendor_or_snapshot_models(self):
        text = (ROOT / "skills/moon-orchestration/SKILL.md").read_text(encoding="utf-8")
        self.assertNotRegex(
            text,
            re.compile(r"\b(?:gpt|gemini|claude)-[\w.-]+|\b(?:sonnet|opus|haiku)\b", re.IGNORECASE),
        )

    def test_model_tier_documentation_stays_aligned(self):
        for name in ("README.md", "AGENTS.md"):
            with self.subTest(document=name):
                text = (ROOT / name).read_text(encoding="utf-8")
                for term in ("Light", "Standard", "Deep", "[실행 CLI · 티어]", "HTML"):
                    self.assertIn(term, text)
                if name == "README.md":
                    for term in ("하드코딩하지 않습니다", "호스트 로컬 매핑", "검토·조정", "승인"):
                        self.assertIn(term, text)
                else:
                    for term in ("Do not hardcode model IDs", "host-local", "review, adjust, and approve"):
                        self.assertIn(term, text)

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
