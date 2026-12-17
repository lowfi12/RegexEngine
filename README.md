# RegexEngine

![CI](https://github.com/lowfi12/RegexEngine/actions/workflows/ci.yml/badge.svg)

Four Regex Engines written from scratch in Python and a tool that detects whether a Regex pattern can lead to a ReDoS (Regex Denial of Service).
```
$ regex-engine check '(a+)+b'
pattern: (a+)+b

nested loops, full match: exponential  <- vulnerable
  attack: '' + 'a' * n + '!'
      n  steps
      4  111
      8  1,791
     16  458,751
     32  gave up (over 2,000,000)

nested loops, search: exponential  <- vulnerable
  attack: '' + 'a' * n + '!'
      n  steps
      4  218
      8  3,574
     16  917,486
     32  gave up (over 2,000,000)

verdict: VULNERABLE
```

![Benchmark of (a+)+b](docs/img/nested_plus.png)

Python's re needs 4.4 seconds to reject 26 a-s against (a+)+b, and every two extra characters lead to it being about ~4 times slower. The NFA in this repo does the rejection in under a milisecond, and it grows linearly with the length of the text. 

## What is ReDoS?

Most Regex Engines, including Python's re and Java's regex, are backtrackers. They attempt one way of matching, and upon failure, they attempt another. For some patterns there are exponentially many ways to try, and an engine can be stuck on a short input for minutes. This is ReDoS (Regular Expression Denial of Service).

Engines built on automata instead, like Google RE2 and Rust Regex Crate, can't be attacked this way because they never try the same thing twice. The NFA and DFA in this project are automata. 

## Install
```
git clone https://github.com/lowfi12/RegexEngine.git
cd RegexEngine
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

("pip install -e ".[dev]" also installs the tests and benchmarks :3)

## How to check a pattern?
```
regex-engine check 'PATTERN'
```

Use single quotes!!
Exit Code (0-Safe, 1-Vunerable, 2-Pattern failed to be read)

A vunerability means that the input made the backtracker do operations that last more than linear time, either through matching the whole text (re.fullmatch) or searching for a match anywhere in it (re.search).

Search is where a lot of normal looking patterns get caught. [a-z]+@[a-z]+ works fine in full matches but searching 20,000 letters with no @ makes a backtracker restart every position. re.search takes about a third of a second. If you anchor it as ^[a-z]+@[a-z]+$ it comes out safe. 

If you only ever use full matching, add --fullmatch, and the report generates only that.

If your pattern starts with a -, put -- before it, otherwise it gets read as an option. (E.g regex-engine check -- '-?\d+')

## How to use the engines?
```
from regex_engine.nfa import fullmatch_nfa, search_nfa

fullmatch_nfa("(a+)+b", "a"*10_000)
search_nfa(r"\d+", "order 2026 shipped")
```
Every engine has a fullmatch and a search that return True or False. They understand literals, ```.```, ```|```, groups, ```* + ?```, ```{n}```, ```{n,}```, ```{n,m}```, classes like ```[a-z],[^...], \d \w \s``` and their opposites and escapes, also ```^``` and ```$```. 

## How does it work?
Every engine has one parser that turns a pattern into a tree. 

The backtracking engine prevents exponential backtracking on individual matches through recording which positions it has already visited. However, search mode still starts a fresh match at every position. 

The Naive Backtracker is not optimized like that. It explores every possible path and counts every step. (This is a good comparison against Python's re)

The NFA works differently because it is an automata. Its repetitions are represented as star operations in a graph of states. Instead of following a single path (like DFS)  it tracks all active states at the same time, advancing them together for each character. On (a+)+b, this takes 6 steps per character. 

The DFA caches previously computed state sets, avoiding the need to calculate the same transitions over and over again. Its ~6.6 times faster than the NFA on longer inputs. 

The checker works in two steps, first it reads the tree and looks for the shapes that may cause issues:
- A loop inside of a loop 
- A choice inside a loop where both branches start the same way
- two loops that can share a run of the same character think .*.*=.* even with a fixed character between them like ```-``` in ```^/([^/]+)-([^/]+)/?$```

It also tries every loop on its own, since one loop is enough to be slow in search. To prevent false positives (because shapes alone can give false alarms) it attacks each suspect and builds a string that has to fail at the end, so it runs it through the naive engine at 4,8,16...256 characters and looks at step growth. It then utilizes basic algorithmic theory, if doubling the length makes the steps ~4 times bigger then it is quadratic. If it keeps speeding up or gives up after 2 million steps its exponential, etc.

## RESULTS

| pattern | n | Python re | naive backtracker | tutorial backtracker | NFA | lazy DFA |
| --- | --- | --- | --- | --- | --- | --- |
| `(a+)+b` | 26 | 4,428 ms | gave up | 2 ms | < 1 ms | < 1 ms |
| `(a\|a)*b` | 24 | 2,210 ms | gave up | < 1 ms | < 1 ms | < 1 ms |
| `(a\|aa)*b` | 35 | 3,327 ms | gave up | 3 ms | < 1 ms | < 1 ms |
| `.*(.*=.*)` | 3000 | 3,172 ms | gave up | timeout | 4 ms | < 1 ms |


The ^ above are specific to my laptop (Intel i5 processor), each run is a separate process that stops after 5 seconds, because once re gets stuck nothing in the program can stop it. To rerun it do: `python bench/redos_bench.py`, then `python bench/plot.py`.

<p align="center">
  <img src="docs/img/overlapping_alt.png" width="49%"> <img src="docs/img/fibonacci_alt.png" width="49%">
</p>
<p align="center">
  <img src="docs/img/cloudflare.png" width="49%">
</p>

The backtracking engine handles exponential patterns well but it times out on `.*(.*=.*)` at 500 characters, because the search starts over. Only NFA and DFA are safe to use on input you don't necessarily control.

I tested the checker on 24 patterns (a lot of them are from real incidents like 2019 Cloudflare, user-agent rules for SmartWatch, Huawei, HbbTV devices, and the email and Java class name validators from OWASP) [OWASP ReDos page](https://community.owasp.org/attacks/Regular_expression_Denial_of_Service_-_ReDoS)

It flags vulnerable ones correctly, but 24, is a small set so I'm probably gonna add a lot more. `python bench/corpus.py` prints the full table and the tests fail if the checker misses a test or flags a safe one. 

An intial version caught only 12 of the 14, but I fixed it (It had an issue with two loops when it ocurred that they had a fixed character between them like '-' in `^/([^/]+)-([^/]+)/?$`, but its fixed now)

Also, note that these are pure python engines, so they're gonna be slow. 

## Run 
```
pip install -e ".[dev]"
pytest
```

There's 1,465 tests and it takes ~1 minute. They compare each engine against re on a fixed table of cases and on random patterns and text generated with Hypothesis.


### Credits

I used James Smith's *Build your own Regular Expression Engines* and Russ Cox's literature.

