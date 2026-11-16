# RegexEngine
Building 3 Regex engines from scratch; Backtracking, NFA and DFA, and a ReDoS detection.

NFA is faster since the backtracking engines explore one route at a time through the pattern (DFS, Depth-first) and only goes back when it fails, so ambiguous patterns ((a+)+b) cause the naive engines to lock themselves into trying the same positions over and over again. The naive engine needs ~917,500 steps for 17 characters, doubling with every a. The NFA instead follows every route at once (BFS, Breadth-First), keeping a set of states that it could be in. A set holds each state only once so that routes that are met are  merged, instead of repeating. Each character is exactly at most one visit per state of the NFA; this is exactly at 6 steps per character on 1 input, this translates to 6,000 steps for 1,000 characters, whereas it was 917,503 steps for 17 characters.


![CI](https://github.com/lowfi12/RegexEngine/actions/workflows/ci.yml/badge.svg)