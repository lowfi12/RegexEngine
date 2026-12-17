from regex_engine.cli import is_vulnerable
from regex_engine.redos import dynamic_check

CORPUS = [
    (r".*.*=.*", True, "Cloudflare outage, July 2019 (group removed)"),
    (r"[+-]?(\d+)*\.\d+%?", True, ""),
    (r'".*``.*``.*"', True, ""),
    (r"(\{\s+)(\S+)(\s+[^}]+\s+\}\s)", True, ""),
    (r"(\s*)((.+)(\s*)(=)(\s*))?(.+)(\()(.*)(\))(\s*)", True, ""),
    (r"(\.\w+)(\s*=\s*)([^;]*)(\s*;)", True, ""),
    (r"SmartWatch *\( *([^;]+) *; *([^;]+) *;", True, "user agent rule, SmartWatch"),
    (
        r"; *([^;/]+) Build[/ ]Huawei(MT1-U06|[A-Z]+\d+[^\);]+)[^\);]*\)",
        True,
        "user agent rule, Huawei",
    ),
    (
        r"(HbbTV)/[0-9]+\.[0-9]+\.[0-9]+ \([^;]*; *(LG)E *; *([^;]*) *;[^;]*;[^;]*;\)",
        True,
        "user agent rule, HbbTV and LG",
    ),
    (
        r"^([a-zA-Z0-9])(([\-.]|[_]+)?([a-zA-Z0-9]+))*(@){1}[a-z0-9]+[.]{1}(([a-z]{2,3})|([a-z]{2,3}[.]{1}[a-z]{2,3}))$",
        True,
        "OWASP ReDoS page, ReGexLib email validator",
    ),
    (
        r"^(([a-z])+.)+[A-Z]([a-z])+$",
        True,
        "OWASP ReDoS page, Java class name validator",
    ),
    (r"\s*[^=]+\s*=", True, ""),
    (r"rgb\(\s*(.+)\s*\)", True, ""),
    (r"^/([^/]+)-([^/]+)/?$", True, ""),
    (r"^-?\d+$", False, ""),
    (r"^[-a-zA-Z0-9_]+$", False, ""),
    (
        r"^(0|25[0-5]|2[0-4][0-9]|1[0-9]?[0-9]?|[1-9][0-9]?)(\.(0|25[0-5]|2[0-4][0-9]|1[0-9]?[0-9]?|[1-9][0-9]?)){3}$",
        False,
        "",
    ),
    (r"^\[[A-F0-9:.]+\]$", False, ""),
    (
        r"^[-!#$%&'*+/=?^_`{}|~A-Za-z0-9]+(\.[-!#$%&'*+/=?^_`{}|~A-Za-z0-9]+)*$",
        False,
        "",
    ),
    (r"^\d\d\d\d(-\d\d(-\d\d(T\d\d(:\d\d(:\d\d)?)?)?)?)?Z$", False, ""),
    (r"^(ab)*$", False, ""),
    (r"^[a-z]+$", False, ""),
    (r"([/?#][^\s]*)?", False, ""),
    (r"([^\s:@/]+(:[^\s:@/]*)?@)?", False, ""),
]
##a lot of these ^^ are taken from SmartWatch and Huawei
##also HbbTv and LG
##email validation patterns as well from OWASP :3
##java classnames form  OWASP asw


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
