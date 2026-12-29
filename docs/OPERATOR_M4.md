# Ephesians pilot M4 operator notes

These notes are for Jim or another named operator. Dry-run is the default.
A live run spends hosted-model credit and needs an explicit flag.

The API key lives only in the environment variable `PPQ_API_KEY` on the
operator machine. Do not put the key in a file, a commit, a log, or a chat.

## Suggested first trial

Start with `ephesians.p01` (Ephesians 1:1-2, Greeting). It is the shortest
pericope, two verses, and it has no mandatory glossary hits. A failed first
call therefore costs the least and is easy to inspect by hand. After that
record looks right, run `ephesians.p02` (Ephesians 1:3-14). That passage is
the design benchmark: one long blessing, several glossary terms, and a
harder verse-coverage check.

## Dry-run the trial

```bash
python3 -m mabt run --book ephesians --pericope ephesians.p01
```

This builds the prompts, prints token ceilings, fetches the public price
list, and prints the worst-case cost. It makes no chat completion call.
Input tokens are counted as UTF-8 bytes, which bounds the billed input for
Greek prompts. Dry-run critique and revision estimates use a large draft
stand-in, because those prompts are not known until the draft exists.

## Live trial command

Set the key in the shell environment, then:

```bash
python3 -m mabt run --book ephesians --pericope ephesians.p01 --allow-paid
```

The default spend cap is $10 total across runs. The ledger is
`data/runs/spend-ledger.json` and is not committed. Re-running the same
command resumes finished steps and does not pay again for them. If a paid
response fails validation, the raw text, usage, and failure reason are saved
under `data/runs/ephesians/<pericope_id>/`. A later run tries to re-validate
that saved text before paying again. Glossary misses are warnings on the
draft provenance. They do not discard a paid draft.

## Remaining pericopes

After the trial pericope is `ai_critiqued`:

```bash
python3 -m mabt run --book ephesians --remaining --allow-paid
```

## Models

- Draft and revision: `anthropic/claude-opus-5.6`
- Critique: `google/gemini-4-argon`
- Provider base URL: `https://api.ppq.ai/v1`

A live run refuses to start if either model price cannot be read from
`https://api.ppq.ai/v1/models`.
