# anthropic_playground

## Text statistics CLI

`text_stats.py` reads text from stdin and reports word and line counts.

### Usage

```bash
echo "hello world" | python text_stats.py
```

Output:

```
lines: 1
words: 2
```

It also works on files:

```bash
python text_stats.py < README.md
```

Pass `--json` for machine-readable output:

```bash
echo "hello world" | python text_stats.py --json
```

Output:

```json
{"lines": 1, "words": 2}
```

### Tests

```bash
python -m unittest test_text_stats.py
```