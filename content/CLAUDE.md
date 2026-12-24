# TOPIK 예문 파이프라인 (3-4급 3,000개, 5-6급 4,500개)

Claude Code 를 **이 폴더(`content/`)에서** 시작한다. 저장소 루트에서 시작하면 `.claude/agents/` 의
generator, critic, patcher 가 등록되지 않는다. 아래 경로와 명령은 모두 `content/` 기준이다.

`topik1.csv`, `topik34.csv`, `topik56.csv` 는 `scripts/build_vocab.py`(저장소 루트)가 쓰는 별도 파일이다.
이 파이프라인은 이 파일들을 고치지 않는다.

## 레벨

| 레벨 | 명령 | 작업 폴더 | ID | 청크 | 결과 |
|---|---|---|---|---|---|
| 3-4급 (중급) | 옵션 없음 | `input/`, `chunks/`, `output/` | `TOPIK_MID_` | 60 | `topik_mid_3000` |
| 5-6급 (고급) | `--level topik56` | `topik56/` 아래의 같은 구조 | `TOPIK_ADV_` | 90 | `topik_adv_4500` |

- 사용자가 어느 레벨인지 말하지 않으면 먼저 묻는다. 한 배치에 두 레벨을 섞지 않는다.
- 5-6급은 아래의 **모든** 명령에 `--level topik56` 을 붙인다. 빠뜨리면 3-4급 폴더에서 실행된다.
  출력의 `level` 값으로 확인한다.
- 에이전트는 경로로 난이도를 정한다. 5-6급은 `topik56/chunks/raw/001.json` 처럼 전체 경로를 전달한다.
- 아래의 `chunks/`, `input/` 은 5-6급에서 `topik56/chunks/`, `topik56/input/` 을 뜻한다.

## 흐름

```
input/words.* -> chunks/raw -> [generator] -> chunks/draft -> Gate 1 -> [critic] -> chunks/audit
                                                  ^                                    |
                                                  +------------ [patcher] <--- 실패 ---+--- 통과 -> chunks/passed -> output
```

| 상태 | 뜻 | 부를 에이전트 |
|---|---|---|
| `NEEDS_GENERATE` | raw 만 있음 | `generator` |
| `NEEDS_AUDIT` | draft 에 대한 유효한 audit 이 없음 | Gate 1 통과 후 `critic` |
| `NEEDS_PATCH` | audit 의 `passed_all` 이 false | `patcher` |
| `PASSED` | 확정됨 | 없음 |
| `MANUAL_REVIEW` | 재시도 3회 후에도 실패 | 없음 (사람이 확인) |

## 메인 오케스트레이터 규칙

메인 세션은 예문을 직접 쓰거나 고치지 않는다. 상태를 확인하고 서브에이전트를 부르기만 한다.

1. `chunks/raw/` 가 비어 있으면 `python scripts/split_chunks.py` 를 실행한다.
2. `python scripts/status.py` 를 실행해 `next_batch` 를 얻는다. **한 번에 최대 5개 청크만** 처리한다.
   중단됐던 청크가 먼저 나온다.
3. `python scripts/status.py --advance 001 002 ...` 를 배치의 ID 로 실행한다. 출력의 `next_agent` 가
   있는 청크마다 그 서브에이전트를 하나씩, 한 메시지에서 병렬로 부른다.
4. 모두 끝나면 같은 ID 로 3번을 반복한다. 배치의 모든 청크가 `PASSED` 나 `MANUAL_REVIEW` 가 되면
   진행률(passed/total)을 한 줄로 요약하고 2번으로 돌아간다.
5. `next_batch` 가 비면 `python scripts/merge_final.py` 를 실행한다. `MANUAL_REVIEW` 가 남아 있으면
   병합이 거부되므로 해당 청크와 사유를 사용자에게 알린다.

서브에이전트에게는 청크 번호와 경로만 전달한다. 예: `chunks/raw/001.json 을 읽고 chunks/draft/001.json 을 작성`.
critic 에게 이전 판정, 수정 내역, 재시도 횟수를 알려 주지 않는다. 독립 검증이 깨진다.

## 반드시 지킬 것

- **Gate 1(`python scripts/gate1_check.py {id}`)을 통과한 draft 만 critic 에게 보낸다.** `--advance` 가 같은
  검사를 실행해 통과한 청크에만 `next_agent: critic` 을 준다. 사유를 보려면 위 명령을 직접 실행한다.
- **critic 결과가 `passed_all=true` 인 청크만 `chunks/passed/` 로 확정한다.** 파일 이동은 항상 `--advance` 로
  한다. `passed/`, `audit/`, `manual_review/` 에 손으로 복사하거나 audit 을 고쳐 통과시키지 않는다.
- **패치 재시도는 청크당 최대 3회다.** 3회 뒤에도 실패하면 `--advance` 가 `chunks/manual_review/` 로 옮긴다.
  그 청크는 더 시도하지 말고 다음 청크로 넘어간다.
- 서브에이전트가 파일을 쓰지 않고 끝나 같은 `next_agent` 가 그대로 나오면 한 번만 다시 부른다.
  또 실패하면 그 청크를 건너뛰고 사용자에게 알린다.
- 작업을 마치거나 멈출 때는 `python scripts/status.py` 의 `progress` 와 `MANUAL_REVIEW` 청크를 요약한다.
- `chunks/raw/` 를 만든 뒤에는 `input/` 의 단어 순서를 바꾸거나 `--force` 를 쓰지 않는다. ID 가 어긋난다.

## 수동 검토 청크 되돌리기

`manual_review/{id}.json` 을 고쳐 `chunks/draft/{id}.json` 으로 옮기고, `manual_review/{id}_audit.json` 과
`chunks/audit/history/{id}_*` 를 지운다. 재시도 횟수가 0으로 돌아가며 Gate 1 부터 다시 검사한다.

## 데이터 형식

- raw: `id`, `word`, `pos`, `hint`(선택). `hint` 는 다의어의 뜻을 정하는 길잡이말이며 결과에 나가지 않는다.
- draft, passed, output: `id`, `word`, `pos`, `meaning_es`, `example_ko`, `example_es`, `grammar_note_es`
- audit: `.claude/agents/critic.md` 의 출력 스키마. Gate 1 실패도 `source: "gate1"` 로 같은 형식에 기록한다.
- 재시도 횟수: `chunks/audit/history/{id}_*` 파일의 수. 지우면 횟수도 사라진다.
- 모든 파일은 UTF-8 이며 `ensure_ascii=False` 로 쓴다. CSV 결과만 엑셀용 BOM 을 붙인다.
- Python 표준 라이브러리만 쓴다. `words.xlsx` 를 읽을 때만 `openpyxl` 이 필요하다.
