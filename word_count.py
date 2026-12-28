import argparse, collections, datetime, pathlib, re, sys
from kiwipiepy import Kiwi

# Words to exclude from the ranking (edit freely)
STOPWORDS = {"것", "수", "때", "거", "등", "나", "저", "내", "중", "더", "좀", "위", "년", "월", "일",
             "다음", "사용", "필요", "가능", "확인", "기준", "답변", "질문", "경우", "부분", "정도", "오늘"}
STOPWORDS |= set("""a an the and or but if so as at by for from in into of on onto to with without about over under
i me my we us our you your he him his she her it its they them their this that these those what which who
whom how why when where is am are was were be been being do does did done have has had can could will would
shall should may might must not no nor yes ok too very just also than then there here all any some more most
such only own same other each few both up down out off again once like get got make made s t m d re ve ll don
good bad low mid high""".split())

def note_date(path, text):
    pattern = r"(20\d{2})[-./]?(0[1-9]|1[0-2])[-./]?\d{2}"
    front = re.match(r"---\n(.*?)\n---", text, re.S)
    if front:
        m = re.search(r"^(?:date|created)\s*:\s*['\"]?" + pattern, front[1], re.M)
        if m:
            return int(m[1]), int(m[2])
    m = re.search(pattern, path.stem)
    if m:
        return int(m[1]), int(m[2])
    d = datetime.date.fromtimestamp(path.stat().st_mtime)
    return d.year, d.month

def clean(text):
    text = re.sub(r"\A---\n.*?\n---", " ", text, flags=re.S)          # frontmatter
    text = re.sub(r"```.*?```|`[^`]*`|%%.*?%%", " ", text, flags=re.S)  # code, comments
    text = re.sub(r"!\[\[[^\]]*\]\]|!\[[^\]]*\]\([^)]*\)", " ", text)   # embeds, images
    text = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", text)       # wikilinks
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)               # links
    text = re.sub(r"<(style|script)\b.*?</\1>", " ", text, flags=re.S | re.I)
    text = re.sub(r"</?[A-Za-z][^<>]*>|&[a-z]+;", " ", text)          # HTML tags
    return re.sub(r"https?://\S+", " ", text)

LABEL = re.compile(r"^[\s>*+-]*(?:\[.\]\s*)?[^:：|\n]{1,30}(?:[:：]{1,2})(?=\s|$)")  # "Sleep hours:" etc.

def split_lines(text):
    # table cells become separate lines so repeated labels can be detected
    return [x.strip() for x in re.split(r"\n|\|", clean(text)) if x.strip()]

def line_key(line):
    return re.sub(r"[\d\W_]+", " ", line.lower()).strip()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("vault")
    p.add_argument("--year", type=int, default=2026)
    p.add_argument("--top", type=int, default=50)
    p.add_argument("--exclude", nargs="*", default=[], help="folder names to skip")
    p.add_argument("--template-share", type=float, default=0.05,
                   help="drop lines repeated in at least this share of notes")
    p.add_argument("--words", nargs="*", default=[],
                   help="words for trend and co-occurrence (default: your top 4)")
    p.add_argument("--stopwords", help="text file with extra words to ignore, one per line")
    p.add_argument("--show", help="print example lines containing this word")
    p.add_argument("--output", help="save the report to this file")
    args = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if not pathlib.Path(args.vault).expanduser().is_dir():
        sys.exit(f"Folder not found: {args.vault}")
    if args.output:
        sys.stdout = open(args.output, "w", encoding="utf-8-sig")
    if args.stopwords:
        extra = pathlib.Path(args.stopwords).read_text(encoding="utf-8-sig")
        STOPWORDS.update(w.strip().lower() for w in extra.splitlines() if w.strip())

    kiwi = Kiwi()
    root = pathlib.Path(args.vault).expanduser()
    skip = {"templates"} | {x.lower() for x in args.exclude}
    docs, months = [], []
    for path in root.rglob("*.md"):
        folders = path.relative_to(root).parts[:-1]
        if any(f.startswith(".") or f.lower() in skip for f in folders):
            continue
        text = path.read_text(encoding="utf-8-sig", errors="ignore").replace("\r\n", "\n")
        year, month = note_date(path, text)
        if year == args.year:
            docs.append(split_lines(text))
            months.append(month)

    seen = collections.Counter()
    for lines in docs:
        seen.update({line_key(x) for x in lines} - {""})
    limit = max(5, len(docs) * args.template_share)
    boiler = {k for k, n in seen.items() if n >= limit}

    total, notes, score = (collections.Counter() for _ in range(3))
    note_words, examples = [], []
    for lines in docs:
        if args.show:
            hits = [x for x in lines if line_key(x) not in boiler and any(
                t.form.lower() == args.show.lower() for t in kiwi.tokenize(x))]
            examples += hits[:1]
        body = "\n".join(LABEL.sub(" ", x) for x in lines if line_key(x) not in boiler)
        words = collections.Counter(
            t.form.lower() for t in kiwi.tokenize(body) if t.tag in ("NNG", "NNP", "SL"))
        note_words.append({w for w in words if w not in STOPWORDS})
        for w, c in words.items():
            if w in STOPWORDS or (w.isascii() and len(w) < 2):
                continue
            total[w] += c
            notes[w] += 1
            score[w] += min(c, 3)  # one long note cannot dominate

    print(f"Notes analyzed: {len(docs)} ({args.year})")
    print("Removed template lines:", ", ".join(sorted(boiler, key=seen.get, reverse=True)[:20]))
    print("\nRank\tWord\tScore\tCount\tNotes")
    ranked = [w for w, _ in score.most_common() if notes[w] >= 3]
    for i, w in enumerate(ranked[:args.top], 1):
        print(f"{i}\t{w}\t{score[w]}\t{total[w]}\t{notes[w]}")

    if not docs:
        sys.exit(f"No notes found for {args.year}. Check --year or the folder path.")
    args.words = args.words or ranked[:4]
    report_words(args, note_words, months, notes)
    if args.show:
        step = max(1, len(examples) // 10)
        print(f"\nExamples of '{args.show}' ({len(examples)} notes)")
        for line in examples[::step][:10]:
            print("-", line[:100])

def report_words(args, note_words, months, notes):
    total_notes = len(note_words)
    per_month = collections.Counter(months)
    targets = [w.lower() for w in args.words]

    print("\nMonthly trend (% of that month's notes containing the word)")
    print("Month\tNotes\t" + "\t".join(targets))
    for m in sorted(per_month):
        cells = [sum(w in ws for ws, mm in zip(note_words, months) if mm == m) * 100 / per_month[m]
                 for w in targets]
        print(f"{m:02d}\t{per_month[m]}\t" + "\t".join(f"{c:.0f}%" for c in cells))

    for target in targets:
        inside = [ws for ws in note_words if target in ws]
        outside = total_notes - len(inside)
        print(f"\nWords that appear more often with '{target}' ({len(inside)} notes)")
        if len(inside) < 5 or not outside:
            print("Not enough notes to compare")
            continue
        together = collections.Counter(w for ws in inside for w in ws if w != target)
        rows = []
        for w, n in together.items():
            if n < 5:
                continue
            a = n / len(inside)
            b = (notes[w] - n) / outside
            rows.append((a - b, w, a, b))
        print("Word\tWith\tWithout")
        for _, w, a, b in sorted(rows, reverse=True)[:10]:
            print(f"{w}\t{a:.0%}\t{b:.0%}")

if __name__ == "__main__":
    main()
