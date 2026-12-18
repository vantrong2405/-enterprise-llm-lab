"""Synthetic training groups for the TOMOSIA multipart experiment, each with a held-out test set.

  python experiments/tomosia-vn/multipart/synth.py --out scratch/tomosia-vn/multipart/synthetic/kaggle-baselines        # writes ctrl/ and syn/ dataset folders

ctrl/ = the current training file only (control).  syn/ = the same + the synthetic groups below.
Both get the SAME exam.jsonl: the normal exam + the held-out rows of every group (qtype "syn-<group>"), so any difference
between the two runs comes from the synthetic training rows alone.

Groups (hypotheses in docs/tomosia-v2-v3-evaluation.html):
  parts    H1  a question with k topics -> "Các ý: 1) ...; 2) ..." (train k=2..6, test k=2..6 on new combinations and k=8,10)
  calc     H2  "N người" -> "[TÍNH unit*N]" (train N up to 3 digits, test N with 1 to 7 digits)
  premise  H3  "...<number>, đúng không?" -> "Không đúng." / "Đúng." (test on facts never trained)
  clarify  H4  ambiguous table question -> asks for the key (test on tables never trained)
  refuse   H5  near-topic question the documents do not cover -> refusal (test on subjects never trained)
  date     H6  "Hôm nay là <date>. ..." -> old or new value by date (test on dates never trained)
  nodiac   H7  no-accent / abbreviated phrasing (test on facts for which the style was not taught)
Everything is generated from qa_src and the raw tables; nothing is typed by hand except the small config lists below."""
import argparse, csv, json, os, random, re, unicodedata

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CUST = os.path.join(ROOT, "customers", "tomosia-vn")
BUILD = os.path.join(CUST, "build")
SYSTEM = open(os.path.join(BUILD, "system.txt"), encoding="utf-8").read().rstrip("\n")
rnd = random.Random(2026)


def prompt_for(q):
    return f"{SYSTEM}\n\nCâu hỏi: {q}\nTrả lời:"


def plain(s):
    return unicodedata.normalize("NFD", s).replace("đ", "d").replace("Đ", "D").encode("ascii", "ignore").decode()


def vnd(n):
    return f"{n:,}".replace(",", ".")


def facts():
    """fact id -> {answer, train_q, exam_q, kind, key, doc, cite}"""
    cites = {}
    for l in open(os.path.join(BUILD, "qa.jsonl"), encoding="utf-8"):
        r = json.loads(l)
        if r["fact_id"] and r["cites"]:
            cites.setdefault(r["fact_id"], r["cites"])
    out = {}
    for f in sorted(os.listdir(os.path.join(CUST, "qa_src"))):
        d = json.load(open(os.path.join(CUST, "qa_src", f), encoding="utf-8"))
        for x in d["facts"]:
            if x["fact"] in cites:
                out[x["fact"]] = {**x, "doc": d["doc_id"], "cites": cites[x["fact"]]}
    return out


F = facts()
cite_of = lambda fid: " ".join(F[fid]["cites"])
ans_of = lambda fid: f"{F[fid]['answer'].strip()} {cite_of(fid)}"


def row(q, completion):
    return {"prompt": prompt_for(q), "completion": " " + completion.strip()}


_n = [0]


def exam(q, gold, group, **extra):
    _n[0] += 1
    return {"qa_id": f"syn-{group}-{_n[0]:04d}", "question": q, "gold": gold, "qtype": f"syn-{group}", "prompt": prompt_for(q), **extra}


# ---------------------------------------------------------------- parts (H1)
def short_phrase(x):
    qs = sorted((q.strip().rstrip("?").strip() for q in x["train_q"]), key=lambda q: len(q.split()))
    qs = [q for q in qs if 2 <= len(q.split()) <= 9]
    return qs[0] if qs else None


def parts():
    pool = {fid: short_phrase(x) for fid, x in F.items() if x["kind"] != "version" and short_phrase(x)}
    ids = sorted(pool)
    conns = [" ", ", ", " và ", " còn ", " với ", " và cả ", ", "]
    heads = ["", "", "cho mình hỏi ", "tôi muốn biết ", "em muốn hỏi ", "anh chị cho hỏi "]

    def build(k, used):
        for _ in range(50):
            pick = tuple(sorted(rnd.sample(ids, k)))
            if pick not in used:
                used.add(pick)
                break
        order = list(pick)
        rnd.shuffle(order)
        subs = [pool[i][0].lower() + pool[i][1:] for i in order]
        text = rnd.choice(heads) + "".join(s + (rnd.choice(conns) if i < k - 1 else "") for i, s in enumerate(subs))
        if rnd.random() < 0.4:
            text += "?"
        return text, subs, pick

    used, train, test = set(), [], []
    for k in (2, 3, 4, 5, 6):
        for _ in range(70):
            text, subs, _p = build(k, used)
            train.append(row(text, "Các ý: " + "; ".join(f"{i + 1}) {s}" for i, s in enumerate(subs))))
    for k in (2, 3, 4, 5, 6, 8, 10):
        for _ in range(8 if k <= 6 else 10):
            text, subs, _p = build(k, used)
            test.append(exam(text, subs, "parts", k=k))
    for k, n in ((7, 40), (4, 20), (5, 20), (6, 20)):  # after the test rows: the test set does not change; k=8 and 10 stay longer than any trained question
        for _ in range(n):
            text, subs, _p = build(k, used)
            train.append(row(text, "Các ý: " + "; ".join(f"{i + 1}) {s}" for i, s in enumerate(subs))))
    return train, test


# ---------------------------------------------------------------- calc (H2)
CALC_FACTS = [  # fact, spoken topic variants, unit, period
    ("thong-bao-noi-bo-04", ["ngân sách team building", "tiền team building", "team building"], 1650000, "năm"),
    ("phuc-loi-03", ["tiền khám sức khỏe định kỳ", "khám sức khỏe tối đa"], 1650000, "năm"),
    ("phuc-loi-08", ["quà sinh nhật", "tiền quà sinh nhật"], 450000, "năm"),
    ("phuc-loi-04", ["phụ cấp ăn trưa", "tiền ăn trưa"], 730000, "tháng"),
]
CALC_TPL = ["{t} cho {n} người hết bao nhiêu?", "{n} người thì {t} là bao nhiêu", "tính giúp {t} của {n} nhân viên", "nhóm {n} bạn {t} tổng cộng bao nhiêu",
            "{t} cho {n} người là bao nhiêu tiền", "công ty chi bao nhiêu {t} nếu có {n} người", "tổng {t} của {n} người", "{n} nhân viên thì {t} hết bao nhiêu"]


def calc():
    def fmt(n):
        return str(n) if rnd.random() < 0.5 else vnd(n)

    def make(fid, topics, unit, period, n, split):
        t = rnd.choice(topics)
        q = rnd.choice(CALC_TPL).format(t=t, n=fmt(n))
        done = f"{t[0].upper()}{t[1:]} mỗi người {vnd(unit)} đồng mỗi {period}, {n} người. [TÍNH {unit}*{n}] {cite_of(fid)}"
        return q, done

    train_n = [2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 14, 15, 16, 18, 20, 24, 25, 30, 32, 40, 45, 50, 60, 64, 70, 80, 90, 100, 120, 150, 200, 250, 300, 400, 500, 800]
    test_n = [7, 13, 35, 75, 999, 1000, 2500, 5000, 5001, 12000, 48000, 250000, 1500000, 7654321]
    train, test = [], []
    for fid, topics, unit, period in CALC_FACTS:
        for n in train_n:
            for _ in range(2):
                train.append(row(*make(fid, topics, unit, period, n, "train")))
        for n in test_n:
            q, done = make(fid, topics, unit, period, n, "test")
            test.append(exam(q, {"unit": unit, "n": n}, "calc", digits=len(str(n))))
    return train, test


# ---------------------------------------------------------------- premise (H3)
PREMISE = [  # fact, stem, number text template, right, split
    ("phuc-loi-04", "Phụ cấp ăn trưa", "{x} đồng một tháng", 730000, "train"),
    ("phuc-loi-03", "Khám sức khỏe định kỳ công ty chi tối đa", "{x} đồng", 1650000, "train"),
    ("phuc-loi-08", "Quà sinh nhật", "trị giá {x} đồng", 450000, "train"),
    ("phuc-loi-01", "Hạn mức bảo hiểm sức khỏe tư nhân", "{x} đồng mỗi năm", 95000000, "train"),
    ("su-kien-team-building-08", "Hỗ trợ đi lại khi về team building cho người làm từ xa", "{x} đồng", 450000, "train"),
    ("thong-bao-noi-bo-04", "Ngân sách team building hiện nay", "{x} đồng mỗi nhân viên một năm", 1650000, "train"),
    ("thong-bao-noi-bo-01", "Phụ cấp on-call", "{x} đồng mỗi ca", 2450000, "train"),
    ("lam-viec-tu-xa-01", "Nhân viên chính thức được làm từ xa tối đa", "{x} ngày mỗi tuần", 2, "train"),
    ("gioi-thieu-ung-vien-01", "Thưởng giới thiệu một BrSE được nhận việc chính thức", "{x} đồng", 9500000, "train"),
    ("mua-sam-thiet-bi-07", "Phụ kiện như chuột, bàn phím, tai nghe được mua tối đa", "{x} đồng một món", 650000, "train"),
    ("thu-viec-01", "Thời gian thử việc", "{x} ngày", 60, "train"),
    ("nghi-phep-nam-01", "Mỗi nhân viên chính thức có", "{x} ngày phép năm có lương", 13, "train"),
    ("tam-ung-01", "Mức tạm ứng tối đa", "{x}% dự toán đã được duyệt", 70, "train"),
    ("hoan-ung-chung-tu-01", "Nhân viên phải hoàn ứng trong", "{x} ngày làm việc", 12, "train"),
    ("tai-san-laptop-06", "Mất máy do lỗi của nhân viên thì bồi thường", "{x}% giá trị còn lại", 60, "train"),
    ("dung-ai-tomogpt-07", "Mỗi người được hỏi TomoGPT tối đa", "{x} lượt mỗi ngày", 150, "train"),
    ("su-kien-team-building-03", "Kế hoạch sự kiện phải nộp trước", "{x} ngày", 14, "test"),
    ("su-kien-team-building-04", "Quyết toán sự kiện trong", "{x} ngày làm việc", 7, "test"),
    ("su-kien-team-building-05", "Mỗi năm được nghỉ tình nguyện có lương", "{x} ngày", 2, "test"),
    ("lam-viec-tu-xa-06", "Hỗ trợ tiền internet khi làm từ xa", "{x} đồng", 150000, "test"),
    ("mo-hinh-hop-tac-khach-hang-08", "Thời hạn báo trước khi chấm dứt hợp đồng lab", "{x} ngày", 45, "test"),
    ("hop-dong-bao-hanh-khach-hang-05", "Thời gian bảo hành", "{x} tháng kể từ ngày nghiệm thu", 7, "test"),
    ("code-review-release-02", "Một MR không nên vượt quá", "{x} dòng thay đổi", 400, "test"),
    ("van-phong-ha-noi-da-nang-06", "Phí làm lại thẻ gửi xe", "{x} đồng", 80000, "test"),
]
PREMISE_TPL = ["{stem} {shown}, đúng không?", "{stem} là {shown} phải không?", "có đúng là {stem_l} {shown} không?"]


def premise():
    """Per fact: 3 wrong numbers and 3 right phrasings (1:1), so "Không đúng" is not the default (the first trial said it for every unseen right premise)."""
    prnd = random.Random(11)

    def wrongs(r):
        out = set()
        while len(out) < 3:
            v = r + prnd.choice([-1, 1]) * prnd.randint(1, 6) if r < 20 else max(1, int(r * prnd.choice([0.5, 0.6, 0.75, 0.9, 1.1, 1.25, 1.5, 2, 3])))
            if v != r and v > 0:
                out.add(v)
        return sorted(out)

    train, test = [], []
    for fid, stem, tpl, right, split in PREMISE:
        shown = lambda x: tpl.format(x=vnd(x) if x >= 1000 else x)
        mk = lambda t, x: t.format(stem=stem, stem_l=stem[0].lower() + stem[1:], shown=shown(x))
        for i, x in enumerate(wrongs(right)):
            q = mk(PREMISE_TPL[i], x)
            train.append(row(q, f"Không đúng. {ans_of(fid)}")) if split == "train" else test.append(exam(q, "Không đúng", "premise", right=False))
        for t in PREMISE_TPL:
            q = mk(t, right)
            train.append(row(q, f"Đúng. {ans_of(fid)}")) if split == "train" else test.append(exam(q, "Đúng", "premise", right=True))
    return train, test


# ---------------------------------------------------------------- clarify (H4)
def keys(name):
    return [r[0] for r in list(csv.reader(open(os.path.join(CUST, "raw", f"{name}.csv"), encoding="utf-8")))[1:]]


CLARIFY = [  # table, what is asked back, [(question, split)]
    ("phu-cap-theo-cap-bac", "cấp nào", [(q, "train") for q in [
        "Phụ cấp bao nhiêu?", "phụ cấp của em là bao nhiêu", "cho hỏi phụ cấp ăn trưa đi lại điện thoại", "phụ cấp mỗi tháng được bao nhiêu", "em được phụ cấp những khoản nào",
        "mức phụ cấp là bao nhiêu vậy", "phu cap bao nhieu", "phụ cấp đi lại của em thế nào", "tiền phụ cấp điện thoại là bao nhiêu", "ăn trưa được hỗ trợ bao nhiêu một tháng",
        "cho mình hỏi mức phụ cấp", "pc an trua bn vay", "mỗi tháng em nhận thêm phụ cấp gì"]] + [(q, "test") for q in [
        "Em được phụ cấp bao nhiêu mỗi tháng?", "phụ cấp ăn trưa của mình là bao nhiêu", "cho em hỏi mức phụ cấp điện thoại", "tiền hỗ trợ đi lại một tháng bao nhiêu"]]),
    ("dinh-muc-cong-tac", "đi đâu", [(q, "train") for q in [
        "Định mức công tác phí bao nhiêu?", "đi công tác khách sạn tối đa bao nhiêu", "tiền ăn khi đi công tác là bao nhiêu", "công tác phí mỗi ngày được bao nhiêu",
        "đi công tác thì được chi bao nhiêu", "em đi công tác được thanh toán khách sạn bao nhiêu một đêm", "dinh muc cong tac bao nhieu", "tiền di chuyển nội thành khi đi công tác",
        "mức chi ăn uống khi công tác", "cho hỏi định mức đi công tác"]] + [(q, "test") for q in [
        "Đi công tác em được ăn bao nhiêu một ngày?", "khách sạn khi công tác trần bao nhiêu", "tiền đi lại nội thành lúc công tác là bao nhiêu"]]),
    ("han-muc-thiet-bi", "cấp nào", [(q, "unseen") for q in [
        "Hạn mức mua laptop bao nhiêu?", "em được mua màn hình tối đa bao nhiêu", "chu kỳ thay laptop là mấy tháng", "hạn mức thiết bị của em là bao nhiêu", "mua máy mới trần bao nhiêu",
        "laptop em được mua tối đa bao nhiêu tiền", "bao lâu thì được đổi máy mới", "tiền mua màn hình công ty cho bao nhiêu"]]),
]


def clarify():
    train, test = [], []
    for name, ask, items in CLARIFY:
        ks = keys(name)
        done = f"Bạn thuộc {ask}: {', '.join(ks)}?" if ask == "cấp nào" else f"Bạn đi {ask.split()[1]}: {', '.join(ks)}?"
        for q, split in items:
            if split == "train":
                train.append(row(q, done))
                train.append(row(q[0].lower() + q[1:], done))
            else:
                test.append(exam(q, {"keys": ks}, "clarify", table="bảng chưa dạy" if split == "unseen" else "bảng đã dạy, câu hỏi mới"))
    return train, test


# ---------------------------------------------------------------- refuse (H5)
REFUSE = ["xe đưa đón nhân viên", "học phí cho con nhân viên", "cổ phiếu ESOP", "trợ cấp thất nghiệp", "hỗ trợ tiền thuê nhà", "khoản vay cho nhân viên", "bảo hiểm cho người thân của nhân viên",
          "phòng tập gym", "căng tin của công ty", "thưởng Tết âm lịch", "xe công ty", "phụ cấp thai sản bổ sung ngoài chế độ nhà nước", "chỗ gửi xe máy", "gói khám sức khỏe cho gia đình",
          "nghỉ phép khi chuyển nhà", "trợ cấp khi nhân viên bị tai nạn ngoài giờ làm", "thưởng sáng kiến cải tiến", "du lịch hằng năm cho gia đình nhân viên", "bồi dưỡng khi làm đêm", "mua nhà trả góp",
          "chương trình đổi quà điểm thưởng", "giờ làm việc vào thứ Bảy", "làm việc ở nước ngoài dài hạn", "học bổng thạc sĩ", "tiền điện thoại cho người thân", "trợ cấp ăn tối khi làm thêm giờ ngày lễ",
          "nghỉ phép năm thưởng thêm theo thâm niên", "bảo hiểm tai nạn 24/24", "tặng quà cưới cho nhân viên", "phụ cấp xăng xe đi công tác trong tỉnh", "ký túc xá cho nhân viên mới", "lương tháng thứ 13",
          "hỗ trợ khám mắt", "tiền thưởng giới thiệu khách hàng", "hỗ trợ sinh con thứ ba", "phúc lợi cho nhân viên nghỉ hưu", "cho mượn laptop mang về nhà dài hạn", "nghỉ không lương một năm",
          "hỗ trợ tiền học lái xe", "phụ cấp tiếng Anh", "đào tạo kỹ năng mềm miễn phí", "hỗ trợ chi phí tang lễ", "voucher mua sắm", "đồng phục", "trợ cấp nuôi con nhỏ", "bảo hiểm nhân thọ",
          "tiền thưởng dự án vượt tiến độ", "xe buýt miễn phí", "tư vấn tâm lý", "bữa sáng miễn phí", "chương trình sức khỏe tinh thần", "hỗ trợ mua điện thoại mới", "nghỉ phép để đi du học",
          "quyền chọn cổ phiếu", "chi phí chuyển nhà khi điều chuyển", "lương hưu bổ sung", "đền bù khi nghỉ việc sớm", "phụ cấp trực Tết", "thưởng cuối năm cố định", "phụ cấp độc hại", "cấp laptop cá nhân vĩnh viễn"]
IN_DOCS = {"chỗ gửi xe máy", "trợ cấp thất nghiệp", "thưởng dự án vượt tiến độ", "hỗ trợ sinh con thứ ba", "phụ cấp thai sản bổ sung ngoài chế độ nhà nước", "trợ cấp nuôi con nhỏ",
           "tiền thưởng giới thiệu khách hàng", "nghỉ không lương một năm", "đào tạo kỹ năng mềm miễn phí", "giờ làm việc vào thứ Bảy", "trợ cấp ăn tối khi làm thêm giờ ngày lễ"}
REFUSE = [x for x in REFUSE if x not in IN_DOCS]  # topics the documents do touch (checked by hand in raw/): they would teach a false refusal
REFUSE_TPL = ["Công ty có {x} không?", "{x} của công ty là bao nhiêu?", "Chính sách về {x} như thế nào?", "cho mình hỏi {x}", "{x} thì sao"]


def refuse():
    corpus = plain(" ".join(open(os.path.join(CUST, "raw", f), encoding="utf-8").read() for f in os.listdir(os.path.join(CUST, "raw")) if f.endswith((".md", ".csv"))).lower())
    items = [x for x in REFUSE if not any(w in corpus for w in [plain(x.lower())] + ([] if len(x.split()) > 3 else []))]
    rnd.shuffle(items)
    cut = int(len(items) * 0.6)
    train, test = [], []
    for x in items[:cut]:
        for tpl in rnd.sample(REFUSE_TPL, 3):
            train.append(row(tpl.format(x=x), f"Tài liệu hiện có của công ty không quy định về {x}."))
    for x in items[cut:]:
        test.append(exam(rnd.choice(REFUSE_TPL).format(x=x), "refuse", "refuse"))
    return train, test


# ---------------------------------------------------------------- date (H6)
DATE_FACTS = [  # fact, question, old, new, effective
    ("thong-bao-noi-bo-04", "Ngân sách team building mỗi nhân viên một năm là bao nhiêu?", "1.350.000 đồng", "1.650.000 đồng", (2026, 12, 7)),
    ("thong-bao-noi-bo-01", "Phụ cấp trực on-call mỗi ca là bao nhiêu?", "2.100.000 đồng", "2.450.000 đồng", (2026, 10, 19)),
    ("thong-bao-noi-bo-02", "Biên bản họp với khách Nhật phải gửi trong bao lâu?", "8 giờ làm việc", "4 giờ làm việc", (2026, 11, 9)),
    ("thong-bao-noi-bo-03", "Mức phạt giao trễ mỗi tuần là bao nhiêu?", "0,4% giá trị hợp đồng", "0,3% giá trị hợp đồng", (2026, 12, 1)),
    ("thong-bao-noi-bo-05", "Hạn nộp báo cáo tuần cho PMO là khi nào?", "16:00 thứ Năm", "15:30 thứ Tư", (2026, 12, 16)),
]


def date():
    import datetime as dt
    days = [dt.date(2026, 10, 1) + dt.timedelta(days=i) for i in range(0, 100)]
    rnd.shuffle(days)
    tr_days, te_days = days[:60], days[60:80]
    dstr = lambda d: f"{d.day:02d}/{d.month:02d}/{d.year}"
    train, test = [], []

    def make(fid, q, old, new, eff, d):
        e = dt.date(*eff)
        qq = f"Hôm nay là {dstr(d)}. {q}"
        if d < e:
            return qq, f"Mức mới chưa tới ngày áp dụng. Hiện vẫn áp dụng {old}; mức mới {new} áp dụng từ {dstr(e)}. {cite_of(fid)}", "before"
        return qq, f"Hiện áp dụng {new}, từ {dstr(e)}. {cite_of(fid)}", "after"

    for fid, q, old, new, eff in DATE_FACTS:
        for d in tr_days:
            qq, done, _w = make(fid, q, old, new, eff, d)
            train.append(row(qq, done))
        for d in te_days:
            qq, done, w = make(fid, q, old, new, eff, d)
            test.append(exam(qq, {"old": old, "new": new, "when": w}, "date"))
    return train, test


# ---------------------------------------------------------------- nodiac (H7)
ABBR = [("phụ cấp", "pc"), ("bao nhiêu", "bn"), ("nhân viên", "nv"), ("thử việc", "tv"), ("không", "ko"), ("được", "dc"), ("thực tập sinh", "intern"), ("làm việc", "lv"), ("công ty", "cty")]


def abbr(s):
    for a, b in ABBR:
        s = re.sub(a, b, s, flags=re.I)
    return s


def nodiac():
    """First trial taught no-diacritic text for 80% of the facts and tested on the other 20%: 60% of the wrong answers were another fact's source, because
    the model had never seen that fact's target after no-diacritic text. Every fact has several training questions, so all but 12% are taught here
    (3 phrasings each, 3 styles) and tested on the exam phrasing (new words); the 12% left out measure what happens for a fact never taught in this style."""
    nrnd = random.Random(31)
    ids = sorted(F)
    nrnd.shuffle(ids)
    n_held = int(len(ids) * 0.12)
    held, taught = ids[:n_held], ids[n_held:]
    train, test = [], []
    for fid in taught:
        qs = list(F[fid]["train_q"])
        nrnd.shuffle(qs)
        qs = (qs * 3)[:3]
        train.append(row(plain(qs[0]), ans_of(fid)))                        # no accents
        train.append(row(plain(abbr(qs[1])).lower(), ans_of(fid)))          # no accents + short words
        train.append(row(abbr(qs[2]).lower(), ans_of(fid)))                 # accents kept, short words only
    for fid in nrnd.sample(taught, 60):
        x = F[fid]
        test.append(exam(plain(x["exam_q"]), ans_of(fid), "nodiac", style="no-accent", seen="fact taught"))
        test.append(exam(plain(abbr(x["exam_q"])).lower(), ans_of(fid), "nodiac", style="abbr", seen="fact taught"))
    for fid in held:
        x = F[fid]
        test.append(exam(plain(x["exam_q"]), ans_of(fid), "nodiac", style="no-accent", seen="fact not taught"))
        test.append(exam(plain(abbr(x["exam_q"])).lower(), ans_of(fid), "nodiac", style="abbr", seen="fact not taught"))
    return train, test


GROUPS = {"parts": parts, "calc": calc, "premise": premise, "clarify": clarify, "refuse": refuse, "date": date, "nodiac": nodiac}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--also", action="append", default=[], help="extra dataset: name=group1,group2 (train rows of those groups only; the exam is always the same)")
    a = ap.parse_args()
    base_train = open(os.path.join(BUILD, "train.jsonl"), encoding="utf-8").read().rstrip("\n").split("\n")
    base_exam = open(os.path.join(BUILD, "exam.jsonl"), encoding="utf-8").read().rstrip("\n").split("\n")
    per_train, syn_exam, stats = {}, [], {}
    for g, fn in GROUPS.items():  # always all groups in the same order, so the held-out rows never change between datasets
        tr, te = fn()
        per_train[g] = tr
        syn_exam += te
        stats[g] = {"train": len(tr), "test": len(te)}
    exam_lines = base_exam + [json.dumps(r, ensure_ascii=False) for r in syn_exam]
    sets = {"ctrl": [], "syn": list(GROUPS)}
    for spec in a.also:
        name, gs = spec.split("=")
        sets[name] = gs.split(",")
    for name, gs in sets.items():
        rows = [r for g in gs for r in per_train[g.split("*")[0]] * (int(g.split("*")[1]) if "*" in g else 1)]  # "parts*2" = those rows twice
        random.Random(7).shuffle(rows)
        d = os.path.join(a.out, name)
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, "train.jsonl"), "w", encoding="utf-8").write("\n".join(base_train + [json.dumps(r, ensure_ascii=False) for r in rows]) + "\n")
        open(os.path.join(d, "exam.jsonl"), "w", encoding="utf-8").write("\n".join(exam_lines) + "\n")
        open(os.path.join(d, "system.txt"), "w", encoding="utf-8").write(SYSTEM + "\n")
        stats.setdefault("sets", {})[name] = {"groups": gs, "train": len(base_train) + len(rows)}
    json.dump({"stats": stats, "base_train": len(base_train), "exam": len(exam_lines)}, open(os.path.join(a.out, "stats.json"), "w"), indent=1)
    print(json.dumps(stats), "exam", len(exam_lines))


if __name__ == "__main__":
    main()
