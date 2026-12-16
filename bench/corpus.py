from regex_engine.cli import is_vulnerable
from regex_engine.redos import dynamic_check

# Each entry is (pattern, vulnerable, source).
# vulnerable is True or False, or None while you haven't labelled it yet.
# Label a pattern before you run this report on it, not after.
CORPUS = [
    (r".*.*=.*", None, ""),
    (r"[+-]?(\d+)*\.\d+%?", None, ""),
    (r'".*``.*``.*"', None, ""),
    (r"(\{\s+)(\S+)(\s+[^}]+\s+\}\s)", None, ""),
    (r"(\s*)((.+)(\s*)(=)(\s*))?(.+)(\()(.*)(\))(\s*)", None, ""),
    (r"(\.\w+)(\s*=\s*)([^;]*)(\s*;)", None, ""),
    (r"SmartWatch *\( *([^;]+) *; *([^;]+) *;", None, ""),
    (r"; *([^;/]+) Build[/ ]Huawei(MT1-U06|[A-Z]+\d+[^\);]+)[^\);]*\)", None, ""),
    (
        r"(HbbTV)/[0-9]+\.[0-9]+\.[0-9]+ \([^;]*; *(LG)E *; *([^;]*) *;[^;]*;[^;]*;\)",
        None,
        "",
    ),
    (
        r"^([a-zA-Z0-9])(([\-.]|[_]+)?([a-zA-Z0-9]+))*(@){1}[a-z0-9]+[.]{1}(([a-z]{2,3})|([a-z]{2,3}[.]{1}[a-z]{2,3}))$",
        None,
        "",
    ),
    (r"^(([a-z])+.)+[A-Z]([a-z])+$", None, ""),
    (r"\s*[^=]+\s*=", None, ""),
    (r"rgb\(\s*(.+)\s*\)", None, ""),
    (r"^/([^/]+)-([^/]+)/?$", None, ""),
    (r"^-?\d+$", None, ""),
    (r"^[-a-zA-Z0-9_]+$", None, ""),
    (
        r"^(0|25[0-5]|2[0-4][0-9]|1[0-9]?[0-9]?|[1-9][0-9]?)(\.(0|25[0-5]|2[0-4][0-9]|1[0-9]?[0-9]?|[1-9][0-9]?)){3}$",
        None,
        "",
    ),
    (r"^\[[A-F0-9:.]+\]$", None, ""),
    (
        r"^[-!#$%&'*+/=?^_`{}|~A-Za-z0-9]+(\.[-!#$%&'*+/=?^_`{}|~A-Za-z0-9]+)*$",
        None,
        "",
    ),
    (r"^\d\d\d\d(-\d\d(-\d\d(T\d\d(:\d\d(:\d\d)?)?)?)?)?Z$", None, ""),
    (r"^(ab)*$", None, ""),
    (r"^[a-z]+$", None, ""),
    (r"([/?#][^\s]*)?", None, ""),
    (r"([^\s:@/]+(:[^\s:@/]*)?@)?", None, ""),
]


def detected(pattern):
    return any(is_vulnerable(r["verdict"]) for r in dynamic_check(pattern))


def labelled(corpus):
    return [entry for entry in corpus if entry[1] is not None]


def run(corpus):
    return [
        (pattern, label, detected(pattern)) for pattern, label, _ in labelled(corpus)
    ]


def scores(rows):
    tp = sum(1 for _, label, found in rows if label and found)
    fp = sum(1 for _, label, found in rows if not label and found)
    fn = sum(1 for _, label, found in rows if label and not found)
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    return tp, fp, fn, precision, recall


def yes_no(value):
    return "yes" if value else "no"


def main():
    rows = run(CORPUS)
    print("you  tool  pattern")
    for pattern, label, found in rows:
        mark = "" if label == found else "  <- DISAGREE"
        print(f"{yes_no(label):>3}  {yes_no(found):>4}  {pattern}{mark}")
    tp, fp, fn, precision, recall = scores(rows)
    print()
    print(f"labelled: {len(rows)} of {len(CORPUS)}")
    print(f"caught: {tp}  false alarms: {fp}  missed: {fn}")
    print(f"precision: {precision:.2f}  recall: {recall:.2f}")


if __name__ == "__main__":
    main()
