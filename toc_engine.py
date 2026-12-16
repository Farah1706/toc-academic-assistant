"""

Main recognition engine for the academic command language. The file implements
the required TOC models: regex, DFA, NFA, CFG parser, PDA, shift-reduce parser,
SLR(1) LR parser, Turing-machine examples, and test cases.

"""
import re
import sys

# ---------------------------------------------------------------------------
# 1. LANGUAGE DESIGN  (Part 1)
# ---------------------------------------------------------------------------
# The recognizers work at the token level: each valid word is one symbol.
# This is the same idea used by compiler front-ends, where a lexer turns
# characters into tokens before the parser or automata consume them.

SIGMA = [
    "show", "my", "grades", "gpa",
    "register", "drop", "search", "course",
    "open", "timetable", "blackboard", "logout",
]
SIGMA_SET = set(SIGMA)

# The finite language L (all 8 valid commands, written as strings).
LANGUAGE = [
    "show my grades",
    "show my gpa",
    "register course",
    "drop course",
    "search course",
    "open timetable",
    "open blackboard",
    "logout",
]

# ---------------------------------------------------------------------------
# 2. NORMALIZATION + TOKENIZER (LEXICAL ANALYSIS)
# ---------------------------------------------------------------------------

def normalize(text):
    """Lowercase the input and collapse all whitespace to single spaces.
    Example: 'SHOW   MY   GRADES ' -> 'show my grades'
    """
    if text is None:
        return ""
    return " ".join(text.lower().split())


def tokenize(text):
    """Split the normalized text into tokens and report unknown words.

    Returns (tokens, unknown_words).
    A word that is not in the alphabet SIGMA is a LEXICAL ERROR
    (like an illegal character in a compiler).
    """
    norm = normalize(text)
    if norm == "":
        return [], []
    tokens = norm.split(" ")
    unknown = [t for t in tokens if t not in SIGMA_SET]
    return tokens, unknown


# ---------------------------------------------------------------------------
# 3. REGULAR EXPRESSION  (Part 2)
# ---------------------------------------------------------------------------
# One regular expression that generates exactly the 8 commands.
# fullmatch() means the WHOLE string must match (same idea as ^...$).

REGEX_PATTERN = (
    r"show my (grades|gpa)"
    r"|(register|drop|search) course"
    r"|open (timetable|blackboard)"
    r"|logout"
)
_REGEX = re.compile(REGEX_PATTERN)


def regex_check(text):
    """True if the normalized text matches the regular expression exactly."""
    norm = normalize(text)
    return _REGEX.fullmatch(norm) is not None


# ---------------------------------------------------------------------------
# 4. DFA (DETERMINISTIC FINITE AUTOMATON)  (Parts 2, 3)
# ---------------------------------------------------------------------------
# Formal definition: M = (Q, SIGMA, delta, q0, F)
#   Q  = {A, B, C, D, E, F, X}
#   q0 = A          (start state, nothing read yet)
#   F  = {F}        (accept state = a complete valid command)
#   X  = trap/dead state (any invalid move goes here and never leaves)
#
# State meanings:
#   A : start
#   B : read "show"
#   C : read "show my"
#   D : read a course verb (register / drop / search)
#   E : read "open"
#   F : complete valid command  (ACCEPT)
#   X : dead state              (REJECT)

DFA_STATES = ["A", "B", "C", "D", "E", "F", "X"]
DFA_START = "A"
DFA_ACCEPT = {"F"}
DFA_TRAP = "X"

DFA_STATE_MEANING = {
    "A": "start (nothing read yet)",
    "B": "read 'show'",
    "C": "read 'show my'",
    "D": "read a course verb (register/drop/search)",
    "E": "read 'open'",
    "F": "complete valid command (ACCEPT)",
    "X": "dead / trap state (REJECT)",
}

DFA_DELTA = {}


def _d(src, tokens, dst):
    for tok in tokens.split():
        DFA_DELTA[(src, tok)] = dst


_d("A", "show", "B")
_d("A", "register drop search", "D")
_d("A", "open", "E")
_d("A", "logout", "F")
_d("B", "my", "C")
_d("C", "grades gpa", "F")
_d("D", "course", "F")
_d("E", "timetable blackboard", "F")
# Every transition that is not listed above goes to the trap state X.
# (This includes every move out of F, so extra words are rejected.)


def dfa_step(state, token):
    """delta(state, token). Missing entries go to the trap state X."""
    return DFA_DELTA.get((state, token), DFA_TRAP)


def dfa_run(tokens):
    """Run the DFA on a token list. Returns (accepted, trace, final_state).
    trace = list of {"from", "token", "to"} dictionaries (one per token).
    """
    state = DFA_START
    trace = []
    for tok in tokens:
        nxt = dfa_step(state, tok)
        trace.append({"from": state, "token": tok, "to": nxt})
        state = nxt
    return state in DFA_ACCEPT, trace, state


def dfa_table():
    """Transition table as rows for display: state x every token in SIGMA."""
    rows = []
    for s in DFA_STATES:
        row = {"state": s, "moves": {}}
        for tok in SIGMA:
            row["moves"][tok] = dfa_step(s, tok)
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# 5. NFA (NONDETERMINISTIC FINITE AUTOMATON with epsilon moves)  (Parts 2, 3)
# ---------------------------------------------------------------------------
# Formal definition: N = (Q, SIGMA, delta, q0, F)
#   Q  = {q0..q9},  q0 = start,  F = {q9}
#
# The nondeterminism: from q0 the NFA takes EPSILON moves into four parallel
# branches at the same time (one branch per command family). The machine
# "guesses" which type of command is coming; wrong branches simply die.
#
#   q0 -eps-> q1 -show-> q2 -my-> q3 -grades/gpa-------> q9 (accept)
#   q0 -eps-> q4 -register/drop/search-> q5 -course----> q9
#   q0 -eps-> q6 -open-> q7 -timetable/blackboard------> q9
#   q0 -eps-> q8 -logout-------------------------------> q9

EPS = "eps"

NFA_DELTA = {
    "q0": {EPS: {"q1", "q4", "q6", "q8"}},
    "q1": {"show": {"q2"}},
    "q2": {"my": {"q3"}},
    "q3": {"grades": {"q9"}, "gpa": {"q9"}},
    "q4": {"register": {"q5"}, "drop": {"q5"}, "search": {"q5"}},
    "q5": {"course": {"q9"}},
    "q6": {"open": {"q7"}},
    "q7": {"timetable": {"q9"}, "blackboard": {"q9"}},
    "q8": {"logout": {"q9"}},
    "q9": {},
}
NFA_STATES = ["q0", "q1", "q2", "q3", "q4", "q5", "q6", "q7", "q8", "q9"]
NFA_START = "q0"
NFA_ACCEPT = {"q9"}


def eps_closure(states):
    """All states reachable from `states` using only epsilon moves."""
    result = set(states)
    stack = list(states)
    while stack:
        s = stack.pop()
        for t in NFA_DELTA.get(s, {}).get(EPS, set()):
            if t not in result:
                result.add(t)
                stack.append(t)
    return result


def nfa_run(tokens):
    """Simulate the NFA (subset simulation). Returns (accepted, steps).
    steps = list of {"token": tok or None, "states": sorted list}.
    Step 0 is the epsilon-closure of the start state (token = None).
    """
    current = eps_closure({NFA_START})
    steps = [{"token": None, "states": sorted(current)}]
    for tok in tokens:
        nxt = set()
        for s in current:
            nxt |= NFA_DELTA.get(s, {}).get(tok, set())
        current = eps_closure(nxt)
        steps.append({"token": tok, "states": sorted(current)})
        if not current:            # every branch died -> reject early
            break
    accepted = len(steps) == len(tokens) + 1 and bool(current & NFA_ACCEPT)
    return accepted, steps


def nfa_table():
    """NFA transition table rows for display (with an epsilon column)."""
    symbols = [EPS] + SIGMA
    rows = []
    for s in NFA_STATES:
        row = {"state": s, "moves": {}}
        for sym in symbols:
            targets = NFA_DELTA.get(s, {}).get(sym, set())
            row["moves"][sym] = ",".join(sorted(targets)) if targets else "-"
        rows.append(row)
    return rows


# ---------------------------------------------------------------------------
# 6. CFG (CONTEXT-FREE GRAMMAR) + RECURSIVE-DESCENT PARSER (TOP-DOWN)
#    (Parts 4, 5)
# ---------------------------------------------------------------------------
# G = (V, SIGMA, R, S)
#   V (non-terminals) = {S, ShowCommand, CourseCommand, OpenCommand,
#                        LogoutCommand, Info, CourseVerb, OpenObject}
#   Start symbol      = S
#   Productions R:
#     S            -> ShowCommand | CourseCommand | OpenCommand | LogoutCommand
#     ShowCommand  -> show my Info
#     Info         -> grades | gpa
#     CourseCommand-> CourseVerb course
#     CourseVerb   -> register | drop | search
#     OpenCommand  -> open OpenObject
#     OpenObject   -> timetable | blackboard
#     LogoutCommand-> logout
#
# The grammar is LL(1): the FIRST token always tells the parser which
# production to use, so recursive descent needs no backtracking.

NONTERMINALS = {
    "S", "ShowCommand", "CourseCommand", "OpenCommand",
    "LogoutCommand", "Info", "CourseVerb", "OpenObject",
}

GRAMMAR_TEXT = [
    "S -> ShowCommand | CourseCommand | OpenCommand | LogoutCommand",
    "ShowCommand -> show my Info",
    "Info -> grades | gpa",
    "CourseCommand -> CourseVerb course",
    "CourseVerb -> register | drop | search",
    "OpenCommand -> open OpenObject",
    "OpenObject -> timetable | blackboard",
    "LogoutCommand -> logout",
]


class _Parser:
    """Recursive-descent (top-down) parser for the grammar above.

    Builds a parse tree and records every production it applies, in
    leftmost order, so we can also show the leftmost derivation.
    """

    def __init__(self, tokens):
        self.tokens = tokens
        self.i = 0
        self.applied = []          # list of (LHS, [RHS symbols]) in order

    # ---- helpers ----------------------------------------------------------
    def look(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def eat(self, expected):
        tok = self.look()
        if tok == expected:
            self.i += 1
            return {"label": expected, "terminal": True, "children": []}
        if tok is None:
            raise SyntaxError(
                "incomplete command: expected '%s' but the input ended" % expected)
        raise SyntaxError("expected '%s' but found '%s'" % (expected, tok))

    def apply(self, lhs, rhs):
        self.applied.append((lhs, list(rhs)))

    # ---- one method per non-terminal --------------------------------------
    def parse_S(self):
        tok = self.look()
        if tok == "show":
            self.apply("S", ["ShowCommand"])
            return {"label": "S", "terminal": False,
                    "children": [self.parse_ShowCommand()]}
        if tok in ("register", "drop", "search"):
            self.apply("S", ["CourseCommand"])
            return {"label": "S", "terminal": False,
                    "children": [self.parse_CourseCommand()]}
        if tok == "open":
            self.apply("S", ["OpenCommand"])
            return {"label": "S", "terminal": False,
                    "children": [self.parse_OpenCommand()]}
        if tok == "logout":
            self.apply("S", ["LogoutCommand"])
            return {"label": "S", "terminal": False,
                    "children": [self.parse_LogoutCommand()]}
        if tok is None:
            raise SyntaxError("empty command: nothing to parse")
        raise SyntaxError("no valid command starts with '%s'" % tok)

    def parse_ShowCommand(self):
        self.apply("ShowCommand", ["show", "my", "Info"])
        kids = [self.eat("show"), self.eat("my"), self.parse_Info()]
        return {"label": "ShowCommand", "terminal": False, "children": kids}

    def parse_Info(self):
        tok = self.look()
        if tok in ("grades", "gpa"):
            self.apply("Info", [tok])
            return {"label": "Info", "terminal": False,
                    "children": [self.eat(tok)]}
        if tok is None:
            raise SyntaxError(
                "incomplete command: expected 'grades' or 'gpa' after 'show my'")
        raise SyntaxError(
            "expected 'grades' or 'gpa' after 'show my' but found '%s'" % tok)

    def parse_CourseCommand(self):
        self.apply("CourseCommand", ["CourseVerb", "course"])
        kids = [self.parse_CourseVerb(), self.eat("course")]
        return {"label": "CourseCommand", "terminal": False, "children": kids}

    def parse_CourseVerb(self):
        tok = self.look()   # guaranteed to be register/drop/search here
        self.apply("CourseVerb", [tok])
        return {"label": "CourseVerb", "terminal": False,
                "children": [self.eat(tok)]}

    def parse_OpenCommand(self):
        self.apply("OpenCommand", ["open", "OpenObject"])
        kids = [self.eat("open"), self.parse_OpenObject()]
        return {"label": "OpenCommand", "terminal": False, "children": kids}

    def parse_OpenObject(self):
        tok = self.look()
        if tok in ("timetable", "blackboard"):
            self.apply("OpenObject", [tok])
            return {"label": "OpenObject", "terminal": False,
                    "children": [self.eat(tok)]}
        if tok is None:
            raise SyntaxError(
                "incomplete command: expected 'timetable' or 'blackboard' after 'open'")
        raise SyntaxError(
            "expected 'timetable' or 'blackboard' after 'open' but found '%s'" % tok)

    def parse_LogoutCommand(self):
        self.apply("LogoutCommand", ["logout"])
        return {"label": "LogoutCommand", "terminal": False,
                "children": [self.eat("logout")]}


def _derivation_from(applied):
    """Replay the applied productions to build the leftmost derivation.
    Returns a list of sentential forms as strings: S => ShowCommand => ...
    """
    forms = [["S"]]
    current = ["S"]
    for lhs, rhs in applied:
        for idx, sym in enumerate(current):
            if sym == lhs:                       # leftmost occurrence
                current = current[:idx] + rhs + current[idx + 1:]
                break
        forms.append(list(current))
    return [" ".join(f) for f in forms]


def cfg_parse(tokens):
    """Parse a token list with the CFG.
    Returns (ok, tree_or_None, derivation_list, error_message_or_None).
    """
    parser = _Parser(tokens)
    try:
        tree = parser.parse_S()
        if parser.i < len(tokens):
            raise SyntaxError(
                "unexpected extra word '%s' after a complete command"
                % tokens[parser.i])
        return True, tree, _derivation_from(parser.applied), None
    except SyntaxError as err:
        return False, None, _derivation_from(parser.applied), str(err)


# ---------------------------------------------------------------------------
# 7. PDA (PUSHDOWN AUTOMATON) - built from the CFG  (Part 6)
# ---------------------------------------------------------------------------
# Standard construction "CFG -> PDA" (top-down / LL style):
#   * one main state p, stack starts with the start symbol S
#   * if the TOP of the stack is a non-terminal A:
#         pop A, push the right-hand side of a production A -> alpha
#         (because the grammar is LL(1) we can pick the production
#          deterministically by looking at the next input token)
#   * if the TOP of the stack is a terminal a:
#         it must MATCH the next input token -> pop it and consume the token
#   * ACCEPT when the stack is empty AND all input is consumed.
#
# PREDICT[(A, lookahead)] = right-hand side to push.

PDA_PREDICT = {
    ("S", "show"): ["ShowCommand"],
    ("S", "register"): ["CourseCommand"],
    ("S", "drop"): ["CourseCommand"],
    ("S", "search"): ["CourseCommand"],
    ("S", "open"): ["OpenCommand"],
    ("S", "logout"): ["LogoutCommand"],
    ("ShowCommand", "show"): ["show", "my", "Info"],
    ("Info", "grades"): ["grades"],
    ("Info", "gpa"): ["gpa"],
    ("CourseCommand", "register"): ["CourseVerb", "course"],
    ("CourseCommand", "drop"): ["CourseVerb", "course"],
    ("CourseCommand", "search"): ["CourseVerb", "course"],
    ("CourseVerb", "register"): ["register"],
    ("CourseVerb", "drop"): ["drop"],
    ("CourseVerb", "search"): ["search"],
    ("OpenCommand", "open"): ["open", "OpenObject"],
    ("OpenObject", "timetable"): ["timetable"],
    ("OpenObject", "blackboard"): ["blackboard"],
    ("LogoutCommand", "logout"): ["logout"],
}


def pda_run(tokens):
    """Simulate the PDA. Returns (accepted, steps).
    Each step = {"stack": [top first], "input": [remaining], "action": text}.
    """
    stack = ["S"]            # top of stack = END of this list
    i = 0
    steps = []

    def snap(action):
        steps.append({
            "stack": list(reversed(stack)),      # show top first
            "input": tokens[i:],
            "action": action,
        })

    snap("start: push S")
    guard = 0
    while True:
        guard += 1
        if guard > 100:                                   # safety net
            snap("reject: too many steps")
            return False, steps
        if not stack:
            if i == len(tokens):
                snap("accept: empty stack + input consumed")
                return True, steps
            snap("reject: stack empty but input '%s...' remains" % tokens[i])
            return False, steps
        top = stack[-1]
        look = tokens[i] if i < len(tokens) else None
        if top in NONTERMINALS:
            rhs = PDA_PREDICT.get((top, look))
            if rhs is None:
                if look is None:
                    snap("reject: input ended while expecting %s" % top)
                else:
                    snap("reject: no rule for (%s, '%s')" % (top, look))
                return False, steps
            stack.pop()
            for sym in reversed(rhs):
                stack.append(sym)
            snap("expand %s -> %s (pop %s, push %s)"
                 % (top, " ".join(rhs), top, " ".join(rhs)))
        else:                                             # top is a terminal
            if look == top:
                stack.pop()
                i += 1
                snap("match '%s' (pop it, consume input)" % top)
            else:
                if look is None:
                    snap("reject: expected '%s' but input ended" % top)
                else:
                    snap("reject: top of stack '%s' != input '%s'" % (top, look))
                return False, steps


def pda_transitions_text():
    """Human-readable PDA transition list (deduplicated) for display."""
    seen = set()
    rows = []
    for (lhs, _la), rhs in sorted(PDA_PREDICT.items()):
        key = (lhs, tuple(rhs))
        if key in seen:
            continue
        seen.add(key)
        rows.append({
            "read": "eps",
            "pop": lhs,
            "push": " ".join(rhs),
            "kind": "expand (rule %s -> %s)" % (lhs, " ".join(rhs)),
        })
    for t in SIGMA:
        rows.append({"read": t, "pop": t, "push": "eps",
                     "kind": "match terminal '%s'" % t})
    return rows


# ---------------------------------------------------------------------------
# 8. SHIFT-REDUCE PARSER (BOTTOM-UP parsing demonstration)  (Part 5)
# ---------------------------------------------------------------------------
# The bottom-up parser does the opposite of the PDA above:
#   SHIFT  = push the next input token onto the stack
#   REDUCE = if the top of the stack matches the right-hand side of a rule,
#            replace it with the left-hand side
#   ACCEPT = stack is exactly [S] and all input is consumed
#
# This is the intuitive shift-reduce demonstration. The FORMAL, table-driven
# LR(1) version (with a real ACTION/GOTO table) is section 9 below.

SR_PRODUCTIONS = [
    ("ShowCommand", ["show", "my", "Info"]),
    ("CourseCommand", ["CourseVerb", "course"]),
    ("OpenCommand", ["open", "OpenObject"]),
    ("Info", ["grades"]),
    ("Info", ["gpa"]),
    ("CourseVerb", ["register"]),
    ("CourseVerb", ["drop"]),
    ("CourseVerb", ["search"]),
    ("OpenObject", ["timetable"]),
    ("OpenObject", ["blackboard"]),
    ("LogoutCommand", ["logout"]),
    ("S", ["ShowCommand"]),
    ("S", ["CourseCommand"]),
    ("S", ["OpenCommand"]),
    ("S", ["LogoutCommand"]),
]


def shift_reduce_run(tokens):
    """Bottom-up / shift-reduce parse. Returns (accepted, steps)."""
    stack = []
    i = 0
    steps = []

    def snap(action):
        steps.append({"stack": list(stack), "input": tokens[i:],
                      "action": action})

    def try_reduce():
        input_done = i >= len(tokens)
        for lhs, rhs in sorted(SR_PRODUCTIONS, key=lambda p: -len(p[1])):
            if lhs == "S" and not (input_done and len(stack) == 1):
                continue           # S-rules only at the very end
            n = len(rhs)
            if len(stack) >= n and stack[-n:] == rhs:
                del stack[-n:]
                stack.append(lhs)
                snap("reduce %s -> %s" % (lhs, " ".join(rhs)))
                return True
        return False

    snap("start")
    guard = 0
    while True:
        guard += 1
        if guard > 200:
            snap("reject: too many steps")
            return False, steps
        while try_reduce():
            pass
        if stack == ["S"] and i >= len(tokens):
            snap("accept")
            return True, steps
        if i < len(tokens):
            stack.append(tokens[i])
            i += 1
            snap("shift '%s'" % stack[-1])
        else:
            snap("reject: no shift possible and no rule matches")
            return False, steps


# ---------------------------------------------------------------------------
# 9. SLR(1) LR PARSER - TABLE-DRIVEN  (Part 5: "LR parsing table")
# ---------------------------------------------------------------------------
# This is a REAL bottom-up LR parser. Nothing here is hand-typed magic: the
# ACTION and GOTO tables are GENERATED from the grammar, using the classic
# construction:
#     1. augment the grammar with S' -> S
#     2. build the canonical collection of LR(0) item sets (closure + goto)
#     3. compute FOLLOW sets
#     4. fill ACTION/GOTO:
#          - shift on a terminal after the dot
#          - reduce by rule p on every terminal in FOLLOW(lhs) at a complete item
#          - accept on $ at the item  S' -> S .
# The parser then runs purely by looking up ACTION[state, token] and
# GOTO[state, nonterminal] - the definition of "table-driven".
#
# Because the tables are generated, they are provably correct for THIS grammar,
# and LR_CONFLICTS is empty (the grammar is SLR(1)).

# Augmented grammar. Index 0 is the augmentation S' -> S.
LR_PRODUCTIONS = [
    ("S'", ["S"]),                                  # 0
    ("S", ["ShowCommand"]),                         # 1
    ("S", ["CourseCommand"]),                       # 2
    ("S", ["OpenCommand"]),                         # 3
    ("S", ["LogoutCommand"]),                       # 4
    ("ShowCommand", ["show", "my", "Info"]),        # 5
    ("Info", ["grades"]),                           # 6
    ("Info", ["gpa"]),                              # 7
    ("CourseCommand", ["CourseVerb", "course"]),    # 8
    ("CourseVerb", ["register"]),                   # 9
    ("CourseVerb", ["drop"]),                       # 10
    ("CourseVerb", ["search"]),                     # 11
    ("OpenCommand", ["open", "OpenObject"]),        # 12
    ("OpenObject", ["timetable"]),                  # 13
    ("OpenObject", ["blackboard"]),                 # 14
    ("LogoutCommand", ["logout"]),                  # 15
]

LR_NONTERMINALS = ["S'", "S", "ShowCommand", "CourseCommand", "OpenCommand",
                   "LogoutCommand", "Info", "CourseVerb", "OpenObject"]
LR_NT_SET = set(LR_NONTERMINALS)
LR_TERMINALS = list(SIGMA)            # $ (end marker) handled separately
END = "$"

# Grammar symbols that a dot can move over (every terminal, every
# non-terminal except the augmented start which never appears on a RHS).
_LR_SYMBOLS = LR_TERMINALS + [nt for nt in LR_NONTERMINALS if nt != "S'"]


def _lr_first_of(symbol, first):
    """FIRST of a single symbol (no epsilon productions in this grammar)."""
    if symbol not in LR_NT_SET:
        return {symbol}
    return set(first[symbol])


def _lr_first_sets():
    first = {nt: set() for nt in LR_NONTERMINALS}
    changed = True
    while changed:
        changed = False
        for lhs, rhs in LR_PRODUCTIONS:
            add = _lr_first_of(rhs[0], first) if rhs else set()
            if not add <= first[lhs]:
                first[lhs] |= add
                changed = True
    return first


def _lr_follow_sets(first):
    follow = {nt: set() for nt in LR_NONTERMINALS}
    follow["S'"].add(END)
    changed = True
    while changed:
        changed = False
        for lhs, rhs in LR_PRODUCTIONS:
            for idx, sym in enumerate(rhs):
                if sym not in LR_NT_SET:
                    continue
                beta = rhs[idx + 1:]
                add = _lr_first_of(beta[0], first) if beta else set(follow[lhs])
                if not add <= follow[sym]:
                    follow[sym] |= add
                    changed = True
    return follow


def _lr_closure(items):
    """LR(0) closure of a set of items. An item = (production_index, dot)."""
    items = set(items)
    changed = True
    while changed:
        changed = False
        for (p, dot) in list(items):
            _lhs, rhs = LR_PRODUCTIONS[p]
            if dot < len(rhs) and rhs[dot] in LR_NT_SET:
                for j, (l2, _r2) in enumerate(LR_PRODUCTIONS):
                    if l2 == rhs[dot] and (j, 0) not in items:
                        items.add((j, 0))
                        changed = True
    return frozenset(items)


def _lr_goto(items, symbol):
    """GOTO(items, symbol): advance the dot over `symbol`, then close."""
    moved = set()
    for (p, dot) in items:
        _lhs, rhs = LR_PRODUCTIONS[p]
        if dot < len(rhs) and rhs[dot] == symbol:
            moved.add((p, dot + 1))
    return _lr_closure(moved) if moved else frozenset()


def _build_lr_tables():
    """Generate the canonical LR(0) collection and the SLR(1) ACTION/GOTO
    tables. Returns (states, action, goto, transitions, conflicts).
    """
    first = _lr_first_sets()
    follow = _lr_follow_sets(first)

    start = _lr_closure({(0, 0)})
    states = [start]
    index = {start: 0}
    transitions = {}                      # (state_idx, symbol) -> state_idx
    queue = [start]
    while queue:
        I = queue.pop(0)
        i = index[I]
        for X in _LR_SYMBOLS:
            J = _lr_goto(I, X)
            if not J:
                continue
            if J not in index:
                index[J] = len(states)
                states.append(J)
                queue.append(J)
            transitions[(i, X)] = index[J]

    action = {}                           # (state, terminal) -> tuple
    goto = {}                             # (state, nonterminal) -> state
    conflicts = []

    def set_action(key, value):
        if key in action and action[key] != value:
            conflicts.append((key, action[key], value))
        else:
            action[key] = value

    for i, I in enumerate(states):
        for (p, dot) in I:
            lhs, rhs = LR_PRODUCTIONS[p]
            if dot < len(rhs):
                a = rhs[dot]
                if a not in LR_NT_SET:               # terminal -> shift
                    j = transitions.get((i, a))
                    if j is not None:
                        set_action((i, a), ("shift", j))
            else:                                    # complete item
                if lhs == "S'":
                    set_action((i, END), ("accept",))
                else:
                    for a in follow[lhs]:
                        set_action((i, a), ("reduce", p))
        for A in LR_NONTERMINALS:
            j = transitions.get((i, A))
            if j is not None:
                goto[(i, A)] = j

    return states, action, goto, transitions, conflicts, first, follow


(_LR_STATES, LR_ACTION, LR_GOTO, _LR_TRANS,
 LR_CONFLICTS, LR_FIRST, LR_FOLLOW) = _build_lr_tables()


def lr_parse(tokens):
    """Table-driven SLR(1) parse. Returns (accepted, steps).
    Each step = {"states", "symbols", "input", "action"}.
    """
    inp = list(tokens) + [END]
    state_stack = [0]
    symbol_stack = []
    i = 0
    steps = []

    def snap(action):
        steps.append({
            "states": list(state_stack),
            "symbols": list(symbol_stack),
            "input": inp[i:],
            "action": action,
        })

    snap("start in state 0")
    guard = 0
    while True:
        guard += 1
        if guard > 500:
            snap("reject: too many steps")
            return False, steps
        s = state_stack[-1]
        a = inp[i]
        act = LR_ACTION.get((s, a))
        if act is None:
            shown = a if a != END else "end of input"
            snap("reject: no ACTION entry for (state %d, %s)" % (s, shown))
            return False, steps
        if act[0] == "shift":
            state_stack.append(act[1])
            symbol_stack.append(a)
            i += 1
            snap("shift '%s', push state %d" % (a, act[1]))
        elif act[0] == "reduce":
            lhs, rhs = LR_PRODUCTIONS[act[1]]
            for _ in rhs:
                state_stack.pop()
                symbol_stack.pop()
            symbol_stack.append(lhs)
            j = LR_GOTO[(state_stack[-1], lhs)]
            state_stack.append(j)
            snap("reduce by rule %d: %s -> %s, then GOTO state %d"
                 % (act[1], lhs, " ".join(rhs), j))
        else:                                              # accept
            snap("accept")
            return True, steps


def lr_item_sets():
    """LR(0) item sets (the parser states) as printable strings for display."""
    rows = []
    for i, I in enumerate(_LR_STATES):
        items = []
        for (p, dot) in sorted(I):
            lhs, rhs = LR_PRODUCTIONS[p]
            marked = rhs[:dot] + ["."] + rhs[dot:]
            items.append("%s -> %s" % (lhs, " ".join(marked)))
        rows.append({"state": i, "items": items})
    return rows


def lr_table():
    """The SLR(1) parsing table (ACTION + GOTO) as display rows.
    ACTION cells: s<n> = shift to state n, r<n> = reduce by rule n, acc = accept.
    GOTO cells:   state number to jump to after a reduction.
    """
    terms = SIGMA + [END]
    nts = ["S", "ShowCommand", "CourseCommand", "OpenCommand",
           "LogoutCommand", "Info", "CourseVerb", "OpenObject"]
    rows = []
    for i in range(len(_LR_STATES)):
        action = {}
        for t in terms:
            act = LR_ACTION.get((i, t))
            if act is None:
                action[t] = ""
            elif act[0] == "shift":
                action[t] = "s%d" % act[1]
            elif act[0] == "reduce":
                action[t] = "r%d" % act[1]
            else:
                action[t] = "acc"
        gt = {}
        for nt in nts:
            j = LR_GOTO.get((i, nt))
            gt[nt] = ("%d" % j) if j is not None else ""
        rows.append({"state": i, "action": action, "goto": gt})
    productions = ["%d: %s -> %s" % (n, lhs, " ".join(rhs))
                   for n, (lhs, rhs) in enumerate(LR_PRODUCTIONS)]
    return {
        "terminals": terms,
        "nonterminals": nts,
        "rows": rows,
        "productions": productions,
        "num_states": len(_LR_STATES),
        "conflicts": len(LR_CONFLICTS),
    }


# ---------------------------------------------------------------------------
# 10. RESPONSE GENERATOR
# ---------------------------------------------------------------------------
# Only reached AFTER a command is accepted by every recognizer.
# The data is simulated - the project is about recognition, not a database.

RESPONSES = {
    "show my grades": {
        "title": "Grades overview",
        "summary": "Your current CSC 304 standing is strong.",
        "headers": ["Course", "Assessment", "Result"],
        "rows": [
            ["CSC 304", "Midterm exam", "91%"],
            ["CSC 304", "Project checkpoint", "96%"],
            ["CSC 304", "Participation", "10 / 10"],
            ["CSC 304", "Current grade", "A"],
        ],
    },
    "show my gpa": {
        "title": "GPA overview",
        "summary": "Your academic standing is good.",
        "headers": ["Metric", "Value"],
        "rows": [
            ["Current GPA", "3.82"],
            ["Completed credits", "87"],
            ["Registered credits", "15"],
            ["Standing", "Good standing"],
        ],
    },
    "register course": {
        "title": "Course registration",
        "summary": "Available course options are ready for registration.",
        "headers": ["Course", "Availability", "Status"],
        "rows": [
            ["CSC 304", "Enrolled", "Already registered"],
            ["CSC 310", "8 seats", "Open"],
            ["CSC 320", "3 seats", "Open"],
        ],
    },
    "drop course": {
        "title": "Drop course",
        "summary": "Courses eligible for withdrawal are listed below.",
        "headers": ["Course", "Deadline", "Status"],
        "rows": [
            ["CSC 304", "July 24, 2026", "Requires confirmation"],
            ["CSC 310", "July 24, 2026", "Eligible"],
            ["MAT 210", "July 20, 2026", "Eligible"],
        ],
    },
    "search course": {
        "title": "Course search",
        "summary": "Matching courses are available in the catalog.",
        "headers": ["Course", "Title", "Seats"],
        "rows": [
            ["CSC 304", "Theory of Computation", "Enrolled"],
            ["CSC 310", "Software Engineering", "8"],
            ["CSC 320", "Algorithms", "3"],
        ],
    },
    "open timetable": {
        "title": "Weekly timetable",
        "summary": "Your upcoming classes are organized by day.",
        "headers": ["Day", "Time", "Class"],
        "rows": [
            ["Monday", "10:00-11:15", "CSC 304"],
            ["Wednesday", "10:00-11:15", "CSC 304"],
            ["Thursday", "13:00-14:15", "CSC 310"],
        ],
    },
    "open blackboard": {
        "title": "Blackboard updates",
        "summary": "Recent course items are ready to review.",
        "headers": ["Course", "Item", "Due"],
        "rows": [
            ["CSC 304", "Automata quiz", "July 12, 2026"],
            ["CSC 304", "Final project upload", "July 18, 2026"],
            ["CSC 310", "Team report", "July 16, 2026"],
        ],
    },
    "logout": {
        "title": "Logout complete",
        "summary": "Your session has been closed.",
        "items": [
            "All academic services were disconnected.",
            "You can sign in again from the student portal.",
        ],
    },
}


def generate_response(command):
    return RESPONSES.get(normalize(command))


# ---------------------------------------------------------------------------
# 11. FULL PIPELINE
#     Enter -> Lexical -> Regex -> DFA -> NFA -> CFG -> PDA -> SR -> LR
# ---------------------------------------------------------------------------

RECOGNIZER_NAMES = ["regex", "dfa", "nfa", "cfg", "pda", "shift_reduce", "lr"]


def full_check(raw):
    """Run the complete pipeline on one input string.
    Returns one dictionary with the result of EVERY stage, all the traces,
    the final verdict, the assistant response, and the agreement report.
    """
    norm = normalize(raw)
    tokens, unknown = tokenize(raw)
    empty = (norm == "")
    lexical_ok = (not empty) and (len(unknown) == 0)

    rx_ok = regex_check(raw)
    dfa_ok, dfa_trace, dfa_final = dfa_run(tokens)
    nfa_ok, nfa_steps = nfa_run(tokens)
    cfg_ok, tree, derivation, cfg_err = cfg_parse(tokens)
    pda_ok, pda_steps = pda_run(tokens)
    sr_ok, sr_steps = shift_reduce_run(tokens)
    lr_ok, lr_steps = lr_parse(tokens)

    votes = {"regex": rx_ok, "dfa": dfa_ok, "nfa": nfa_ok, "cfg": cfg_ok,
             "pda": pda_ok, "shift_reduce": sr_ok, "lr": lr_ok}
    unanimous = len(set(votes.values())) == 1
    accepted = lexical_ok and all(votes.values())

    if accepted:
        reason = "valid command of the language L"
        response = generate_response(norm)
    else:
        response = None
        if empty:
            reason = "empty input - there is nothing to recognize"
        elif unknown:
            reason = ("lexical error: '%s' is not a word in the alphabet"
                      % unknown[0])
        else:
            reason = cfg_err or "the sentence does not follow the grammar"

    return {
        "raw": raw,
        "normalized": norm,
        "empty": empty,
        "tokens": tokens,
        "unknown": unknown,
        "lexical_ok": lexical_ok,
        "regex": {"ok": rx_ok, "pattern": REGEX_PATTERN},
        "dfa": {"ok": dfa_ok, "trace": dfa_trace, "final": dfa_final},
        "nfa": {"ok": nfa_ok, "steps": nfa_steps},
        "cfg": {"ok": cfg_ok, "tree": tree, "derivation": derivation,
                "error": cfg_err},
        "pda": {"ok": pda_ok, "steps": pda_steps},
        "sr": {"ok": sr_ok, "steps": sr_steps},
        "lr": {"ok": lr_ok, "steps": lr_steps},
        "accepted": accepted,
        "response": response,
        "reason": reason,
        "agreement": {"unanimous": unanimous, "votes": votes},
    }


# ---------------------------------------------------------------------------
# 12. TURING MACHINES  (Part 7)
# ---------------------------------------------------------------------------
# The assignment offers THREE options for the Turing Machine section and asks
# for ONE. To leave no room for doubt, all three are implemented and can be
# selected in the interface:
#
#   (a) balanced parentheses      e.g. a command written as open(timetable)
#   (b) equal number of two symbols (here: equal count of the letters a and b)
#   (c) palindrome                 (of the a/b pattern in the command)
#
# All three share ONE generic simulator (_tm_simulate) and differ only in
# their transition table (delta) and how the raw text is placed on the tape.
#
# Common tape alphabet convention:
#   _ = blank      X = a cell already matched/crossed off
#   . = an "ignored" character (anything not relevant to this machine)
# Common special states:  qacc = accept,  qrej = reject.

TM_BLANK = "_"


def _tm_simulate(cells, delta, start="q0", max_steps=1500):
    """Run one Turing machine. Returns (accepted, frames).
    delta maps (state, read) -> (write, move, next_state), move in {L,R,S}.
    frames = list of tape/head/state snapshots for the animation.
    """
    tape = {i: c for i, c in enumerate(cells)}
    lo, hi = -1, max(len(cells), 1)          # visible window in the UI
    head = 0
    state = start
    frames = []

    def snap(action):
        frames.append({
            "state": state,
            "head": head - lo,
            "tape": [tape.get(i, TM_BLANK) for i in range(lo, hi + 1)],
            "action": action,
        })

    snap("start in " + start)
    steps = 0
    while state not in ("qacc", "qrej") and steps < max_steps:
        steps += 1
        read = tape.get(head, TM_BLANK)
        key = (state, read)
        if key not in delta:
            old = state
            state = "qrej"
            snap("no rule for (%s, %s) -> reject" % (old, read))
            break
        write, move, nxt = delta[key]
        tape[head] = write
        old = state
        state = nxt
        if move == "R":
            head += 1
        elif move == "L":
            head -= 1
        lo, hi = min(lo, head), max(hi, head)
        snap("(%s, %s) -> write %s, move %s, go %s" % (old, read, write, move, nxt))
    if state not in ("qacc", "qrej"):
        state = "qrej"
        snap("step limit exceeded -> reject")
    return state == "qacc", frames


# ---- how each machine writes the raw command onto the tape ---------------

def _map_parens(raw):
    """Keep ( and ); every other (non-space) character becomes '.'."""
    return ["(" if c == "(" else ")" if c == ")" else "."
            for c in raw if not c.isspace()]


def _map_ab(raw):
    """Keep the letters a and b (case-insensitive); everything else -> '.'."""
    out = []
    for c in raw:
        if c.isspace():
            continue
        lc = c.lower()
        out.append("a" if lc == "a" else "b" if lc == "b" else ".")
    return out


# ---- (a) balanced parentheses --------------------------------------------
# Repeatedly match the leftmost ')' with the nearest '(' on its left (both
# crossed off with X). When no ')' remains, verify no '(' is left over.
#   q0: scan RIGHT for the first ')'      q1: scan LEFT for its partner '('
#   q2: final LEFT scan - any '(' left means unbalanced.
_TM_PARENS = {
    ("q0", "("): ("(", "R", "q0"),
    ("q0", "."): (".", "R", "q0"),
    ("q0", "X"): ("X", "R", "q0"),
    ("q0", ")"): ("X", "L", "q1"),       # found ')' -> mark, go find '('
    ("q0", "_"): ("_", "L", "q2"),       # no ')' left -> final check
    ("q1", "X"): ("X", "L", "q1"),
    ("q1", "."): (".", "L", "q1"),
    ("q1", "("): ("X", "R", "q0"),       # partner found -> mark, restart
    ("q1", "_"): ("_", "S", "qrej"),     # ')' with no '(' -> reject
    ("q2", "X"): ("X", "L", "q2"),
    ("q2", "."): (".", "L", "q2"),
    ("q2", "("): ("(", "S", "qrej"),     # unmatched '(' -> reject
    ("q2", "_"): ("_", "S", "qacc"),     # clean tape -> accept
}

# ---- (b) equal number of a's and b's -------------------------------------
# Pair off one 'a' with one 'b' each round (cross both off). Because q0 always
# marks the LEFTMOST unmarked symbol, the partner of the opposite type is
# always somewhere to its right, so a single left-to-right search finds it.
#   q0 : find the leftmost unmarked a/b
#   qFB: an 'a' was marked -> find a 'b' to the right
#   qFA: a 'b' was marked  -> find an 'a' to the right
#   qRW: rewind to the left end, then repeat.
# Accept when nothing is left unmarked (counts were equal, 0 = 0 included).
_TM_EQUAL = {
    ("q0", "."): (".", "R", "q0"),
    ("q0", "X"): ("X", "R", "q0"),
    ("q0", "a"): ("X", "R", "qFB"),      # mark an a, seek a b
    ("q0", "b"): ("X", "R", "qFA"),      # mark a b, seek an a
    ("q0", "_"): ("_", "S", "qacc"),     # nothing unmarked -> equal
    ("qFB", "a"): ("a", "R", "qFB"),
    ("qFB", "."): (".", "R", "qFB"),
    ("qFB", "X"): ("X", "R", "qFB"),
    ("qFB", "b"): ("X", "L", "qRW"),     # paired a-b -> rewind
    ("qFB", "_"): ("_", "S", "qrej"),    # leftover a -> not equal
    ("qFA", "b"): ("b", "R", "qFA"),
    ("qFA", "."): (".", "R", "qFA"),
    ("qFA", "X"): ("X", "R", "qFA"),
    ("qFA", "a"): ("X", "L", "qRW"),     # paired b-a -> rewind
    ("qFA", "_"): ("_", "S", "qrej"),    # leftover b -> not equal
    ("qRW", "a"): ("a", "L", "qRW"),
    ("qRW", "b"): ("b", "L", "qRW"),
    ("qRW", "."): (".", "L", "qRW"),
    ("qRW", "X"): ("X", "L", "qRW"),
    ("qRW", "_"): ("_", "R", "q0"),      # back at left end -> next round
}

# ---- (c) palindrome (of the a/b pattern) ---------------------------------
# Classic 2-symbol palindrome machine: cross off the leftmost unmarked symbol,
# walk to the right end, and check the rightmost unmarked symbol matches.
#   q0 : find the leftmost unmarked a/b and remember it
#   qSA/qSB: walk to the right end (remembering 'a' or 'b')
#   qCA/qCB: the rightmost unmarked symbol must match; if so cross it off
#   qRW: rewind and repeat.
# Accept when everything is matched (even length) or one middle symbol is left
# (odd length); reject on the first mismatch.
_TM_PALIN = {
    ("q0", "."): (".", "R", "q0"),
    ("q0", "X"): ("X", "R", "q0"),
    ("q0", "a"): ("X", "R", "qSA"),      # left symbol is 'a'
    ("q0", "b"): ("X", "R", "qSB"),      # left symbol is 'b'
    ("q0", "_"): ("_", "S", "qacc"),     # all matched -> palindrome
    ("qSA", "a"): ("a", "R", "qSA"),
    ("qSA", "b"): ("b", "R", "qSA"),
    ("qSA", "."): (".", "R", "qSA"),
    ("qSA", "X"): ("X", "R", "qSA"),
    ("qSA", "_"): ("_", "L", "qCA"),     # reached right end -> check
    ("qCA", "X"): ("X", "L", "qCA"),
    ("qCA", "."): (".", "L", "qCA"),
    ("qCA", "a"): ("X", "L", "qRW"),     # rightmost is 'a' -> match
    ("qCA", "b"): ("b", "S", "qrej"),    # mismatch a vs b
    ("qCA", "_"): ("_", "S", "qacc"),    # single middle symbol -> ok
    ("qSB", "a"): ("a", "R", "qSB"),
    ("qSB", "b"): ("b", "R", "qSB"),
    ("qSB", "."): (".", "R", "qSB"),
    ("qSB", "X"): ("X", "R", "qSB"),
    ("qSB", "_"): ("_", "L", "qCB"),
    ("qCB", "X"): ("X", "L", "qCB"),
    ("qCB", "."): (".", "L", "qCB"),
    ("qCB", "b"): ("X", "L", "qRW"),     # rightmost is 'b' -> match
    ("qCB", "a"): ("a", "S", "qrej"),    # mismatch b vs a
    ("qCB", "_"): ("_", "S", "qacc"),
    ("qRW", "a"): ("a", "L", "qRW"),
    ("qRW", "b"): ("b", "L", "qRW"),
    ("qRW", "."): (".", "L", "qRW"),
    ("qRW", "X"): ("X", "L", "qRW"),
    ("qRW", "_"): ("_", "R", "q0"),
}

# Registry of the three machines (metadata + tape mapping + transition table).
TM_MACHINES = {
    "parentheses": {
        "name": "Balanced parentheses",
        "desc": ("Checks whether the parentheses in a command are balanced, "
                 "e.g. open(timetable). Non-parenthesis characters are ignored "
                 "(shown as '.')."),
        "alphabet": "( ) X . _",
        "map": _map_parens,
        "delta": _TM_PARENS,
        "examples": ["open(timetable)", "open(timetable", "(( ))",
                     "open)timetable(", "(())"],
        "accept_msg": "parentheses balanced",
        "reject_msg": "parentheses not balanced",
    },
    "equal_ab": {
        "name": "Equal number of a and b",
        "desc": ("Determines whether a command contains an equal number of the "
                 "two symbols 'a' and 'b'. Other letters are ignored. "
                 "0 and 0 counts as equal."),
        "alphabet": "a b X . _",
        "map": _map_ab,
        "delta": _TM_EQUAL,
        "examples": ["open timetable", "blackboard", "show my grades",
                     "abba", "aab"],
        "accept_msg": "equal number of a and b",
        "reject_msg": "unequal number of a and b",
    },
    "palindrome": {
        "name": "Palindrome (a/b pattern)",
        "desc": ("Determines whether the pattern of a's and b's in a command "
                 "reads the same forwards and backwards. Other letters are "
                 "ignored."),
        "alphabet": "a b X . _",
        "map": _map_ab,
        "delta": _TM_PALIN,
        "examples": ["abba", "abab", "ababa", "abb", "blackboard"],
        "accept_msg": "the a/b pattern is a palindrome",
        "reject_msg": "the a/b pattern is not a palindrome",
    },
}
TM_DEFAULT = "parentheses"


def tm_run(raw, machine=TM_DEFAULT):
    """Simulate one of the three Turing machines. Returns (accepted, frames)."""
    spec = TM_MACHINES.get(machine, TM_MACHINES[TM_DEFAULT])
    cells = spec["map"](raw)
    return _tm_simulate(cells, spec["delta"])


def tm_machine_id(machine=TM_DEFAULT):
    """Return a valid machine id, falling back to the default machine."""
    return machine if machine in TM_MACHINES else TM_DEFAULT


def tm_tape(raw, machine=TM_DEFAULT):
    """Return the exact tape projection used by a selected Turing machine."""
    spec = TM_MACHINES[tm_machine_id(machine)]
    return spec["map"](raw)


def tm_details(raw, machine=TM_DEFAULT):
    """Run a Turing machine and return UI-friendly details."""
    machine_id = tm_machine_id(machine)
    spec = TM_MACHINES[machine_id]
    cells = spec["map"](raw)
    accepted, frames = _tm_simulate(cells, spec["delta"])
    return {
        "machine": machine_id,
        "name": spec["name"],
        "accepted": accepted,
        "frames": frames,
        "projected": cells,
        "steps": max(0, len(frames) - 1),
        "accept_msg": spec["accept_msg"],
        "reject_msg": spec["reject_msg"],
    }


def tm_table(machine=TM_DEFAULT):
    """Transition table rows of one machine, for display."""
    spec = TM_MACHINES[tm_machine_id(machine)]
    rows = []
    for (state, read), (write, move, nxt) in sorted(spec["delta"].items()):
        rows.append({"state": state, "read": read, "write": write,
                     "move": move, "next": nxt})
    return rows


def tm_catalog():
    """Metadata + transition table for all three machines (for the UI)."""
    out = []
    for key, spec in TM_MACHINES.items():
        out.append({
            "id": key,
            "name": spec["name"],
            "desc": spec["desc"],
            "alphabet": spec["alphabet"],
            "examples": spec["examples"],
            "accept_msg": spec["accept_msg"],
            "reject_msg": spec["reject_msg"],
            "test_count": sum(1 for m, _, _, _, _ in TM_TEST_CASES if m == key),
            "table": tm_table(key),
        })
    return out


# ---------------------------------------------------------------------------
# 13. COMPLEXITY - reference data
# ---------------------------------------------------------------------------

COMPLEXITY_ROWS = [
    ("Lexical analysis (tokenizer)", "O(n)",
     "one pass over the characters of the input"),
    ("Regular expression validation", "O(n)",
     "finite pattern, single linear scan of the string"),
    ("DFA validation", "O(n)",
     "exactly one transition per token - the fastest recognizer"),
    ("NFA simulation (subset)", "O(n x |Q|)",
     "a SET of states per token; |Q| is constant, so still linear"),
    ("Top-down parsing (LL(1) / PDA)", "O(n)",
     "grammar is LL(1): one stack operation per symbol, no backtracking"),
    ("Bottom-up parsing (shift-reduce)", "O(n)",
     "every token is shifted once; reductions are bounded per token"),
    ("LR parsing (table-driven SLR(1))", "O(n)",
     "one ACTION/GOTO table lookup per input symbol - implemented in section 9"),
]


# ---------------------------------------------------------------------------
# 14. TURING MACHINE TEST SUITE
# ---------------------------------------------------------------------------
# These tests prove that the Turing-machine section handles ALL THREE assignment
# options, not only the default balanced-parentheses machine.

TM_TEST_CASES = [
    # (machine_id, input, expected_accept, category, reason)
    ("parentheses", "open(timetable)", True, "balanced",
     "one opening parenthesis is matched with one closing parenthesis"),
    ("parentheses", "(())", True, "balanced",
     "nested parentheses are matched from the inside out"),
    ("parentheses", "(()())", True, "balanced",
     "multiple pairs are balanced"),
    ("parentheses", "open(timetable", False, "unbalanced",
     "missing a closing parenthesis"),
    ("parentheses", "open)timetable(", False, "unbalanced",
     "a closing parenthesis appears before its partner"),
    ("parentheses", "no parentheses", True, "boundary",
     "zero parentheses is balanced"),
    ("equal_ab", "open timetable", True, "equal counts",
     "the projected a/b tape contains one a and one b"),
    ("equal_ab", "blackboard", True, "equal counts",
     "blackboard contains two a symbols and two b symbols"),
    ("equal_ab", "abba", True, "equal counts",
     "two a symbols and two b symbols"),
    ("equal_ab", "show my grades", False, "unequal counts",
     "one a symbol and zero b symbols"),
    ("equal_ab", "aab", False, "unequal counts",
     "two a symbols and one b symbol"),
    ("equal_ab", "", True, "boundary",
     "0 a symbols and 0 b symbols are equal"),
    ("palindrome", "abba", True, "palindrome",
     "the a/b pattern reads the same backward"),
    ("palindrome", "ababa", True, "palindrome",
     "odd-length palindromes leave one center symbol"),
    ("palindrome", "A..b..A", True, "palindrome",
     "case is normalized and non-a/b characters are ignored"),
    ("palindrome", "abab", False, "not palindrome",
     "left and right symbols mismatch"),
    ("palindrome", "blackboard", False, "not palindrome",
     "the projected a/b pattern is not symmetric"),
    ("palindrome", "", True, "boundary",
     "the empty projected pattern is a palindrome"),
]


def run_tm_tests():
    """Run the Turing-machine test suite.
    Returns (results, passed_count, total_count).
    """
    results = []
    passed = 0
    for n, (machine, text, expected, category, reason) in enumerate(TM_TEST_CASES, 1):
        details = tm_details(text, machine)
        actual = details["accepted"]
        ok = (actual == expected)
        passed += 1 if ok else 0
        results.append({
            "n": n,
            "machine": details["name"],
            "machine_id": machine,
            "input": text,
            "projected": "".join(details["projected"]) or TM_BLANK,
            "category": category,
            "expected": "accept" if expected else "reject",
            "actual": "accept" if actual else "reject",
            "steps": details["steps"],
            "passed": ok,
            "reason": reason,
        })
    return results, passed, len(TM_TEST_CASES)


# ---------------------------------------------------------------------------
# 15. TEST SUITE  (30 cases) + CONSISTENCY AUDIT
# ---------------------------------------------------------------------------
# Every case is checked against ALL SEVEN recognizers, and the suite also
# verifies that the seven recognizers give the SAME verdict on every input.

TEST_CASES = [
    # (input, expected_accept, category, reason)
    ("show my grades", True, "lowercase", "valid lowercase command"),
    ("show my gpa", True, "lowercase", "valid lowercase command"),
    ("register course", True, "accepted", "valid command"),
    ("drop course", True, "accepted", "valid command"),
    ("search course", True, "accepted", "valid command"),
    ("open timetable", True, "accepted", "valid command"),
    ("open blackboard", True, "accepted", "valid command"),
    ("logout", True, "accepted", "valid command"),
    ("SHOW MY GRADES", True, "uppercase", "normalized to lowercase"),
    ("Show My GPA", True, "mixed case", "normalized to lowercase"),
    ("LOGOUT", True, "uppercase", "normalized to lowercase"),
    ("SHOW   MY   GRADES", True, "extra spaces", "spaces collapsed"),
    ("  open   timetable  ", True, "extra spaces", "trimmed + collapsed"),
    ("register     course", True, "extra spaces", "spaces collapsed"),
    ("show grades", False, "wrong grammar", "missing 'my'"),
    ("register my course", False, "wrong grammar", "'my' not allowed here"),
    ("open course", False, "wrong grammar", "'course' invalid after 'open'"),
    ("show my", False, "boundary", "incomplete command"),
    ("open", False, "boundary", "incomplete command"),
    ("show my gpa grades", False, "boundary", "extra word after full command"),
    ("open blackboard timetable", False, "boundary", "extra word after full command"),
    ("logout now", False, "invalid word", "'now' not in the alphabet"),
    ("my grades", False, "wrong grammar", "wrong word order"),
    ("course register", False, "wrong grammar", "wrong word order"),
    ("grades", False, "wrong grammar", "no command starts with 'grades'"),
    ("show my marks", False, "invalid word", "'marks' not in the alphabet"),
    ("please show my grades", False, "invalid word", "'please' not in the alphabet"),
    ("showmygrades", False, "invalid word", "no spaces -> one unknown word"),
    ("", False, "empty", "empty input"),
    ("     ", False, "empty", "spaces only -> empty after normalization"),
]


def run_tests():
    """Run every test case through the full pipeline.
    Returns (results, passed_count, unanimous_count).
    """
    results = []
    passed = 0
    unanimous = 0
    for n, (text, expected, category, reason) in enumerate(TEST_CASES, 1):
        res = full_check(text)
        ok = (res["accepted"] == expected)
        agree = res["agreement"]["unanimous"]
        passed += 1 if ok else 0
        unanimous += 1 if agree else 0
        results.append({
            "n": n, "input": text, "category": category,
            "expected": "accept" if expected else "reject",
            "actual": "accept" if res["accepted"] else "reject",
            "passed": ok, "unanimous": agree,
            "votes": res["agreement"]["votes"],
            "reason": res["reason"] if not res["accepted"] else reason,
        })
    return results, passed, unanimous


def consistency_audit():
    """Extra guarantee: every one of the 8 commands of L is accepted by all
    seven recognizers, and a set of near-miss strings is rejected by all seven.
    Returns (ok, details).
    """
    details = []
    ok = True
    for cmd in LANGUAGE:
        res = full_check(cmd)
        good = res["accepted"] and res["agreement"]["unanimous"]
        ok = ok and good
        details.append((cmd, "accept", good))
    for bad in ["show gpa", "drop my course", "open logout", "search",
                "timetable open", "show my grades logout"]:
        res = full_check(bad)
        good = (not res["accepted"]) and res["agreement"]["unanimous"]
        ok = ok and good
        details.append((bad, "reject", good))
    return ok, details


# ---------------------------------------------------------------------------
# CONSOLE MODE
# ---------------------------------------------------------------------------

def _print_report():
    line = "=" * 78
    print(line)
    print(" CSC 304 - Rule-Based Academic Assistant - Test & Consistency Report")
    print(line)
    results, passed, unanimous = run_tests()
    for r in results:
        status = "PASS" if r["passed"] else "FAIL"
        shown = "'" + r["input"] + "'"
        print("[%2d] %-4s expect %-6s got %-6s  %-24s %s"
              % (r["n"], status, r["expected"], r["actual"], shown,
                 "(" + r["reason"] + ")"))
    print(line)
    print("Tests passed          : %d / %d" % (passed, len(results)))
    print("Recognizer agreement  : %d / %d inputs unanimous "
          "(regex, DFA, NFA, CFG, PDA, shift-reduce, SLR(1) LR)"
          % (unanimous, len(results)))
    audit_ok, _ = consistency_audit()
    print("Language audit        : %s (all 8 commands accepted by all 7 "
          "recognizers, near-miss strings rejected by all 7)"
          % ("OK" if audit_ok else "FAILED"))
    print("LR table              : %d states, %d ACTION/GOTO conflicts "
          "(SLR(1), generated from the grammar)"
          % (lr_table()["num_states"], len(LR_CONFLICTS)))
    print("Token alphabet        : |Sigma| = %d words" % len(SIGMA))
    tm_results, tm_passed, tm_total = run_tm_tests()
    print("Turing-machine tests  : %d / %d "
          "(balanced parentheses, equal a/b, palindrome)"
          % (tm_passed, tm_total))
    print(line)
    return (passed == len(results) and unanimous == len(results)
            and audit_ok and len(LR_CONFLICTS) == 0
            and tm_passed == tm_total)


def _print_single(text):
    res = full_check(text)
    print("Input        : '%s'" % text)
    print("Normalized   : '%s'" % res["normalized"])
    print("Tokens       : %s" % res["tokens"])
    v = res["agreement"]["votes"]
    labels = {"regex": "REGEX", "dfa": "DFA", "nfa": "NFA", "cfg": "CFG",
              "pda": "PDA", "shift_reduce": "SHIFT_REDUCE (bottom-up)",
              "lr": "LR_TABLE_SLR1 (table-driven)"}
    for name in RECOGNIZER_NAMES:
        print("%-28s: %s" % (labels[name], "accept" if v[name] else "reject"))
    print("VERDICT      : %s" % ("ACCEPTED" if res["accepted"] else "REJECTED"))
    if res["accepted"]:
        print("Response     : %s" % res["response"])
    else:
        print("Reason       : %s" % res["reason"])


if __name__ == "__main__":
    if len(sys.argv) > 1:
        _print_single(" ".join(sys.argv[1:]))
    else:
        all_good = _print_report()
        sys.exit(0 if all_good else 1)
