<div align="center">
  <img src="../assets/gemini.svg" width="52" height="52" alt="gagent logo" />
  <br/>
  <strong>gagent (<code>gemini-agent</code>)</strong>
  <p>Gemini 웹 에이전트용 단일 파일 터미널 TUI, Vertex AI 호환 게이트웨이 및 Tailscale 공인 보안 MCP 서버</p>
  <p>
    <a href="../README.md">English</a> ·
    <a href="README.zh-CN.md">简体中文</a> ·
    <a href="README.zh-TW.md">繁體中文</a> ·
    <a href="README.ja.md">日本語</a> ·
    <a href="README.ko.md"><strong>한국어</strong></a> ·
    <a href="README.es.md">Español</a> ·
    <a href="README.fr.md">Français</a> ·
    <a href="README.de.md">Deutsch</a>
  </p>
</div>

---

> [!TIP]
> **AI 원프롬프트 자동 설정 (권장)** — 아래 프롬프트를 복사하여 **Claude Code, Cursor, Codex 또는 로컬 AI 에이전트**에 붙여넣으면 설치, 브라우저 인증 동기화, Tailscale Funnel HTTPS 보안 MCP 연결까지 한 번에 완료됩니다:

```text
내 컴퓨터에 gagent(브라우저 쿠키 동기화 및 Tailscale Funnel HTTPS 보안 MCP 게이트웨이 포함)를 자동으로 설치하고 검증해 주세요. 브라우저에서 "Copy as cURL"을 복사하거나 Tailscale 승인 링크를 클릭해야 할 때만 일시 중지하세요:

1. 단일 파일 바이너리 설치: gagent 저장소 루트에서 `./install.sh`를 실행하고 `~/.local/bin`이 PATH에 있는지 확인한 뒤 `gagent --help`를 검증합니다.
2. 로그인 세션 동기화(0600): `gagent status`가 미로그인 상태이면 `gagent login`(클립보드 감지)을 실행하고, 로그인된 `https://gemini.google.com/agent` -> DevTools Network -> 아무 요청이나 우클릭 -> "Copy as cURL"을 안내합니다. 동기화 후 `gagent use -m carbon -e max --feature-mode remy`로 최고 사고 수준을 기본값으로 고정합니다.
3. 로컬 보안 MCP HTTP 게이트웨이 시작: `gagent mcp-http start --daemon --idle-timeout 60`을 실행합니다(기본값 `127.0.0.1:18088`이므로 기존 `:8080` Caddy/프론트엔드와 충돌하지 않음).
4. Tailscale Funnel HTTPS 443 스텔스 경로 마운트:
   - `tailscale status`를 확인하고 `gagent mcp-http funnel on`을 실행하여 `/<192bit-비밀-경로>`만 HTTPS 443(`h2` 무버퍼 스트리밍)으로 `127.0.0.1:18088`에 연결합니다(루트 `/`는 기존 8080 서비스용으로 유지 가능).
   - Tailscale 관리자 콘솔 승인 URL이 출력되면 클릭할 수 있도록 보여주고, 승인 후 `gagent mcp-http funnel on` 및 `gagent mcp-http funnel status`로 다시 확인합니다.
5. 단기 토큰 발급 및 자체 테스트: `gagent mcp-http token --ttl 30m --json`을 실행하여 로컬 JSON-RPC `tools/list` 연결을 검증한 뒤, ① 공인 Streamable HTTP MCP URL, ② 30분 후 자동 만료되는 Bearer Token 및 원격 curl 테스트 명령, ③ 외부 노출 즉시 종료 명령 `tailscale funnel off`를 깔끔하게 출력합니다.
```

---

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **핵심 기능**

- **단일 파일 이중 배포** — 재현 가능한 단일 실행 바이너리(`bin/gagent`)와 순수 ASCII 단일 Bash 스크립트(`bin/gagent.sh`) 제공. 핵심 통신은 Python 3 표준 라이브러리와 `curl`만 사용하며 기본값으로 **`4 Carbon` + `effort=max`(Deep Think) + `remy` 태스크 모드**가 적용됩니다.
- **풀스크린 TUI 및 자유로운 복사** — 실시간 `∴ Thinking` 사고 트리, `pygments` 구문 강조 및 테이블 렌더링. 기본적으로 마우스 캡처가 꺼져 있어 터미널에서 바로 드래그 복사가 가능하며 `/copy [code|번호]` 및 `0600` 권한 `/export`를 지원합니다.
- **ID 입력이 필요 없는 웹 대화 선택기 및 인터랙티브 카드** — `gagent resume`으로 모든 웹 채팅 기록을 실시간 검색·선택해 이어갈 수 있으며 `c_xxx`, 웹 URL, `share.gemini.google` 공유 링크를 지원합니다. `151` 다중 문항 설문, `154` 샌드박스 작업 승인 카드(사용자 명시적 승인 필수), 추천 후속 질문을 완벽히 호환합니다.
- <img src="../assets/vertex.svg" width="14" height="14" align="absmiddle" /> **Vertex AI 호환 게이트웨이** — 로컬 `127.0.0.1:18080`에서 표준 Vertex AI / Gemini 엔드포인트를 제공하여 공식 `google-genai` / `@google/genai` SDK를 코드 수정 없이 바로 연결할 수 있습니다.
- <img src="../assets/mcp.svg" width="14" height="14" align="absmiddle" /> <img src="../assets/tailscale.svg" width="14" height="14" align="absmiddle" /> **로컬 Stdio + Tailscale 공인 보안 MCP** — 로컬 `mcp-serve`와 원격 `mcp-http`(Tailscale Funnel HTTPS 443 `h2` 및 Caddy 무버퍼 스트리밍 호환)를 모두 지원하며 8단계 제로 트러스트 방어 체계를 내장했습니다.

<img src="../assets/tailscale.svg" width="16" height="16" align="absmiddle" /> **수동 빠른 시작 (4단계)**

```bash
# 1. 설치 및 브라우저 세션 동기화 (gemini.google.com/agent Network 탭에서 Copy as cURL)
./install.sh && gagent login
gagent use -m carbon -e max --feature-mode remy

# 2. 백그라운드 보안 HTTP MCP 게이트웨이 시작 (60분 유휴 시 자동 종료)
gagent mcp-http start --daemon --idle-timeout 60

# 3. Tailscale Funnel HTTPS 443 스텔스 경로 활성화 (기존 :8080 Caddy와 무충돌 공존)
gagent mcp-http funnel on          # Caddy 리버스 프록시 사용 시: gagent mcp-http caddy-snippet

# 4. 클라우드 연동용 30분 단기 토큰 발급 (읽기 전용은 --scope readonly 추가)
gagent mcp-http token --ttl 30m

# 연동 종료 후 언제든 한 줄로 공인 노출 차단 (도메인은 영구 유지)
tailscale funnel off
```

<img src="../assets/gemini.svg" width="16" height="16" align="absmiddle" /> **일상 TUI 및 CLI 명령어**

```bash
gagent                                              # 풀스크린 인터랙티브 TUI 실행
gagent resume [키워드]                               # 웹 대화 기록 선택기 열기 (단축: gagent -r)
gagent -r https://share.gemini.google/ExAmPlEShArE  # 공유 링크 / URL / c_xxx 이어서 대화
gagent chat "@src/mcp_http.py 보안 검토해 줘"         # 단발성 대화 (@file 로컬 텍스트 인라인 첨부)
gagent chat "지표 출력" --output-format json         # 스크립트용 순수 JSON / ndjson 출력
gagent gateway start --daemon                       # 로컬 127.0.0.1:18080 Vertex AI 게이트웨이 시작
```

| TUI 단축키 / 명령 | 설명 |
|---|---|
| `Shift+Tab` / `Ctrl+O` | 사고 강도(`auto..max`) 전환 / 사고 트리 표시(`expanded/compact/off`) 전환 |
| `Ctrl+P` / `/pick` | 인터랙티브 카드 선택 패널 열기 (`151` 설문, `154` 승인 카드, 후속 제안) |
| `/resume` / `/export` | 웹 대화 기록 검색 및 연결 / 현재 대화를 `0600` Markdown으로 내보내기 |
| `/copy [code\|N]` / `/mouse` | 정리된 응답 또는 N번째 코드 블록 복사 / 마우스 휠 캡처 토글 |
| `Ctrl+G` / `/gw` | 내장 Vertex AI 호환 게이트웨이 관리 |

<img src="../assets/mcp.svg" width="16" height="16" align="absmiddle" /> **로컬 Stdio MCP 및 8단계 보안 설계**

- **로컬 Stdio 등록**: `{"mcpServers": {"gagent": {"command": "gagent", "args": ["mcp-serve"]}}}` (7개 표준 도구 제공).
- **8단계 제로 트러스트 방어**: ① **192-bit 스텔스 경로**로 CT 로그 스캐너에 빈 본문 `404`만 반환하고 `Server` 헤더를 제거; ② **HMAC-SHA256 만료시간·권한·CIDR 바인딩 토큰**(`revoke <jti>` 즉시 폐기 지원); ③ **영구 마스터 키의 URL 쿼리 전달 원천 차단**; ④ **내장 Fail2Ban**(5회 실패 시 15분간 IP 차단); ⑤ **엄격한 Host 및 브라우저 Origin 검증**(CSRF / DNS 리바인딩 방지); ⑥ **세션-토큰 지문 강제 바인딩** 및 `512 KB` 본문 제한; ⑦ **로컬 임의 셸 실행 채널 미포함**, MCP 내 `@file` 확장 비활성화, `154` 고위험 작업에 `user_confirmed: true` 강제; ⑧ **유휴 자동 종료** 및 `~/.config/gagent/`(`0700`/`0600`) 마스킹 감사 로그 기록.
