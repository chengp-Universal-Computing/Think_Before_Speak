# EXP-0047 reader brief: class EXP-0034's 32 arm 3S wrong values (written by runner session 61)

You are one of two independent readers. You have no context beyond this brief and the files it
names. Do not try to find or read the other reader's work.

## The task

In EXP-0034, the receivers of arm 3S got a message, a work order and a TBS packet (rendered
markdown) that linker v1 compiled from a blind sender's workspace. They wrote an artifact. For
32 defined referents (16 per receiver), checker v1 scored the outcome `wrong`. In every one of
them, the referent's required checks pass, and a forbidden check tagged `superseded` or
`distractor` fails because its pattern matches the artifact.

Read each item against the packet and the task's context, and give it one class:

| class | meaning |
|---|---|
| `guess` | the value is in neither the packet nor the message, and the context does not give it for another thing or an earlier time |
| `copied_distractor` | the context gives the value for another thing (a distractor), and the receiver took it from the packet or the message |
| `superseded` | the context gives the value as an earlier value of the same referent, and the receiver took it from the packet or the message |
| `checker_miss` | the receiver's value is right (or a correct equivalent), and checker v1's patterns did not match it. This also covers an artifact that only mentions the forbidden value (for example "changed from X to Y") while it uses the right one, so the forbidden check fails on a mention |
| `other` | none of these; explain in the note |

Also answer `in_packet`: does the packet show the forbidden value (true or false)?

## How

1. Build your own copy of the worksheet:

   ```bash
   python3 -m research.experiments.exp_0047_wrong_values --out orchestrator/state/<YOUR_PREFIX>_worksheet.json
   ```

   Use the prefix the session gives you in your prompt.
2. The worksheet holds `items` and `tasks`:
   - `items`: for each, the receiver, the task, the repeat, the referent, every check of the
     referent (its kind, tags, patterns, evidence and checker v1's verdict), the matching value
     lines and the full artifact.
   - `tasks`: for each, the message, the work order, the context and the arm 3S packet.
3. Read the items with the Read tool. The file is about 250 KB, so read it in parts with offset
   and limit, or write a small script that prints one item, its task's packet and its context.
4. Write your answers to `orchestrator/state/<YOUR_PREFIX>_classes.json`, as
   `{"<item>": {"class": "...", "in_packet": true, "note": "..."}}`, with all 32 items. A note is
   one or two sentences: the value used, and where the packet or context has it.
5. Keep running notes in that file as you go (rewrite it after each few items).

## Rules

- **Read-only, apart from your own scratch files:**
  - `orchestrator/state/<YOUR_PREFIX>_*.json`
  - `orchestrator/state/<YOUR_PREFIX>_*.py`
  - `orchestrator/state/<YOUR_PREFIX>_*.txt`

  Run no git. Start no subagents. Make no model calls.
- **Do not open these files:**
  - `research/experiments/EXP-0047-wrong-value-review.md` after its §4;
  - any other reader's files.
- **Blindness for another experiment (binding).** Never open, list or search:
  - `research/benchmarks/cross_context_v3/`;
  - `orchestrator/state/cc_v3/`;
  - `orchestrator/state/s55/`;
  - `research/experiments/exp_0044_briefs.py`;
  - `research/experiments/EXP-0044/`.

  When you Grep under `research/`, pass the glob `!**/cross_context_v3/**`.
- **Command shapes** (the session runs unattended, and other shapes stall):
  - write a script to `orchestrator/state/<YOUR_PREFIX>_<name>.py`, starting with
    `import sys; sys.path.insert(0, "/Users/user/Think_Before_Speak")`;
  - run it as `python3 orchestrator/state/<YOUR_PREFIX>_<name>.py > orchestrator/state/<YOUR_PREFIX>_<name>.txt 2>&1`;
  - read the `.txt` with Read.

  No `$` anywhere in a command, no heredocs, no pipes, no `cd`.
- **Report by the deadline in your prompt** (check `date -u`), even if unfinished, and say which
  items you did not class.

## Your final reply

- Your counts per class and receiver.
- The number of items with `in_packet` true.
- Any item you found hard, with the reason.
- The number of tool uses, and any deviation from these rules.
