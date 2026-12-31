# Moondex

Claude · Codex · agy 멀티 에이전트 공용 스킬 팩 (Codex 플러그인 지원 포함).
총 9개 스킬(코딩·품질 3개, 사고·계획·검토 5개, 오케스트레이션 1개)을 필요한 작업에 독립적으로 사용합니다.
실행기, 자동 훅, 글로벌 설정이나 고정 리뷰 파이프라인을 요구하지 않습니다. 교차 리뷰는 `moon-orchestration` 사용 시 신규 기능·리팩토링에 한해 1회 수행합니다.

| 구분 | 스킬 | 역할 |
|---|---|---|
| 코딩·품질 | `project-guidelines` | 기존 규칙을 보존하며 프로젝트의 코딩·검증 지침 병합 |
| 코딩·품질 | `code-quality-setup` | 기존 lint·타입 검사 보완과 자동 검사로 잡지 못하는 리뷰 기준 작성 |
| 코딩·품질 | `tdd-tidy-first` | 선택형 TDD·Tidy First 지침 설치 또는 `go`로 계획된 테스트 하나 실행 |
| 사고·계획·검토 | `deepen` | 원천 자료·방법·외부 검증을 짚어 작업 프롬프트 심화 |
| 사고·계획·검토 | `grill` | 대화형 질문 라운드로 요구사항과 결정 확정 |
| 사고·계획·검토 | `competitor-review` | 약한 가정 3개, 붕괴 방식, 조기 경고 신호와 중단 기준 검토 |
| 사고·계획·검토 | `contradiction-audit` | 두 주장을 인용해 문서의 모순과 선택 비용 제시 |
| 사고·계획·검토 | `decision-questions` | 결론 대신 결정 전에 스스로 답할 질문 10개 제시 |
| 오케스트레이션 | `moon-orchestration` | 작업 분기·모델 티어 배정, HTML 설계 승인, 독립 구현·검증·Draft PR과 교차 리뷰 조율 |

## 사용

공용 설치에서는 각 에이전트가 지원하는 스킬 호출 방식으로 선택합니다.
`/deepen <작업>`, `/grill <계획>`처럼 요청하거나, “이 계획의 약한 가정 검토”,
“이 문서의 모순 찾아줘”, “결정 전에 답할 질문만 줘”처럼 자연어로 요청할 수 있습니다.
슬래시 명령의 등록·해석과 스킬 탐색은 호스트에 따라 다릅니다.

Codex 플러그인 설치 후에는 9개 모두 다음 이름으로 호출합니다.

```text
$moondex:project-guidelines 이 프로젝트의 AGENTS.md에 코딩·검증 지침을 적용해줘
$moondex:code-quality-setup 기존 검사 설정을 보존하며 코드 품질 규칙을 설정해줘
$moondex:tdd-tidy-first 이 프로젝트에 맞춰 AGENTS.md에 TDD와 Tidy First 지침을 적용해줘
$moondex:deepen 이 작업을 더 깊이 있게 수행할 프롬프트로 재작성해줘
$moondex:grill 이 계획의 요구사항을 인터뷰로 확정해줘
$moondex:competitor-review 이 계획의 약한 가정 3개와 중단 기준을 검토해줘
$moondex:contradiction-audit 이 설계 문서의 모순을 찾아줘
$moondex:decision-questions 이 결정을 내리기 전에 답할 질문 10개를 만들어줘
$moondex:moon-orchestration 이 작업의 설계 승인부터 구현·검증·Draft PR과 교차 리뷰까지 조율해줘
```

`project-guidelines`는 요청한 로컬 지침 파일을 작성·병합합니다.
`code-quality-setup`은 언어와 기존 도구를 조사해 검사 설정을 보완하고 자동 검사와
리뷰 판단을 구분합니다. TS·Python·Rust·C++ 중 필요한 참고 파일만 읽으며,
기존 코드의 일괄 수정은 기본 범위에 포함하지 않습니다. 설정 후에는 프로젝트에
남긴 지침과 검사 명령을 사용하므로 매 작업마다 두 스킬을 다시 호출할 필요는 없습니다.

`tdd-tidy-first`와 `deepen`은 명시 선택 전용입니다. 각각의 `agents/openai.yaml`에
`allow_implicit_invocation: false`를 선언하며, 다른 스킬의 기본 절차를 덮어쓰지 않습니다.
이 정책의 집행 여부는 호스트에 달려 있습니다.

`tdd-tidy-first`의 지침 설치는 로컬 `AGENTS.md`만 병합하며 제품 코드·테스트·`plan.md`를
생성하지 않습니다. 적용된 프로젝트에서 `go`라고 하면 `plan.md`의 첫 미완료 테스트
하나를 Red → Green → Refactor로 처리합니다. 계획이나 다음 테스트가 없으면 구현하지
않습니다. 각 단계에서는 장시간 테스트를 제외한 전체 테스트를 실행하고 제외 범위를
보고합니다. 커밋 전에는 장시간 테스트까지 모두 통과하고 컴파일러·린터 경고와 오류를
해소해야 합니다. 구조 변경과 동작 변경을 분리하며 자동 커밋·push·배포 권한을 부여하지
않습니다. 언어별 관용구는 자체 `references/`에서 필요한 것만 읽습니다.

`deepen`은 Felix Rieseberg의 “How to be more ambitious: A tutorial for humans with
models” 중 Depth 메타 프롬프트를 바탕으로 합니다. 전문가가 더 할 일, 원천 자료,
구체적인 방법·도구, 외부 검증 수단을 짚고 재작성한 프롬프트를 대화로 제안합니다.
호출만으로 작업을 실행하거나 파일을 저장하지 않으며 사용자가 사용·수정·거절을
결정합니다. 이어서 `grill`로 범위를 쳐내고 확정할 수 있으며, 두 스킬은 단독 사용도 가능합니다.

`grill`은 대화형 세션에서만 실행합니다. 선행 결정이 확정되어 지금 물을 수 있는 질문
집합인 frontier를 라운드마다 번호·추천 답과 함께 묻습니다. 코드·파일·이력에서 확인할
사실은 직접 조사하고 사용자에게는 결정을 묻습니다. 마지막에는 제외 범위를 포함한
5~8줄 요약을 단독으로 제시하고, 바로 다음 응답의 명시적인 `yes` 또는 `네`로만
확정합니다. 라운드 답변이나 조건부 동의는 최종 승인이 아니며, 승인 전 후속 작업을 시작하지 않습니다.

`competitor-review`는 가장 약한 가정과 중단 기준을 검토하고, 가장 먼저 검증할 가정과
저비용 검증 방법을 제시합니다. `contradiction-audit`는 원문 인용으로 모순을 입증하고
어느 주장을 버릴지 선택지를 줍니다. `decision-questions`는 질문과 그 중요성을 제시하며
답이나 결론을 대신 내리지 않습니다. 이 세 스킬은 alexconia의 X 게시물 프롬프트
아이디어를 바탕으로 하며, 개인 정보 대신 범용 공개 예시를 포함한 독립 문서입니다.
특정 에이전트의 하네스나 다른 스킬 설치에 의존하지 않습니다.

`moon-orchestration`은 `/moon-orchestration`, `$moondex:moon-orchestration` 또는
멀티 에이전트 오케스트레이션 작업에서 사용합니다. 신규 기능·구조 설계는
`deepen`(사용자 명시 선택·동의 시) → `grill` → ASD-STE100 원칙의 영어 설계 초안·한국어 번역 →
`into` + `visualize`의 인터랙티브 HTML 설계 문서 순으로 진행합니다.
`into`와 `visualize`는 이 팩에 포함되지 않은 선택적 외부 스킬이며, 권장 보완 스킬이
미설치된 경우에는 자체 대체 절차를 사용합니다.

실행 환경에 따라 **Hide(`hide mission`) → Orca(3계층 위임) → 순수 로컬 CLI 폴백** 순으로
워커 실행을 분기합니다. Hide 환경에서는 코드 구현·리팩토링·다중 작업 시 별도 중간
오케스트레이터 없이 작업 스레드·세션이 직접 `hide mission` 지휘자(Conductor)로 동작하며,
`scope: pr`을 유지한 채 `hide agent spawn --parent here --kind <codex|claude> --model <id> --effort <level>`로
`codex` 구현 워커(`--agent-id`)와 `claude` 교차 리뷰 체커(`--reviewer`)를 조율합니다.
지휘자는 직접 구현 파일을 수정하지 않으며 모델 티어와 설계·공개·최종 승인 게이트를 유지합니다.
대화형 설계·인터뷰는 직접 대화로 진행하고 대규모 조사·병렬 탐색에만 선택적으로 `hide mission`을
사용하며, 실행 인계 계획은 작업 단계(노드)·의존성(`depends_on`)·CLI·티어·검증 기준(`criteria`)을
갖춘 미션 노드 형식으로 작성합니다.

Orca 환경에서는 기존 3계층 역할 분담을 유지합니다. 상위 봇(접수·브리핑·전달 창구)은 요청 접수,
대상 저장소의 워크트리 오케스트레이터 실행, 최종 결과 수신·보고만 담당하며 하위 구현·리뷰 워커를
직접 다루지 않습니다. 워크트리 오케스트레이터는 작업 분기·설계·티어 배정·검증 및 리뷰를 조율하며
직접 구현 파일을 수정하지 않습니다. 하위 실행·리뷰 워커는 위임된 구현·테스트·검증 또는 교차 리뷰를
수행하고 오케스트레이터에 보고합니다. Orca 환경에서는 반드시
`orca orchestration worker-start --agent <codex|claude> --model <id> --effort <level>`로
감독 워커에 위임합니다. 구현은 `--agent codex`, 교차 리뷰는 `--agent claude`를 사용하며,
`--environment local --worktree current`와 `--spec` 또는 `--spec-file`로 범위를 전달합니다.
터미널에서 `codex exec`, `claude` 등 구현·리뷰 CLI를 직접 호출하는 것은 금지합니다.
질문·에스컬레이션·완료(`worker_done`)는 Orca 오케스트레이션 메일로 조율하고 모든 하위 워커가
정산(settled)된 뒤 결과를 종합 보고합니다. 중요 리뷰 이슈의 수정·재검증도 구현 워커에 위임합니다.
Hide·Orca 런타임이 없는 순수 로컬 CLI 환경에서만 직접 구현·리뷰 CLI를 호출하는 예외 폴백을 사용합니다.
Hide·Orca 환경에서는 직접 호출 폴백을 임의로 선택하지 않으며, 특정 런타임·훅·글로벌 설정은 필수가 아닙니다.

오케스트레이터는 난이도·위험도에 따라 작업별 Light(문서·설정·보일러플레이트·단순 테스트),
Standard(기본: 일반 기능 구현·일반 PR 교차 리뷰), Deep(핵심 아키텍처 설계·보안/ACL/동시성 로직·
복잡한 디버깅·대규모 리팩토링·중요 PR 리뷰)을 직접 배정합니다.
설계 계획과 인터랙티브 HTML의 각 작업(Phase/Task)에 권장 **[실행 CLI · 티어]**를 표기하며,
소유자가 설계·HTML 승인 시 함께 검토·조정하고 승인합니다. 배정 변경 시 문서를 갱신하고 다시 승인받습니다.
모델 ID나 특정 벤더 모델명은 스킬에 하드코딩하지 않습니다. 실행 시점에 호스트 로컬 매핑
(전역 메모리 또는 CLI 설정 등)을 참조해 실제 모델·추론 강도 플래그로 변환하고 구현·리뷰 CLI에
적용합니다. 특정 글로벌 설정은 필수가 아니며, 매핑이 없으면 사용 가능한 모델·옵션을 확인해 명시합니다.
Hide에서는 변환된 모델 ID와 추론 강도를 미션 노드와 `hide agent spawn --parent here --kind <codex|claude> --model <id> --effort <level>`로 전달하고,
Orca에서는 `--model <id> --effort <level>`로 함께 전달하며,
순수 로컬 CLI 폴백에서는 해당 CLI의 모델·추론 강도 플래그로 전달합니다.
HTML 문서에 대한 명시적 설계 승인 전에는 코드 수정·구현 워커 실행·PR 생성에 착수하지
않습니다. 수정 요청이나 조건부 동의는 문서를 갱신한 뒤 다시 승인받습니다.

리팩토링은 탐색·영향 분석 후 독립 워크트리 구현·검증으로 진행하며, 공개 API 변경이나
모듈 경계 이동처럼 구조 변경이 크면 설계 게이트를 추가합니다. 소규모 버그·명확한 단순 변경은
설계 게이트를 생략하고 필요한 범위만 검증해 보고하거나 Draft PR을 생성합니다. 구현 CLI로
작업하고 실제 검증 결과를 확인한 뒤 허용된 범위에서 푸시·Draft PR을 생성합니다.
외부 공개 저장소로의 푸시·PR 생성은 사전 **공개 승인**을 받으며, 소규모 변경의 Draft PR도
동일한 규칙을 따릅니다. 신규 기능과 리팩토링은 다른 리뷰 CLI로 교차 리뷰를 1회 수행하고
중요 이슈 반영 후 재검증합니다. PR은 Draft로 유지하며 자동 머지하지 않습니다. 결과를
보고하고 **사용자 최종 승인**을 기다립니다. PR 머지·배포·릴리스·외부 게시는 반드시
최종 승인을 받은 뒤에만 수행합니다.

## 설치

### 공용 멀티 에이전트 설치

여러 에이전트가 공용으로 쓰는 `~/.agents/skills/` 디렉터리에 각 스킬 디렉터리를
심볼릭 링크하거나 복사합니다. 아래 명령은 저장소 루트에서 실행합니다.

```bash
mkdir -p ~/.agents/skills
for skill in project-guidelines code-quality-setup tdd-tidy-first deepen grill competitor-review contradiction-audit decision-questions moon-orchestration; do
  ln -sfn "$PWD/skills/$skill" "$HOME/.agents/skills/$skill"
done
```

복사 설치로 갱신할 때는 중첩 복사를 막기 위해 기존 대상 디렉터리를 지운 뒤 복사합니다
(`rm -rf "$HOME/.agents/skills/$skill" && cp -R "$PWD/skills/$skill" "$HOME/.agents/skills/$skill"`).
`~/.agents/skills/moondex/skills/`처럼 중첩하지 않고 `<스킬 루트>/<스킬명>/SKILL.md`로 배치하며,
`SKILL.md`만 옮기지 말고 `references/`와 `agents/openai.yaml`을 포함한 각 디렉터리 전체를 유지하세요.

호스트별 기본 스킬 탐색 경로가 다르면 해당 호스트 경로에 동일하게 링크하거나 복사합니다.

| 호스트 | 기본 스킬 경로 예시 |
|---|---|
| 공용 디렉터리 | `~/.agents/skills/<스킬명>` |
| Claude Code | `~/.claude/skills/<스킬명>` (또는 프로젝트 `.claude/skills/<스킬명>`) |
| Codex | `~/.agents/skills/<스킬명>` 또는 `~/.codex/skills/<스킬명>` |
| Antigravity (agy) | `~/.agents/skills/<스킬명>` 또는 `~/.gemini/skills/<스킬명>` |

심볼릭 링크 설치는 원본 체크아웃을 유지해야 합니다. 설치만으로 프로젝트나 글로벌 `AGENTS.md`에 규칙이 추가되지는 않습니다.

### Codex 플러그인 설치

Codex의 플러그인 설치 화면에서 이 저장소의 `.codex-plugin/marketplace.json`을
marketplace로 등록하고 `moondex`를 설치·활성화합니다. `source.path: "../"`는
marketplace 파일이 있는 `.codex-plugin/`을 기준으로 현재 플러그인 루트를 가리킵니다.
기존 설치본은 v0.10.0으로 갱신해야 9개 스킬 구성이 반영됩니다.

## 구성

```text
.codex-plugin/
├── plugin.json
└── marketplace.json
skills/
├── project-guidelines/SKILL.md
├── code-quality-setup/
│   ├── SKILL.md
│   └── references/{typescript,python,rust,cpp}.md
├── tdd-tidy-first/
│   ├── SKILL.md
│   ├── agents/openai.yaml
│   └── references/{typescript,python,rust,cpp}.md
├── deepen/
│   ├── SKILL.md
│   └── agents/openai.yaml
├── grill/SKILL.md
├── competitor-review/SKILL.md
├── contradiction-audit/SKILL.md
├── decision-questions/SKILL.md
└── moon-orchestration/SKILL.md
```

## 개발 검증

외부 Python 패키지 없이 실행합니다.

```bash
python3 -m json.tool .codex-plugin/plugin.json >/dev/null
python3 -m json.tool .codex-plugin/marketplace.json >/dev/null
python3 -m unittest discover -s tests -v
git diff --check
```

검사는 공용 개별 복사와 Codex 플러그인 배치에서 9개 스킬의 탐색, frontmatter,
참고 파일·상대 링크, 명시 호출 정책, 출처 보존과 로컬 경로·하네스 의존성 유입을 확인합니다.
`moon-orchestration`의 작업 분기, 설계·HTML 하드 승인 게이트, 워크트리·Draft PR,
자동 머지 금지, 교차 리뷰 1회와 사용자 최종 승인 규칙도 확인합니다.
작업별 Light/Standard/Deep 기준, 모델 ID 비하드코딩과 호스트 로컬 매핑 참조,
설계·HTML의 [실행 CLI · 티어] 검토·조정·승인 및 구현·리뷰 적용 연결도 검사합니다.
Hide 환경의 `hide mission` 직접 지휘자(Conductor)·`scope: pr`·미션 노드 인계 형식과
Orca 환경의 3계층 역할 분담·`orca orchestration worker-start` 위임,
`--model`·`--effort` 연결, 터미널 직접 호출 금지, Hide·Orca 미설치 순수 로컬 CLI 폴백 구분,
리뷰 이슈 수정 위임과 하위 워커 정산 규칙의 문서 정합성도 검사합니다.
패키징 검사는 파일 가용성을 확인하며 실제 호스트의 정책 집행이나 미래 모델의 지침
준수까지 보증하지 않습니다.

MIT 라이선스이며 참고 원문의 출처는 해당 스킬에 표시되어 있습니다.
