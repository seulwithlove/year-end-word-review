# Year-End Word Review

마크다운(`.md`) 노트에서 올해 자주 쓴 단어, 월별 추이, 함께 등장한 단어를 뽑습니다. Obsidian이 아니어도 `.md` 폴더면 됩니다. 스크립트는 노트를 읽기만 하고, 외부로 보내지 않습니다.

## Setup (once)

Python 3가 필요합니다. `word_count.py`가 있는 폴더에서 터미널을 여세요.

macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install kiwipiepy
```

Windows (PowerShell)
```powershell
py -m venv .venv
.venv\Scripts\python -m pip install kiwipiepy
```

## Run

아래 `python`은 macOS/Linux 기준입니다. 새 터미널에서는 `source .venv/bin/activate`를 먼저 실행하세요. Windows에서는 `python` 대신 `.venv\Scripts\python`을 쓰세요.

```bash
# 기본 실행
python word_count.py "/path/to/notes"

# 다른 연도, 상위 30개
python word_count.py "/path/to/notes" --year 2025 --top 30

# 폴더 제외 (스크랩, AI 대화, 업무 자료 등)
python word_count.py "/path/to/notes" --exclude Clippings Work

# 관심 단어의 월별 추이와 함께 나온 단어
python word_count.py "/path/to/notes" --words 운동 여행

# 단어가 쓰인 예문 보기
python word_count.py "/path/to/notes" --show 여행

# 결과를 파일로 저장
python word_count.py "/path/to/notes" --output result.txt
```

## Tuning for your template

| 상황 | 방법 |
|---|---|
| 템플릿 항목이 결과에 남음 | `--template-share 0.02` (낮출수록 많이 제거) |
| 직접 쓴 문장이 지워짐 | `--template-share 0.15` |
| 뻔한 단어가 상위에 있음 | `stopwords.txt`에 한 줄에 하나씩 쓰고 `--stopwords stopwords.txt` |

출력의 `Removed template lines`에서 무엇이 빠졌는지 확인하세요.

## Reading the results

- `Score`: 노트당 최대 3점. 순위 기준입니다.
- `Count` / `Notes`: 총 등장 횟수 / 단어가 나온 노트 수.
- `With` / `Without`: 그 단어가 있는 노트와 없는 노트의 비율 비교. 원인과 결과를 뜻하지는 않습니다.
- 날짜는 frontmatter `date`/`created`, 파일명, 파일 수정일 순으로 판단합니다.

## Review questions

1. 가장 여러 노트에 나온 단어는 올해의 무엇을 말해주나?
2. 늘어난 단어와 줄어든 단어는? 그때 무슨 일이 있었나?
3. 내년에 더 자주 쓰고 싶은 단어는?

## Sharing

결과에는 사람 이름이나 사적인 문장이 나올 수 있습니다. 특히 `--show` 출력과 `Removed template lines`는 확인한 뒤 공유하세요.
