# 어휘 교재 제작 안내

## 폴더

| 위치 | 내용 | git |
|---|---|---|
| `sources/` | 받은 원본 (국립국어원 xlsx·pdf, 어문규정집) | 제외 |
| `content/` | 사람이 고치는 CSV (`topik1.csv`, `topik34.csv`, `topik56.csv`)와 예문 파이프라인 (`content/CLAUDE.md`) | `topik34*.csv`, `topik56*`, `input/`, `chunks/`, `output/` 제외 |
| `scripts/` | 변환·조판 스크립트 | 포함 |
| `data/` | 웹이 읽는 자동 생성 JSON·JS. 직접 고치지 않는다 | 포함 |
| `dist/` | PDF, 변환 결과, 검토용 목록 | 제외 |
| `_archive/` | 쓰지 않는 예전 파일 (`imshi`, `topik`) | 제외 |

옮기지 않은 폴더: `token_fire/`는 `validate_workbook.py`가 위치와 해시를 검사하고,
`audit_staging/`과 `normas_staging/`은 내부 도구가 현재 경로를 직접 참조한다.

`scripts/build_topik1_pdf.py`와 `build_topik1_workbook.py`도 같은 검사로 보호된다. 수정하지 말고
`build_vocab.py`에서 불러 쓴다.

## 명령

```powershell
python scripts/build_krvocab_db.py                    # 국립국어원 xlsx -> dist/krvocab/
python scripts/build_vocab.py select   --level topik34 # 후보 추출 (기존 파일은 덮어쓰지 않음)
python scripts/build_vocab.py check    --level topik34 # 진행률·오류 점검
python scripts/build_vocab.py db       --level topik34 # data/topik34-vocab.json, .js
python scripts/build_vocab.py book     --level topik34 # dist/pdf/TOPIK34_Vocabulario.pdf
```

`check`, `db`, `book`, `workbook`은 `--level topik1`로도 쓸 수 있다.
`select`, `check`, `db`, `book`은 `--level topik56`으로도 쓸 수 있다.

## TOPIK 3–4 구성

- 대상: 국립국어원 '중급' 표제어. TOPIK 공식 목록이 아니므로 '3·4급 대비'로 표기한다.
- 테마와 Día 없이 연속 번호를 쓴다. 순서는 조남호(2002)와 강범모 외(2009) 빈도 순위의 평균이다.
- 접사, 준말, TOPIK 1과 철자가 같은 단어(`가능`/`가능하다` 포함)는 제외했다.
- 제외한 단어와 이유는 `dist/topik34/excluidos.csv`에 있다. 철자만 비교했으므로 뜻이 다른
  동음이의어가 섞여 있다. 되살릴 단어는 새 ID로 `content/topik34.csv`에 추가한다.

## TOPIK 5–6 구성

- 대상: 국립국어원 '고급' 표제어. '5·6급 대비'로 표기한다. ID 는 `A00001`부터다.
- TOPIK 1 또는 `content/topik34.csv`와 철자가 같은 단어를 뺀 4,622개 중 빈도 상위 4,500개를 쓴다.
- 나머지 규칙은 3–4와 같다. 제외한 단어는 `dist/topik56/excluidos.csv`에 있다.

### `content/topik34.csv`, `content/topik56.csv` 작성 방법

1. `Pronunciación`, `Significado`, `Ejemplo (KR)`, `Ejemplo (ES)`를 채운다.
2. `Estado`를 `aprobado`(수록) 또는 `descartado`(제외)로 바꾼다. 기본값은 `candidato`다.
3. `check`를 실행한다. 승인한 단어만 DB와 PDF에 들어간다.

`Ref.`로 시작하는 열은 국립국어원 참고 정보이며 DB와 PDF에 나가지 않는다.
'예문에 단어가 보이지 않음'은 불규칙 활용에서도 나올 수 있는 확인용 안내다.

## 공개 전 확인

- 국립국어원 자료의 이용 조건을 확인한다. 그 전에는 `sources/`, `content/topik34*.csv`, `content/topik56*`를 커밋하지 않는다.
- `content/topik34.csv`와 `content/topik56.csv`는 git에 없으므로 작성을 시작하면 따로 백업한다.
