# Rule-Based Academic Assistant (Theory of Computation)

Theory of Computation course project (CSC 304), Summer 2026.

A small chatbot-style assistant that accepts or rejects student commands such as
`show my gpa` or `register course`. There is no AI involved: every command is checked by
Theory of Computation models, all recognising the same language:

- Regular expression, DFA and NFA with epsilon moves
- Context-free grammar with a top-down parser
- Pushdown automaton
- Shift-reduce parser and a generated SLR(1) parser
- Turing machine examples

The browser interface shows each model's trace step by step. All 30 command tests pass.

## Run
```powershell
python app.py
```
Standard library only. The app opens in your browser.

[Report.pdf](Report.pdf)
