---
name: moon-orchestration
description: "작업 유형에 맞춰 멀티 에이전트 설계·구현·검증·교차 리뷰를 조율하고 사용자 승인에서 멈춘다. `/moon-orchestration`, `$moondex:moon-orchestration` 또는 멀티 에이전트 오케스트레이션 작업에 사용한다."
---

# moon-orchestration — 설계부터 최종 승인까지 조율하기

작업의 크기와 불확실성에 맞춰 절차를 선택한다. **설계 승인**, **공개 승인**, **최종 승인**을 구분한다.

## 사용 조건 및 운영 원칙

- 명시적 호출(`/moon-orchestration`, `$moondex:moon-orchestration`) 또는 멀티 에이전트 오케스트레이션 작업 시 사용한다.
- 대상 프로젝트의 규칙과 사용자가 정한 범위·권한을 먼저 확인한다. 위임할 때도 같은 제약과 완료 기준을 전달한다.
- 외부 공개 액션은 승인 경계를 구분한다. **외부 공개 저장소로의 푸시·PR 생성**은 사전 **공개 승인**을 받고, **PR 머지·배포·릴리스·외부 게시**는 반드시 **사용자 최종 승인**을 받는다. 설계 승인은 공개 승인이나 최종 승인이 아니다.
- 특정 오케스트레이션 런타임·훅·글로벌 설정에 의존하지 않는다. 현재 호스트가 제공하는 도구와 CLI를 유연하게 활용한다.
- `deepen`, `grill`, `into`, `visualize`는 권장 보완 스킬이며 필수 설치 항목이 아니다. 없으면 아래 대체 절차를 직접 수행한다. 다른 스킬의 명시 선택·승인 규칙을 보존한다.
- 필요한 CLI나 권한이 없으면 해당 단계를 미완료로 보고한다. 검증·리뷰·PR 생성을 수행했다고 가정하지 않는다.

## 호스트별 역할 분담 및 워커 실행

실행 환경에 따라 **Hide(`hide mission`) → Orca(3계층 위임) → 순수 로컬 CLI 폴백** 순으로 워커 실행 방식을 선택한다. 어느 환경에서든 오케스트레이터·지휘자는 직접 구현 파일을 수정하지 않으며, 실제 파일 수정과 교차 리뷰는 실행·리뷰 에이전트에 위임한다. 이 조건부 규칙은 특정 런타임·훅·글로벌 설정을 필수 의존성으로 만들지 않는다.

### Hide 환경 (`hide mission` 기본)

- **작업 스레드·세션 지휘자(Conductor)**: 코드 구현·리팩토링·다중 작업에서는 별도 중간 오케스트레이터를 두지 않고, 작업 스레드 또는 세션이 직접 `hide mission` 지휘자(Conductor)로 동작한다. 지휘자는 직접 구현 파일을 수정하지 않으며 `hide mission create --scope pr`, `hide mission plan`, `hide mission start`를 거쳐 `codex` 구현 워커와 `claude` 교차 리뷰 체커를 조율한다.
- **미션 범위 및 게이트 유지**: 미션 범위는 기본 `scope: pr`로 두어 자동 머지를 방지하고, 작업별 모델 티어(`Light`/`Standard`/`Deep`)와 설계·공개·최종 승인 게이트를 그대로 유지한다.
- **대화형 설계와 선택적 미션**: 아이디어 구체화·요구사항 인터뷰(`deepen`/`grill`) 같은 대화형 설계는 미션 대신 직접 대화로 진행하고, 대규모 조사·병렬 탐색처럼 무거운 작업에만 선택적으로 `hide mission`을 사용한다. 실행 단계로 인계할 구현 계획은 지휘자가 바로 미션으로 옮길 수 있도록 작업 단계(노드), 의존성(`depends_on`), 권장 CLI·티어, 검증 기준(`criteria`)을 갖춘 **미션 노드 형식**으로 작성한다.
- **워커·체커 실행 및 바인딩**: 아래 `<id>`와 `<level>`은 승인된 티어의 호스트 로컬 매핑으로 해석한 값이며, 원격 연결 기기가 필요한 `pr` 변경 노드는 `--device <device-id>`를 함께 지정할 수 있다. 지휘자는 구현 워커(`--agent-id`)와 교차 리뷰 체커(`--reviewer`)를 미션 노드에 바인딩하고 레터(`hide letter send`)와 검증 기록(`hide mission record`)으로 조율한다.

```text
hide agent spawn --parent here --name <task> --intent <mission-id>:<node-key> --kind codex --model <id> --effort <level> --brief-file <brief-path>
hide agent spawn --parent here --name <review> --intent <mission-id>:<node-key>:review --kind claude --model <id> --effort <level> --brief-file <brief-path>
```

Hide 환경에서도 터미널에서 `codex exec`, `claude` 등 구현·리뷰 CLI를 직접 호출하는 폴백을 임의로 선택하지 않는다. 미션이나 워커 실행이 막히면 미완료로 보고한다.

### Orca 환경 (3계층 위임 유지)

- **상위 봇(접수·브리핑·전달 창구)**: 요청을 접수하고 대상 저장소 워크트리용 오케스트레이터 워커를 실행하며, 최종 결과를 수신·보고한다. 하위 구현·리뷰 워커를 직접 다루지 않는다.
- **워크트리 오케스트레이터**(예: `antigravity`): 프로젝트 워크트리에서 작업 분기·설계·모델 티어 배정·검증 조율·교차 리뷰 조율을 담당한다. 실제 파일 수정과 교차 리뷰는 하위 워커에 위임하며, 직접 구현 파일을 수정하지 않는다.
- **하위 실행·리뷰 워커**(예: `codex`, `claude`): 위임받은 범위의 구현·테스트·검증 또는 교차 리뷰를 수행하고 결과를 워크트리 오케스트레이터에 보고한다.

**Orca 환경의 기본 규칙**: 워크트리 오케스트레이터는 반드시 `orca orchestration worker-start`로 감독되는 하위 워커를 실행한다. 터미널에서 `codex exec`, `claude` 등 구현·리뷰 CLI를 직접 호출하는 것은 금지한다. 아래 `<id>`와 `<level>`은 승인된 티어의 호스트 로컬 매핑으로 해석한 값이며, 명세는 `--spec` 또는 `--spec-file`로 전달한다.

```text
orca orchestration worker-start --agent codex --model <id> --effort <level> --environment local --worktree current --spec-file <spec-path>
orca orchestration worker-start --agent claude --model <id> --effort <level> --environment local --worktree current --spec-file <spec-path>
```

첫 호출은 구현 위임, 두 번째는 구현과 다른 CLI의 교차 리뷰 위임이다. 하위 워커의 질문·에스컬레이션·완료(`worker_done`)는 Orca 오케스트레이션 메일로 조율한다. 모든 하위 워커가 완료·시작 실패·중지·포기로 정산(settled)된 뒤 실패·미완료 사항까지 종합 보고한다.

### 순수 로컬 CLI 환경 폴백

Hide·Orca 런타임이 없는 환경에 한해 호스트에서 사용 가능한 구현·리뷰 CLI를 직접 호출할 수 있다. 이때도 역할 분담을 유지하고 실제 수정·리뷰는 해당 실행 에이전트에 위임하며, 호스트 로컬 매핑의 모델·추론 강도 플래그를 적용한다. Hide·Orca 환경에서는 터미널 직접 호출 폴백을 임의로 선택하지 않는다. 실행이 막히면 미완료로 보고한다.

## 작업 유형 분기

- **신규 기능 · 구조 설계가 필요한 작업**: 1단계(설계) → 2단계(HTML 승인 게이트) → 3단계(구현·검증·Draft PR) → 4단계(교차 리뷰 1회) → 사용자 최종 승인 대기까지 진행한다.
- **리팩토링**: 코드베이스 탐색·영향 분석(범위 요약 공유) → 3단계(독립 워크트리 구현·검증·Draft PR) → 4단계(교차 리뷰 1회) → 사용자 최종 승인 대기로 진행한다. 공개 API 변경이나 모듈 경계 이동처럼 아키텍처 변경 폭이 크면 1~2단계 설계 게이트를 추가한다.
- **소규모 버그 수정 · 명확한 단순 변경**: 설계·HTML 승인 게이트를 생략하고 바로 구현·검증한다. 필요한 범위만 테스트하고 결과를 보고하거나 Draft PR을 생성한다. Draft PR을 생성할 때는 3단계의 푸시·Draft PR 공개 승인 및 자동 머지 금지 규칙을 따른다. 4단계는 필수가 아니다.

## 작업별 모델 티어 배정 (Model Tier Routing)

오케스트레이터는 계획을 세우고 작업을 분할할 때 각 작업의 난이도·위험도에 따라 티어를 직접 배정한다. 모든 태스크에 최상위 모델을 일괄 사용하지 않는다.

| 티어 | 배정 기준 |
|---|---|
| Light | 문서, 설정, 보일러플레이트, 단순 테스트 |
| Standard (기본) | 일반 기능 구현, 일반 PR 교차 리뷰 |
| Deep | 핵심 아키텍처 설계, 보안/ACL/동시성 로직, 복잡한 디버깅, 대규모 리팩토링, 중요 PR 리뷰 |

단순한 산출물이라도 보안이나 동시성 등 높은 위험을 다루면 Deep을 배정한다. 설계·HTML 게이트를 생략하는 작업에도 티어를 배정하고 작업 계획에 기록한다.

공개 스킬 본문에는 특정 벤더 모델명이나 스냅샷 모델 ID를 예시로도 하드코딩하지 않는다. 실행 시점에 호스트 로컬 매핑(예: 전역 메모리 또는 CLI 설정)을 참조해 배정된 티어를 실제 모델·추론 강도 플래그로 변환한다. 특정 전역 메모리·CLI 설정·하네스·런타임은 필수 의존성이 아니다. 로컬 매핑이 없거나 해당 CLI에서 티어를 지원하지 않으면 사용 가능한 모델·옵션을 확인해 작업별 매핑을 명시하고, 승인된 배정을 임의로 대체하지 않는다.

- **Hide 환경**: 변환한 모델 ID와 추론 강도를 미션 계획 노드의 `worker`·`checks`에 기록하고, 워커·체커 실행 시 `hide agent spawn --parent here --kind <codex|claude> --model <id> --effort <level>`로 전달한다.
- **Orca 환경**: 변환한 모델 ID와 추론 강도를 `orca orchestration worker-start --agent <codex|claude> --model <id> --effort <level>`로 전달한다. `--effort`는 `--model`과 함께 전달한다.
- **순수 로컬 CLI 폴백**: Hide·Orca 런타임이 없는 순수 로컬 CLI 폴백에서는 해당 구현·리뷰 CLI의 모델·추론 강도 플래그로 전달한다.

## 1단계 — 설계

1. 사용자가 `deepen`을 명시 선택했거나 사용에 동의한 경우에만 `deepen`을 호출해 프롬프트를 심화한다. 그렇지 않거나 미설치 시 **전문가가 더 할 일, 원천 자료, 구체적 방법·도구, 외부 검증**의 4축으로 직접 심화한다. 재작성한 프롬프트는 제안으로 제시하고 사용자가 수락·수정·거절하도록 한다. 수락 전에는 그 제안을 실행하지 않는다.
2. `grill`로 대화형 인터뷰를 진행해 요구사항·제외 범위·완료 기준을 구체화하고 계획을 확정한다. 미설치 시 선행 결정이 끝난 질문 묶음을 번호·추천 답과 함께 묻는다. 사실은 직접 조사한다. 마지막에는 제외 범위를 포함한 5~8줄 요약을 별도로 제시하고, 바로 다음 응답의 조건 없는 `yes` 또는 `네`로 명시적 합의를 받는다. 비대화형 환경에서는 사용자 입력이 필요하다고 보고하고 멈춘다.
3. **ASD-STE100** (Simplified Technical English) 원칙으로 영어 설계 초안을 작성한다. 짧은 능동태 문장, 한 문장 한 지시, 일관된 용어를 사용하고 모호한 수식어를 뺀다. 초안을 자연스럽고 정확한 한국어로 번역한다.
4. `into` + `visualize`로 **인터랙티브 HTML 설계 문서**를 생성한다. 미설치 시 원천 자료와 근거를 구조화하고, 아키텍처·흐름·트레이드오프·제외 범위·검증 기준을 탐색할 수 있는 단일 HTML 문서를 직접 작성한다. 탭·펼침·선택에 따라 관련 설명이 바뀌도록 한다. 확인된 사실과 미확인 가정을 구분한다.
5. 설계 계획과 인터랙티브 HTML 설계 문서의 각 작업(Phase/Task)마다 권장 **[실행 CLI · 티어]**와 난이도·위험도에 따른 배정 근거를 표기한다. 구현 작업과 교차 리뷰 작업을 모두 포함한다. Hide 환경에서는 대화형 설계·인터뷰를 직접 진행하고 대규모 조사·병렬 탐색에만 선택적으로 `hide mission`을 사용하며, 실행 단계로 인계할 계획은 지휘자가 바로 `hide mission plan`으로 옮길 수 있도록 작업 단계(노드), 의존성(`depends_on`), 권장 CLI·티어, 검증 기준(`criteria`)을 담은 **미션 노드 형식**으로 작성한다.

## 2단계 — HTML 승인 게이트 (하드 게이트)

생성된 인터랙티브 HTML 설계 문서를 사용자에게 제출하고 해당 문서의 승인을 요청한다.

- 소유자가 각 작업의 **[실행 CLI · 티어]**를 설계와 함께 검토·조정하고 승인하도록 한다. 티어 배정 변경도 설계·HTML 문서에 반영하고 다시 명시적 승인을 받는다.
- **명시적 승인을 받기 전에는 구현에 착수하지 않는다.** 코드 수정, 구현 워커 실행, PR 생성 등 모든 구현 행위는 금지한다(Hide 환경에서는 `hide mission start` 및 워커 실행도 설계·미션 계획 승인 이후에만 시작한다). 읽기 전용 조사와 설계·HTML 문서 갱신만 진행하며, HTML 문서는 대상 저장소 밖 임시 위치나 미커밋 산출물 경로에 둔다.
- 1단계의 계획 합의는 HTML 문서 승인을 대신하지 않는다. 현재 문서에 대한 조건 없는 명시적 승인을 별도로 받는다.
- 수정 요청이나 조건부 동의는 승인이 아니다. 설계와 HTML 문서를 갱신한 뒤 다시 명시적 승인을 받는다.

## 3단계 — 구현 · 검증

1. `git worktree` 또는 호스트의 격리 작업 공간(Hide 미션의 `change` 노드 워크트리 등)으로 **독립 워크트리**를 준비한다. 기존 변경을 보존하고 승인된 범위와 검증 기준을 구현 작업에 전달한다.
2. `codex` 등 호스트에서 사용 가능한 코딩 에이전트 구현 CLI의 하위 워커에 구현·테스트·검증을 위임한다. 오케스트레이터(또는 Hide 미션 지휘자)는 직접 구현 파일을 수정하지 않는다. 특정 제품을 필수로 요구하지 않는다.
   각 작업에 배정된 티어를 실행 시점의 호스트 로컬 매핑으로 변환해 실제 모델·추론 강도 플래그를 구현 CLI 호출에 적용한다.
   - **Hide 환경**: 작업 스레드·세션이 직접 `hide mission` 지휘자(Conductor)로 `hide mission create --scope pr`, `hide mission plan`, `hide mission start`를 거쳐 `hide agent spawn --parent here --name <task> --intent <mission-id>:<node-key> --kind codex --model <id> --effort <level> --brief-file <brief-path>`로 구현 워커를 실행하고 `hide mission node <key> --agent-id <id>`로 바인딩한다.
   - **Orca 환경**: 반드시 `orca orchestration worker-start --agent codex --model <id> --effort <level> --environment local --worktree current --spec-file <spec-path>`로 위임한다. `--spec`도 사용할 수 있으며, `--effort`는 `--model`과 함께 전달한다.
   - **순수 로컬 CLI 폴백**: Hide·Orca 런타임이 없는 순수 로컬 CLI 폴백에서만 직접 CLI 호출에 해당 플래그를 적용한다.
3. 실제 검증 명령과 종료 코드·출력을 확인한다. 실패를 해결하고 필요한 검사를 다시 실행한다. 생략한 검사와 남은 한계를 기록한다.
4. 실제 검증 결과를 확인한 뒤, 허용된 범위에서 브랜치를 푸시하고 **Draft PR**을 생성한다. 외부 공개 저장소로의 푸시·PR 생성은 먼저 사용자 **공개 승인**을 받는다. 4단계 교차 리뷰 반영분의 후속 푸시 포함 여부를 함께 확인하거나, 푸시 전에 로컬 diff로 4단계 교차 리뷰를 먼저 마친 뒤 한 번만 공개 승인을 받을 수 있다. 공개 여부나 권한이 불명확하면 사용자에게 확인한다.
5. **자동 머지 금지**: PR은 Draft 상태로 유지한다(Hide 미션은 `scope: pr` 유지). 사용자 최종 승인 없이 PR을 머지하지 않는다.

## 4단계 — 교차 리뷰

1. 신규 기능 및 리팩토링 PR(또는 푸시 전 로컬 diff)은 구현과 다른 리뷰 CLI(`claude` 등 호스트에서 사용 가능한 도구)로 핵심 diff에 대한 **교차 리뷰 1회**를 수행한다. 요구사항·검증 결과도 함께 전달한다. 무한 리뷰 루프를 만들지 않는다.
   리뷰 작업에 배정된 티어(일반 PR 교차 리뷰는 Standard, 중요 PR 리뷰는 Deep)를 실행 시점의 호스트 로컬 매핑으로 변환해 실제 모델·추론 강도 플래그를 리뷰 CLI 호출에 적용한다.
   - **Hide 환경**: 지휘자가 직접 리뷰하지 않고 `hide agent spawn --parent here --name <review> --intent <mission-id>:<node-key>:review --kind claude --model <id> --effort <level> --brief-file <brief-path>`로 교차 리뷰 체커를 실행해 `hide mission node <key> --reviewer <id>`로 바인딩한다.
   - **Orca 환경**: 오케스트레이터가 직접 리뷰하지 않고 반드시 `orca orchestration worker-start --agent claude --model <id> --effort <level> --environment local --worktree current --spec-file <spec-path>`로 하위 리뷰 워커에 위임한다. `--spec`도 사용할 수 있으며, `--effort`는 `--model`과 함께 전달한다.
   - **순수 로컬 CLI 폴백**: Hide·Orca 런타임이 없는 순수 로컬 CLI 폴백에서만 직접 리뷰 CLI 호출에 해당 플래그를 적용한다.
2. 정확성, 보안, 회귀, 요구사항 누락 등 중요 이슈의 수정 역시 구현 워커(`codex` 등)에 위임한다. Hide 환경에서는 해당 노드의 구현 워커에 레터(`hide letter send`)나 재실행으로 수정을 위임하고 `hide mission record`로 반영 사항을 **재검증**한다. Orca 환경에서는 `orca orchestration worker-start --agent codex --model <id> --effort <level> --environment local --worktree current --spec-file <spec-path>`로 배정 티어를 적용해 수정을 위임하고 반영 사항을 테스트로 **재검증**한다. 모든 하위 워커가 정산(settled)된 뒤 허용된 범위(공개 승인 범위)에서 푸시한다. 추가 리뷰 라운드를 자동으로 시작하지 않는다.
3. Draft PR URL, 변경 요약, 테스트 명령·결과, 교차 리뷰 요약과 반영 사항, 남은 이슈를 정리한다. PR이 없거나 리뷰를 실행하지 못했으면 그 상태와 이유를 명시한다.
4. **사용자 최종 승인 대기** 상태로 멈춘다. PR 머지·배포·릴리스·외부 게시는 해당 액션에 대한 **사용자 최종 승인** 후에만 수행한다.
