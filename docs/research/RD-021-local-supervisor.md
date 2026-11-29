# RD-021: Local process-orchestration and hardware-utilization supervisor

| Field | Value |
|---|---|
| Dossier | RD-021 |
| Author | Track SUP, 2026-11-29 |
| Date | 2026-11-29 |
| Status | **Draft.** Design written while a quiet-mode GPU benchmark (track E3) held the machine. Evidence (§14.1): pure-core suite 46/46; real-process suite 7/7; **measured** missed-completion latency 12.9 s; **measured** 20-min idle overhead (§15.1); **benchmark A/B passed** (§15.2). All #68 acceptance criteria have evidence; lead review pending. §8 figures marked [ASM] are the original estimates; §15.1 has the measurements. |
| Origin | Owner [issue #58, comment 7258633875](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/58#issuecomment-7258633875) and [issue #68](https://github.com/Handelsonderneming-S-D-Broekhoven/SSTRE/issues/68); work package POC-125 ([backlog](../backlog.md)). A standing operations track, not a Preview3 or M1 gate. |
| Skeleton | Local only, not in the repository: `G:\sstre-tmp\sup\src\` (`sstre_job.py`, `sstre_supervisor.py`, `sup_reconcile.py`, `sup_sampler.py`, `sup_common.py`, `tests\`). Python stdlib, `python -I`, ASCII. |
| Related | [RD-008](./RD-008-testing-release.md), [RD-014](./RD-014-rt-performance.md) (benchmark protocol), [testing policy](../policies/testing-policy.md), [GitHub communication policy](../policies/github-communication.md) |

## 1. Question and scope

How do we make sure that no finished job goes unnoticed, that no owner event waits on a channel nobody reads, and that the GPU host never sits idle while eligible work waits, without disturbing protected benchmarks and without a second lock, queue or ledger next to the ones we already have?

In scope: a lightweight **local** supervisor for SSTRE-managed jobs and agents. It keeps a durable registry, reconciles it against real process, lock and output state, detects faults and avoidable idle time, samples hardware cheaply, alerts the lead, and takes a small set of bounded remediation steps.

Out of scope: killing processes (healthy or not), supervising anything that is not registered, remote or networked operation, replacing `gpu-lock.ps1`, the watchdog, the ledgers or the GitHub poller, and scheduling Claude agents directly. The lead launches agents; the supervisor only tells the lead that a step is ready.

Evidence labels: **[SRC]** read in a local script (path), **[INC]** observed incident (as relayed by the lead), **[ASM]** inference or estimate.

## 2. Evidence: existing mechanisms and the two incidents

| ID | Mechanism | What it gives us | Gap |
|---|---|---|---|
| M1 | `G:\sstre-tmp\gpu-lock.ps1` [SRC] | Directory lock `locks\gpu\owner.txt` (`owner`, `purpose`, `since`, `pid`), FIFO tickets `locks\queue\<utcms>_<owner>_<pid>.ticket`, dead-ticket pruning, 60 s cooldown after release (`last-release-<owner>.txt`), quiet flag `locks\quiet.txt` set by `run -Quiet`, `wait-quiet` (prunes a quiet flag with a dead pid), log `locks\gpu-lock.log` | `owner.txt` does not say whether it was taken by `run` (holder pid lives as long as the hold) or by `acquire` (holder pid may be a short-lived process while the caller holds the lock across calls). A dead pid alone therefore does not prove a stale gpu lock (§10). Nobody is told when the lock becomes free. |
| M2 | Game watchdog `lib\watchdog-start.ps1` / `watchdog-stop.ps1` / `game-watchdog.ps1` [SRC] | Kills a frozen game early (HUNG, UNIFORM, STATIC, AFTER_STOP, RT_FLOOD), writes a reason file and `locks\watchdog.log` | Per game run only; no job-level completion signal. |
| M3 | Test ledger `ledger\runs.jsonl` + `lib\ledger-add.ps1` [SRC] | One JSON line per run: track, stage, result, evidence path, `gpu_min` | Written by agents after judging a result; it is the natural "result consumed" signal, but nothing reads it automatically. |
| M4 | Agent ledger `ledger\agents.jsonl` [SRC] | Per subagent: track, task, model, tokens, outcome | Retrospective; not live state. |
| M5 | GitHub poller `lead\gh\gh-poll2.py` [SRC] | Durable cursor + dedup store, one stdout line per new or edited event, `heartbeat.txt` every cycle, `GH-POLL-HEARTBEAT` line hourly | Its output reaches the lead only if the lead runs it under a streaming Monitor. |
| M6 | Status files `status\*.md` | Human-readable resume state per track | Not machine-readable. |
| I1 | **Incident 1** [INC] | The poller was started as a background task, which notifies only on exit, so owner events went unsurfaced for about 1 h. | Delivery channel not supervised. |
| I3 | **Incident 3** [INC], 2026-11-29 | Queue ticket `20261129T162023942_DSRV-SEC_14748` (17:20:23 CET) was not pruned: Windows reused PID 14748 for `GameBarPresenceWriter` (started 17:29:24), and `PruneDead` checks the PID only. The lead pruned it by hand (logged in `gpu-lock.log`). | Liveness by PID alone is wrong after PID reuse; the same applies to `owner.txt` and `quiet.txt`. |
| I4 | **Owner runtime hold** [INC], 2026-11-29 17:26 CET | The lead set the marker `locks\OWNER-HOLD.txt` (owner directive on #58): no new GPU or runtime jobs until the owner releases it explicitly, with no timeout. | `gpu-lock.ps1` does not know the marker, so queued waiters would still acquire. |
| I2 | **Incident 2** [INC] | E3's detached hold chain (`e3\p23\chain.ps1`, a `foreach` over `holds.ps1 -H <Hn>` appending to `results\chain.log`) finished at 16:13 CET; the agent got no completion signal; the GPU host sat idle about 53 min (`gpu-lock.log`: `RELEASE E3` 16:13:31, next `ACQUIRE E3` 17:03:56). | Detached work has no completion event, and nobody watches for "GPU free while the next step waits". |

**Platform constraint.** Development agents are Claude Code subagents. The lead is notified only when (a) a subagent finishes, (b) a background Bash command exits, or (c) a streaming Monitor prints a stdout line. A Monitor lives at most about 30 min and must be re-armed. Every alert path into the lead must therefore end in **one stdout stream under a Monitor**, and nothing may depend on that stream process staying alive.

## 3. Architecture

```
  job wrapper (per job, passive)            supervisor daemon (1, detached, BELOW_NORMAL)       follower (1, under the lead's Monitor)
  sstre_job.py run|adopt|done|hb            sstre_supervisor.py daemon                          sstre_supervisor.py follow
  ------------------------------            ----------------------------------------------      ----------------------------------
  spec.json        (write-once) ---+        every tick (15 s):                                   every 2 s:
  attempt-N.claim  (O_EXCL)        |  -->   1 ingest inbox events (dedup by event_id)            print new alerts.jsonl lines from
  start-N.json     (write-once)    |        2 gather facts: job records, pid+ctime identity,       a durable byte cursor  --> stdout
  hb               (mtime, 30 s)   |          hb age, completion markers, gpu lock / quiet /     relay poller emitted.log (--with-gh)
  exit-N.json      (write-once)    |          queue / cooldown, poller heartbeat, ledger tail,   warn + (bounded) respawn if the
  inbox/<ts>-<id>.json (events) ---+          cheap samples                                        daemon heartbeat is stale
                                            3 reconcile (pure, sup_reconcile.py)                 exits after --max-min 29: the exit
  gpu-lock.ps1 run [-Quiet]  <-- GPU jobs   4 persist job.json / state.json (atomic)               itself reminds the lead to re-arm
  (existing FIFO; never bypassed)           5 append alerts.jsonl, audit.jsonl
                                            6 move inbox files to inbox-done (= ack)
                                            7 perform bounded actions (re-checked first)
```

Design decisions:

1. **Three roles, one source of truth on disk.** The wrapper is passive and works even when the supervisor is stopped, paused or disabled; it never needs the daemon. The daemon is the only writer of `job.json` and `state.json`. The follower is the only thing the lead's Monitor runs. Because the daemon survives Monitor expiry and the follower resumes from a durable cursor, a Monitor gap delays alerts but never loses them.
2. **Completion has three independent witnesses**: the wrapper's `exit-N.json` record, its `exit` inbox event, and process absence (pid + creation time) together with an optional completion marker (file + regex, e.g. `chain.log : H9b done`). Losing any two still produces a correct terminal state. This is the fix for I2.
3. **At-least-once delivery plus idempotent application** gives effectively-once processing. Events carry an `event_id`; the daemon keeps the ids it has seen for 7 days; inbox files are moved to `inbox-done` only after the new state is durable. Alert lines carry `seq=` so a reader can drop the rare duplicate after a follower crash.
4. **One Monitor for everything.** With `--with-gh` the follower also relays the poller's emitted-event log, so the lead runs one Monitor instead of two and the channel can be checked (§7 R13, R14). This is the fix for I1.
5. **The pure core is separate from I/O.** `sup_reconcile.reconcile(jobs, facts, state, cfg, now)` holds the whole state machine and every rule, and the tests drive it with a fake clock (§14).

Lead usage (Monitor, re-armed when it exits or at most every 30 min):

```
python -I G:\sstre-tmp\sup\src\sstre_supervisor.py follow --spawn-daemon --with-gh --max-min 29
```

Job usage (detached chain, the I2 case):

```
python -I G:\sstre-tmp\sup\src\sstre_job.py run --id e3-p23-chain-2 --track E3 --kind chain \
  --expect-min 300 --marker "G:\sstre-tmp\e3\p23\results\chain.log:H9b done" \
  --output G:\sstre-tmp\e3\p23\results --next "E3: top-up p3|TSE|d1|rt1440, then cvar A/B" --detach \
  -- powershell -NoProfile -ExecutionPolicy Bypass -File G:\sstre-tmp\e3\p23\chain.ps1
```

An already-running process is registered with `sstre_job.py adopt --id ... --pid N [--marker F:RX] [--progress-file F]`. A script that is not wrapped can signal completion itself with `sstre_job.py done --id ... --code $LASTEXITCODE`.

## 4. Registry schema

State root `G:\sstre-tmp\sup\` (override `SSTRE_SUP_ROOT` for tests):

| Path | Writer | Content |
|---|---|---|
| `jobs\<id>\spec.json` | wrapper, write-once | the job spec (below); a different command under the same id is refused (exit 5) |
| `jobs\<id>\attempt-<n>.claim` | wrapper, `O_EXCL` | the dispatch token: exactly one launch per attempt |
| `jobs\<id>\start-<n>.json` | wrapper, write-once | `wrapper_pid`, `wrapper_ctime`, `pid`, `ctime` (FILETIME creation time), `at`, `adopted` |
| `jobs\<id>\hb` | wrapper | heartbeat as file mtime (no content, no event flood) |
| `jobs\<id>\exit-<n>.json` | wrapper / `done`, write-once | `code`, `error`, `duration_s`, `source` (`wrapper` or `explicit`) |
| `jobs\<id>\out-<n>.log`, `launch-<n>.ps1` | wrapper | detached output; generated `gpu-lock.ps1 run` launcher |
| `jobs\<id>\job.json` | daemon only | the registry record |
| `inbox\*.json`, `inbox-done\` | clients / daemon | events: `register`, `start`, `exit`, `ack`, `cancel`, `ready`, `hold_add`, `hold_remove` |
| `control.json` | CLI | `mode` = `active` / `paused` / `disabled`, `reason`, `since`, `until` |
| `state.json` | daemon only | seen event ids, alert dedup keys, holds, idle accounting, stale-lock suspicion, release and dispatch history, last samples, ledger offset |
| `alerts.jsonl`, `audit.jsonl` | daemon (follower reads) | §11, §12 |
| `daemon.lock\`, `follower.lock\` | singletons | `owner.json` with pid + ctime; a stale singleton is replaced only when its holder is proven gone |

`job.json` (example; fields marked * come from the spec):

```json
{
  "schema": "sstre-sup/1",
  "id": "e3-p23-chain-2", "track": "E3", "agent": "E3", "purpose": "POC-91 holds H2..H9b",
  "kind": "chain", "protected": false,
  "cmd": ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "G:\\sstre-tmp\\e3\\p23\\chain.ps1"],
  "cwd": "G:\\sstre-tmp\\e3\\p23",
  "resources": {"gpu": true, "gpu_lock": false, "quiet": false, "cpu_heavy": false, "vram_mib": null, "ram_mib": null, "disk_gib": null},
  "deps": [], "auto_dispatch": false, "retry": {"max": 0},
  "expected_duration_s": 18000, "hb_interval_s": 30, "progress_file": null,
  "outputs": ["G:\\sstre-tmp\\e3\\p23\\results"],
  "completion_marker": {"file": "G:\\sstre-tmp\\e3\\p23\\results\\chain.log", "regex": "H9b done"},
  "next_action": "E3: top-up p3|TSE|d1|rt1440, then cvar A/B",
  "notify_to": ["lead", "E3"],
  "state": "SUCCEEDED", "attempt": 1,
  "registered": "2026-11-29T12:41:40Z", "started": "2026-11-29T12:41:41Z", "ended": "2026-11-29T15:13:45Z",
  "end_reason": "exit 0 (wrapper)",
  "notify": {"state": "emitted", "count": 1, "first_at": "2026-11-29T15:13:45Z", "last_at": "2026-11-29T15:13:45Z"},
  "consumed": null, "blocked_reason": null,
  "history": [{"at": "2026-11-29T12:41:40Z", "from": null, "to": "PENDING", "reason": "registered"}]
}
```

`kind` is one of `light` (negligible; the only kind allowed to start during quiet mode), `cpu`, `build`, `io`, `gpu`, `benchmark` (implies `protected`), `poll`, `chain`, and `task`. A `task` is an agent-level work item with no command, declared with `sstre_supervisor.py ready --id ... --track ... --resource gpu --what "..."`. Tasks are never started by the supervisor; they exist so that "GPU idle while work waits" can be detected for work that only an agent can do. Process identity is always (pid, creation time), so PID reuse is detected; the supervisor never enumerates processes.

## 5. State machine

| From | To | Trigger |
|---|---|---|
| (new) | PENDING | register event, or a `spec.json` without a registry record (a lost register event heals itself) |
| PENDING | READY | all deps SUCCEEDED (none = immediately) |
| PENDING | (stays) + SUP-ESC | a dep FAILED / LOST / CANCELLED / unknown |
| READY | DISPATCHED | supervisor dispatch (only `auto_dispatch` jobs with a command); written before the spawn (write-ahead) |
| PENDING / READY / DISPATCHED | RUNNING | start event, or a `start-N.json` record for this attempt (the record is the truth even if the event was lost) |
| DISPATCHED | FAILED | no start record within 60 s |
| RUNNING | SUSPECT | wrapper alive but heartbeat older than 3 x `hb_interval_s` |
| SUSPECT | RUNNING | heartbeat resumes |
| RUNNING / SUSPECT | SUCCEEDED | exit record or event with code 0 (with a marker configured but absent: SUCCEEDED, marked **UNVERIFIED**, alert `sev=crit`); or process gone and marker present |
| RUNNING / SUSPECT | FAILED | exit code other than 0 |
| RUNNING / SUSPECT | LOST | wrapper and child both proven gone, no exit record, no marker, on 2 consecutive ticks |
| FAILED / LOST | READY | retry policy (`retry.max`), not protected, has a command, after backoff 60 / 240 / 960 s |
| non-terminal | CANCELLED | explicit `cancel` event (marks only; the supervisor does not kill) |
| task READY | SUCCEEDED | `ack` |

Notification sub-state on terminal jobs: `none` -> `emitted` (SUP-DONE, re-emitted after 5, 15 and 30 min if not consumed, then one SUP-ESC after a further 60 min) -> `acked`. A job counts as consumed when `sstre_supervisor.py ack <id>` is called or when a `runs.jsonl` entry appears whose `evidence` path lies inside the job's `outputs`. The ledger write is the existing habit, so most acks cost nothing extra.

## 6. Reconciliation loop

Each tick (`tick_s` = 15 s):

1. Read `control.json`. In `disabled` mode, write only the daemon heartbeat: no events are consumed (they wait in the inbox), nothing is sampled, nothing is done.
2. Read inbox events in name order. Register specs that have no registry record. Tail `runs.jsonl` from the stored offset (gpu minutes per track today, auto-acks).
3. Gather facts. For active and pending jobs: start and exit records, wrapper and child identity, heartbeat age, completion marker (only once the process is gone or exited; reads at most the last 64 KiB; UTF-16 aware for E3 logs), progress-file age. For locks: gpu `owner.txt` (holder identity checked against `since`, so PID reuse reads as dead), quiet flag, queue tickets (owner, pid, age), cooldown left. Also the poller heartbeat age, the follower attachment age, and samples.
4. `reconcile()`: apply events idempotently, step every job through §5, then the lock rules, the resource rules and dispatch (§7, §9, §10).
5. Persist each changed `job.json` and `state.json` atomically (temp file, fsync, `os.replace` with retry for Windows sharing errors). Append alerts (with `seq`) and audit records.
6. Only now move the consumed inbox files to `inbox-done`. A crash before this point replays them; the seen-id set makes the replay a no-op.
7. Perform actions. Each one re-checks its precondition against fresh facts, and is audited even when it is aborted.

**Recovery across restarts.** All state lives in files. A restarted daemon reloads the registry and `state.json`, recomputes facts from the records, and continues re-emit schedules where they stopped; already emitted SUP-DONE lines are not repeated (`test_no_duplicate_done_after_reload`). A restarted follower replays undelivered lines from its cursor and first prints `SUP-ALERT key=channel` with the gap length when it was detached for more than 35 min.

**Missed-completion bound.** Wrapped job: exit record, then the next tick (at most 15 s), then the follower poll (at most 2 s): about 17 s worst case. Adopted job without an exit record: two consecutive ticks confirm the process is gone (at most 30 s), plus 2 s. Both stay under the 60 s acceptance bound with margin for a slow tick under load. The daemon runs at BELOW_NORMAL priority rather than IDLE, so a saturating build cannot starve it.

## 7. Detection rules and thresholds

All thresholds are in `config.json` (defaults in `sup_common.DEFAULTS`). Alert keys are deduplicated for 15 min unless stated otherwise.

| Rule | Condition | Default | Alert | Automatic action |
|---|---|---|---|---|
| R1 completion | job became terminal | — | `SUP-DONE` (info for success; crit for FAILED, LOST, UNVERIFIED) | none |
| R2 unconsumed | terminal, not acked | re-emit +5/+15/+30 min, then +60 | `SUP-DONE ... UNCONSUMED`, then `SUP-ESC` | none |
| R3 missing heartbeat | wrapper alive, hb older than 3 x interval | 90 s | `SUP-ALERT hb:<id>` | state SUSPECT; **no kill** |
| R4 unexpected exit | exit code other than 0, or LOST | 2 ticks | via R1 (crit) | retry only per policy (§10) |
| R5 orphan | wrapper gone, child alive | — | `SUP-ALERT orphan:<id>` | keep watching the child |
| R6 stall | progress file unchanged | 30 min (per job) | `SUP-ALERT stall:<id>` | none |
| R7 overdue | running longer than 1.5 x expected + 5 min | — | `SUP-ALERT overdue:<id>` | none |
| R8 stale lock | holder proven gone (§10) for 30 s | 30 s, at most 2 releases per hour | `SUP-ALERT release_*` or `SUP-ESC stale:*` | release only when proven |
| R9 lock overhold | live holder older than policy | 35 min | `SUP-ALERT overhold:gpu` | **never** release |
| R10 stalled queue | gpu lock free, no cooldown, live queue head waiting | 120 s | `SUP-ALERT queue:gpu` | none |
| R11 idle with eligible work | gpu lock free, no live quiet flag, GPU util below 10 % or unknown, no cooldown, no hold, and a READY GPU job or task, or a finished GPU job with a pending `next_action` | 5 min continuous | `SUP-READY idle:gpu` (lists the items) | dispatch only `auto_dispatch` jobs (§9) |
| R12 blocked deps | dependency failed | — | `SUP-ESC blocked:<id>` | none |
| R13 poller stale | `gh-poll2` heartbeat older than 2 x interval + 2 min | 12 min | `SUP-ALERT poller` (crit) | none (the lead restarts it) |
| R14 channel gap | no follower attached | 35 min | `SUP-ALERT channel` (and on reattach) | backlog replays |
| R15 daemon down | daemon heartbeat older than 3 ticks + 10 s (checked by the follower) | 55 s | `SUP-ALERT daemon` (crit) | `--spawn-daemon`: at most 3 per hour |
| R16 disk | free space below limit | G: 50, L: 20, C: 15 GiB | `SUP-ALERT disk:<drive>` | none |
| R17 thermal | GPU temperature at or above limit; CPU `% Performance Limit` below 80 | 83 C | `SUP-ALERT thermal:*` | none |

| R18 owner hold | `locks\OWNER-HOLD.txt` exists | — | shown in `status`; no alert spam | treated as a hold of scope `all`, type `owner`: no dispatch; idle counts as expected; every automatic action becomes `SUP-ESC` (as in paused mode); detection and completion alerts continue |
| R19 PID reuse | a ticket, lock or quiet holder pid exists but the process was created **after** the ticket or `since` time (+5 s) | 5 s | — | reads as **dead** (I3). Jobs use exact (pid, creation time) identity. |

What is **not** a fault: low GPU utilization while the gpu lock is held, because a CPU-bound or loading phase is normal; any idle time during a hold (`owner`, `manual`, `cooldown`, `deliberate-idle`) or during the 60 s gpu-lock cooldown; idle time with no eligible work. These intervals are counted as **expected idle**, with a reason. Only R11 time counts as **avoidable idle**. Both totals appear in `status` and `state.json` and can be reported per day. On the I2 timeline, R1 fires at about 16:13:45 and R11 at about 16:18:45, so of the 53 min idle in the incident at most about 5 min would remain, and less once the next step has `auto_dispatch`.

## 8. Sampling on Windows

| Signal | Method | Period | Estimated cost [ASM] |
|---|---|---|---|
| CPU % (machine) | `GetSystemTimes` via ctypes, deltas | 15 s | about 2 us per call; no child process |
| RAM | `GlobalMemoryStatusEx` | 15 s | about 2 us |
| Disk IO, CPU thermal/power limit | one PDH query (ctypes `pdh.dll`): `\PhysicalDisk(_Total)\% Idle Time`, `Disk Bytes/sec`, `\Processor Information(_Total)\% Performance Limit` | 15 s | 0.1 to 0.5 ms per collect |
| Disk free | `GetDiskFreeSpaceExW` for G:, L:, C: | 60 s | about 20 us per drive |
| GPU util, VRAM, temperature, power, P-state, throttle reasons | **one persistent** `nvidia-smi --query-gpu=... --format=csv,noheader,nounits -l 15` child at below-normal priority, read by a thread | 15 s; **off** during quiet mode | about 15 MB RSS; 1 to 3 ms CPU per sample, because NVML stays initialized and is not re-initialized per call as a one-shot `nvidia-smi` would be |
| Job health | `OpenProcess(QUERY_LIMITED)` + `GetProcessTimes` for **registered** pids only | 15 s | about 10 us per pid |

`typeperf` is the documented fallback for PDH (one persistent `typeperf ... -si 15` child), and direct NVML through ctypes (`nvml.dll` exists on this host) is the fallback if `nvidia-smi -l` turns out to be costlier than estimated. WMI is not used: it is expensive and its thermal zones are unreliable.

**Quiet-mode policy.** While a live quiet flag exists, the GPU sampler child is stopped (`sample_gpu_quiet_s = 0`). The benchmark owns the GPU, so GPU idleness cannot be avoidable then, and this guarantees no driver queries during a measurement. CPU, RAM and disk counters keep running because they cost microseconds. A GPU sample older than 3 periods reads as *unknown*, never as idle; R11 then relies on the gpu-lock state alone.

**Estimated total overhead [ASM].** Daemon: about 15 to 20 MB RSS and 2 to 5 ms CPU per 15 s tick (directory globs over tens of files, a few small JSON reads, a few `OpenProcess` calls), so about 0.02 to 0.03 % of one logical core. Follower: a `stat` every 2 s and a small write every 10 s, below 0.01 % of a core. `nvidia-smi -l 15` outside quiet mode: below 0.1 % of a core. During a protected benchmark the total is below 0.05 % of one logical core (below 0.005 % of the 12-thread host), below 40 MB RAM, and a few KB per minute of disk writes (`state.json` and `job.json` are written only when they change). §15 measures this.

## 9. Scheduling policy

0. **v1 is report-only (lead decision, 2026-11-29).** `auto_dispatch_enabled` defaults to `false`: queued GPU jobs and tasks are only surfaced as `SUP-READY`, and nothing is started. Rules 1 to 8 describe v2, which needs an owner decision; they stay implemented and tested behind the flag. No per-track GPU budgets in v1: usage is only recorded (`state.json` `gpu_min_today`).
1. **Only explicit jobs are auto-dispatched.** A job is started by the supervisor only if it has a command, `auto_dispatch: true`, state READY, and passes every check below. Agent-level next steps (tasks, and `next_action` on finished jobs) are surfaced as `SUP-READY` / `SUP-DONE` for the lead; the supervisor never starts an agent.
2. **Holds first.** The owner hold marker `locks\OWNER-HOLD.txt` (R18) is a hold of scope `all`. A hold scoped `all`, `track:<T>`, `job:<id>` or `resource:gpu` blocks dispatch and silences R11. Owner holds come from the lead relaying an owner directive (`hold add --type owner`).
3. **Benchmark exclusivity.** While a live quiet flag exists, nothing except `kind: light` is dispatched, and GPU sampling is off. This is stricter than the existing `wait-quiet` rule, and that is the intent.
4. **The GPU lock is never bypassed.** A GPU job runs through `gpu-lock.ps1 run -Owner <track> -Purpose sup:<id> [-Quiet]` (the wrapper generates `launch-N.ps1`), so the FIFO queue, cooldown and quiet flag stay authoritative. At most one supervisor-dispatched GPU job waits in that queue at a time, so the supervisor cannot crowd out tracks.
5. **CPU-heavy jobs** (`build`, `cpu`) are not dispatched in quiet mode; they follow the same rule as `wait-quiet`.
6. **Budgets.** Optional `budgets_gpu_min_per_day` per track, checked against today's `gpu_min` sum in `runs.jsonl`.
7. **Rate limit**: at most 12 dispatches per hour. **Order**: registration order (FIFO), the same fairness as the gpu lock.
8. **Idempotency.** The DISPATCHED state is persisted before the spawn; the wrapper must create `attempt-N.claim` with `O_EXCL` and refuses (exit 4) if the claim exists or a previous attempt is still alive by identity. A daemon crash between persisting and spawning leaves DISPATCHED without a start record, which becomes FAILED after 60 s and then follows the retry policy. It is never launched twice.

## 10. Remediation bounds

Allowed automatically (all audited; each precondition re-checked just before acting):

| Action | Bound |
|---|---|
| Reconcile registry state from records and identities | every tick |
| Re-emit unconsumed completion alerts | 3 re-emits, then 1 escalation |
| Dispatch eligible `auto_dispatch` jobs | §9; 12 per hour |
| Retry a registered, failed, **non-protected** job that has a command and a retry policy | at most `retry.max` (suggested at most 3), backoff 60 / 240 / 960 s |
| Release a **proven** stale quiet flag | holder pid dead or reused, for 30 s; the same rule `wait-quiet` already applies; at most 2 per hour |
| Release a **proven** stale gpu lock via `gpu-lock.ps1 release -Owner <o>` | holder pid dead or reused for 30 s **and** the lock is provably a `run` hold: `mode=run` in `owner.txt` (proposed patch, §13) or purpose `sup:<id>` of a terminal registered job; at most 2 per hour; otherwise `SUP-ESC` |
| Restart its own daemon (from the follower) | 3 per hour |

Never: kill or suspend any process (healthy or not, registered or not; `cancel` only marks the job); touch unregistered processes, queue tickets of live processes, or `owner.txt` directly; restart a protected job or benchmark automatically; act during `paused` (detection and alerts continue, actions become `SUP-ESC`) or `disabled`; release a lock whose holder is alive or whose state is unknown (access denied reads as unknown and escalates). Ambiguity always escalates to the lead with the evidence in the alert.

## 11. Alert format

One ASCII line per alert, prefix first so the lead (and a Monitor filter) can triage at a glance:

```
SUP-DONE 2026-11-29T15:13:45Z sev=info seq=41 track=E3 job=e3-p23-chain-2 key=done:e3-p23-chain-2:1 reason="SUCCEEDED exit 0 (wrapper)" next="E3: top-up p3|TSE|d1|rt1440, then cvar A/B"
SUP-READY 2026-11-29T15:18:45Z sev=warn seq=43 track=E3 job=e3-p23-chain-2 key=idle:gpu reason="GPU free and idle 5min while 1 eligible item(s) wait: e3-p23-chain-2(E3)" next="E3: top-up ..."
SUP-ESC 2026-11-29T16:00:00Z sev=warn seq=50 track=- job=- key=stale:gpu reason="gpu lock holder E5 pid 7 is gone, but the lock may be a multi-call acquire: not provably stale" next="lead: confirm with E5, then gpu-lock.ps1 release -Owner E5"
```

| Prefix | Meaning | Lead response |
|---|---|---|
| `SUP-DONE` | a job finished (or is still unconsumed) | relay to the track agent or act on `next`; `ack` or a ledger entry stops re-emits |
| `SUP-READY` | resource idle while eligible work waits | start the next step |
| `SUP-ALERT` | fault or noteworthy automatic action | inspect |
| `SUP-ESC` | a decision only the lead or owner can make | decide |
| `SUP-INFO` | follower or daemon housekeeping (rare) | none |

There is no periodic heartbeat line (it would cost lead context); the follower's `--max-min 29` exit is the periodic re-arm reminder. Alerts never include GitHub content; GitHub lines relayed with `--with-gh` keep the poller's own `GH-*` format and its OWNER / UNVERIFIED labels.

## 12. Pause, disable, holds, audit

- `pause [--reason] [--until]`: detection and alerts continue; dispatch, retries and lock releases stop (they become `SUP-ESC`). `resume` returns to active.
- `disable [--reason]`: the daemon only writes its heartbeat; inbox events stay queued until `enable`. The wrappers keep working, so jobs are never blocked by the supervisor.
- `hold add --scope all|track:T|job:id|resource:gpu --type owner|manual|cooldown|deliberate-idle --reason R [--until ISO]`, then `hold rm <id>` and `hold ls`.
- `audit.jsonl` is append-only, one ASCII JSON line per record: `at`, `actor` (`supervisor`, `cli`, `wrapper:<track>`, `follower`, `ledger:<run id>`), `action`, `target`, `reason`, and `before`/`after` where relevant. It records every state transition, alert, action (including aborted ones), control change, hold, ack, duplicate event and daemon start. `sstre_supervisor.py audit -n 30` prints the tail. Rotation at 10 MB is a backlog item.

## 13. Integration points

| Mechanism | Integration | Change needed |
|---|---|---|
| `gpu-lock.ps1` | read `owner.txt`, `quiet.txt`, queue, `last-release-*`; GPU jobs run through `run`; stale release through `release -Owner` | **Applied 2026-11-29 (lead decision):** `owner.txt` gets `mode=run` or `mode=acquire` (backup `gpu-lock.ps1.bak-20261129-172654`; holders queued with the old version write no `mode` line, which reads as "not provable", so they only escalate). **Proposed, not applied during the owner hold:** `G:\sstre-tmp\sup\patches\gpu-lock.ps1.proposed` (diff `gpu-lock-owner-hold-pidreuse.diff`, ASCII-only, parses). (a) While `OWNER-HOLD.txt` exists nobody acquires; queued waiters keep their FIFO ticket, log `HOLD-WAIT` once, re-check the marker before **and** right after creating the lock directory, and back off if it appeared in between; the existing `-TimeoutMin` still ends the wait with exit 2. `status` shows the hold. (b) `ProcAliveSince`: tickets and the quiet flag are live only if the PID exists **and** its process started no later than the ticket time or `since` plus 5 s (start time from `Get-Process`, falling back to CIM; an unknown start time counts as alive). |
| Watchdog | none at runtime (it is per game run); its reason files sit inside the job's outputs, and its log can be named as a `progress_file` | none |
| `runs.jsonl` / `ledger-add.ps1` | incremental tail: gpu minutes per track per day; an entry whose `evidence` lies inside a finished job's `outputs` acks it | none |
| `agents.jsonl` | not read by the daemon; the lead keeps writing it. Jobs belong to a **track**, not to an agent session, so an agent restart does not orphan its jobs | none |
| `gh-poll2.py` | the daemon watches `heartbeat.txt` (R13); the follower relays `emitted.log` (`--with-gh`) | **Applied 2026-11-29 (lead decision):** `out()` also appends each line to `lead\gh\emitted.log`; a write failure never stops the poller (backup `gh-poll2.py.bak-20261129-172551`). It takes effect when the lead restarts the poller. |
| Status files | not parsed; `status` CLI output and `SUP.md` give the human view | none |
| E3 chain | wrap `chain.ps1` with `sstre_job.py run --detach` (§3), or `adopt` a running chain with `--marker chain.log:H9b done` | none to E3 scripts; optional `sstre_job.py done` as the chain's last line |

## 14. Test plan (acceptance scenarios)

Two suites, both written and compiled but **not run** yet. `tests\test_scenarios.py` drives the pure core with a fake clock and synthetic facts (no processes, runs in seconds). `tests\test_integration.py` uses real tiny `python -c sleep` children, a temporary state root and a **fake** `SSTRE_TMP` locks tree, so it never touches the real locks, the GPU or unrelated processes (about 3 to 4 min).

| Acceptance scenario | Pure-core tests | Real-process tests |
|---|---|---|
| Lost completion event | `LostCompletion.*` (exit record without event; record and event lost with marker; vanished process becomes LOST within 30 s; start event lost) | `test_lost_exit_event_and_record_marker_fallback` (adopted pid + marker) |
| Detached success / failure | `DetachedSuccessFailure.*` (incl. exit 0 without marker = UNVERIFIED) | `test_detached_failure`, latency test (success) |
| Stale lock | `StaleLock.*` (confirm window; live holder never released; gpu dead pid without `mode=run` escalates; with it, released; pid change restarts confirmation; paused escalates; rate limit) | `test_stale_quiet_flag_released_in_fake_tree` |
| Agent restart | `AgentRestart` (completion goes to the lead stream with track and `next`) | covered by the detached tests (the launching process exits immediately) |
| Supervisor restart | `SupervisorRestart.*` (no duplicate SUP-DONE after reload; backoff continues; inbox replay idempotent) | `test_supervisor_restart_no_duplicate_done` |
| Duplicate event / no duplicate dispatch | `DuplicateEvent.*` (duplicate exit; one dispatch across ticks; dispatched but never started fails) | `test_duplicate_launch_refused` (same attempt token, live attempt) |
| Idle resource with eligible queue | `IdleWithEligibleQueue.*` (alert at 5 min, not before; I2 replay: SUP-DONE within 15 s, SUP-READY within about 5 min) | — |
| Deliberate idle / owner hold | `DeliberateIdleAndHolds.*` (owner hold, cooldown, low util under lock is not a fault, held job not dispatched) | — |
| Benchmark isolation | `BenchmarkIsolation.*` (only `light` starts during quiet; protected never retried; GPU sampling off in quiet; retry with backoff for unprotected jobs) | §15 A/B |
| Missed completion <= 60 s | `test_process_vanished_is_lost_within_60s` | `test_missed_completion_latency_le_60s` (real 15 s tick; prints the measured latency) |
| Heartbeat, poller (I1), channel | `HeartbeatAndPoller.*` | — |
| Pause / disable / audit | `PauseDisable.*`, `ConsumeAndEscalate` | `test_pause_and_audit` |

### 14.1 Results so far

| Run | Result |
|---|---|
| 2026-11-29 17:35 CET, `test_scenarios.py` | 39/39 OK |
| 2026-11-29 about 17:37 CET, `test_integration.py` | 7/7 OK in 40.8 s. The printed latency (0.0 s) was **invalid**: the test sampled the exit record's time only before blocking on the follower's output. The test is fixed (it now reads the record's mtime after the line arrives); a valid number needs a rerun after the owner hold. |
| 2026-11-29 after the lead decisions, `test_scenarios.py` | 46/46 OK (adds v1 report-only, the owner-hold marker, PID reuse) |
| 2026-11-29 17:46 CET, fake-root smoke of the new `gpu-lock.ps1` (`sup\locktest\smoke.ps1`) | 13/13 PASS: `mode=run`/`mode=acquire` written; reused-PID ticket pruned, live and unparsable tickets kept; OWNER-HOLD blocks `acquire` (exit 2, no lock), `status` shows it, `HOLD-WAIT` logged; a queued waiter stays blocked during the hold and acquires after it is lifted; quiet flag with a reused PID pruned, live one kept. It caught one bug before installation: a `Write-Output` inside `Acquire` made a hold-blocked acquire report `ACQUIRED` (exit 0); fixed with `Write-Host`. Installed 17:47 (backup `gpu-lock.ps1.bak-20261129-174418`). |
| 2026-11-29 18:01 CET, **ticket 1** inside `gpu-lock.ps1 run -Owner SUP -Quiet` (FIFO, between other tracks' holds), `test_integration.py` | **7/7 OK** in 38.9 s. **Missed-completion latency 12.9 s** (detached job exit record to the `SUP-DONE` line on the follower's stdout, default 15 s tick); bound 60 s. Ledger `20261129182248-SUP-5179`. |

Per acceptance scenario: lost completion event **pass**; detached success/failure **pass**; stale lock **pass**; agent restart **pass**; supervisor restart **pass**; duplicate event and no duplicate dispatch **pass**; idle with eligible queue **pass** (pure); deliberate idle and owner hold **pass** (pure, plus the gpu-lock smoke); missed completion within 60 s **pass (12.9 s measured)**; pause/disable/audit **pass**; measured overhead **pass** (idle profile §15.1, in-benchmark §15.2); benchmark isolation **pass** (A/B §15.2: mean FPS delta +0.34 %, p99 inside the A-vs-A spread).

Findings from the real runs: (1) the follower reported "daemon not running" once at start, because a daemon spawned together with it had not yet written its heartbeat; a start grace of 3 ticks + 10 s was added (pure suite still 46/46). (2) A real finding during the profile: `L:` (the workspace drive) had **6.6 GiB free**, below the 20 GiB limit, and R16 re-alerted after 15 min as designed.

## 15. Overhead measurement plan

1. **Idle profile (no benchmark).** Run the daemon and follower for 30 min with production defaults; `tests\measure_overhead.py 1800` reports CPU seconds, % of one core, peak working set and IO of the daemon, follower and `nvidia-smi` child. Target: total below 0.2 % of one core, below 60 MB.
2. **Benchmark A/B** (`tests\ab_overhead.ps1`, E3 supplies `-BenchCmd`, one TSE RT 1440p cell, under `gpu-lock.ps1 run -Quiet` as usual). Block order ABBA ABBA: A = supervisor stopped, B = daemon + follower with the production config (GPU sampling off in quiet). Compare mean FPS, p99 frame time and 1 % low per block type with E3's `aggregate.py`. **Accept** if the absolute mean FPS difference is below 1 % and the p99 difference lies inside the A-versus-A spread (the RD-014 noise floor).
3. **Variant C** (optional, one ABCA block): GPU sampling forced on during quiet (`sample_gpu_quiet_s=15`), to learn whether the off-in-quiet rule is needed or could be relaxed to get GPU telemetry during benchmarks.
4. Record the results in this dossier and in `runs.jsonl` (track SUP, stage research), then move the status from draft to reviewed.

The A/B needs about 8 benchmark blocks (about 60 to 80 GPU-minutes); it is scheduled by the lead like any GPU work and must not run while a supervisor is already deployed (the singleton would refuse the test daemon).

### 15.1 Measured idle overhead (ticket 1, 2026-11-29 18:02-18:22 CET)

Shortened from the planned 30 min to **20 min** (1200 s) so that the tests and the profile fit one gpu-lock hold of at most 30 min (lead instruction). Daemon + follower in a separate state root, paused (full detection, no actions), production thresholds, **GPU sampling forced on** (`sample_gpu_quiet_s=15`) although our own quiet flag was up, so the `nvidia-smi -l 15` child ran the whole time (the non-quiet worst case). Meter: `tests\measure_overhead.py` (`GetProcessTimes`, `GetProcessMemoryInfo`, `GetProcessIoCounters`) on the three PIDs.

| Process | CPU time in 1200 s | % of one core | Peak working set | IO |
|---|---|---|---|---|
| daemon (15 s tick, sampler, PDH) | 0.031 s | 0.003 % | 28.8 MiB | 187 KiB |
| `nvidia-smi -l 15` child | below resolution (0.000 s) | about 0 % | 29.2 MiB | 5 KiB |
| follower (2 s poll) | below resolution (0.000 s) | about 0 % | 24.3 MiB | 77 KiB |
| **total** | **0.031 s** | **0.0002 % of the 12-thread machine** | **82 MiB** | 269 KiB |

Reading: CPU cost is far below the §8 estimate (0.02 to 0.03 % of a core) and effectively zero. Windows charges thread CPU time at clock-tick granularity (about 15.6 ms), so values this small are sampled lower bounds; even assuming one full tick per daemon cycle (80 ticks) would give at most 1.25 s, or 0.1 % of one core. **Memory is higher than estimated** (82 MiB for three processes instead of below 40 MB), mostly the per-process baseline of the Python 3.10 (Store) interpreter and of `nvidia-smi`; it is still negligible on this host (12 GiB of RAM available during the run). During a protected benchmark the `nvidia-smi` child is not running (§8), which leaves about 53 MiB. Samples were valid throughout (for example GPU P8, 36 C, 0 % util, 480 MiB VRAM at the end).

### 15.2 Benchmark A/B (ticket 2, 2026-11-29 20:48-21:13 CET)

One `gpu-lock.ps1 run -Owner SUP -Quiet` hold, queued in the FIFO behind the Preview4 (WPN2) tickets on lead instruction (an earlier ticket was withdrawn voluntarily and never acquired). Cell: preview3 build (`p3`), TSE demo d3, RT 2560x1440, the POC-91 parameters of `run-p23.ps1`, E3's `Invoke-SstreBenchmark.ps1` with PresentMon 2.6.0 and the watchdog. Blocks ABBA ABBA, 3 runs each plus 1 warm-up in block 1. A = no supervisor; B = daemon + follower running (separate state root, paused = full detection, no actions; GPU sampling off because of the quiet flag, as in production). **24/24 runs valid.** Aggregated with E3's `aggregate.py`:

| Block | Mean FPS | 1 % low | p50 ms | p95 ms | p99 ms | CV |
|---|---|---|---|---|---|---|
| 1A | 28.9 | 22.8 | 34.00 | 38.86 | 43.93 | 3.9 % |
| 2B | 29.3 | 22.5 | 33.51 | 38.60 | 44.36 | 1.5 % |
| 3B | 29.5 | 23.6 | 33.29 | 37.56 | 42.44 | 0.4 % |
| 4A | 29.4 | 23.1 | 33.46 | 37.60 | 43.24 | 0.4 % |
| 5A | 29.5 | 23.6 | 33.34 | 37.83 | 42.37 | 0.5 % |
| 6B | 29.4 | 23.5 | 33.57 | 37.44 | 42.61 | 1.4 % |
| 7B | 29.8 | 23.8 | 33.04 | 37.37 | 41.93 | 0.2 % |
| 8A | 29.8 | 22.3 | 32.95 | 37.63 | 44.92 | 1.4 % |

| Measure | A (no supervisor) | B (supervisor on) | Delta B vs A | Acceptance |
|---|---|---|---|---|
| Mean FPS (mean of 4 blocks) | 29.40 | 29.50 | **+0.34 %** (ABBA halves: +0.86 %, -0.17 %) | below 1 %: **pass** |
| p99 frame time | 43.62 ms (A-vs-A range 42.37 to 44.92) | 42.84 ms (range 41.93 to 44.36) | -1.8 % | inside the A-vs-A spread: **pass** |
| 1 % low FPS | 22.95 | 23.35 | +1.7 % | inside the A-vs-A spread (22.3 to 23.6) |

The supervisor's own cost during the B blocks (meter, 150 s windows): daemon 0.000 to 0.016 CPU-s per window (at most 0.01 % of one core), follower 0.000 s, 29 + 24 MiB; no GPU queries (no GPU fields in the samples), no tick errors, and no false "daemon down" alert after the start-grace fix. The FPS drift across the session (block 1 slowest, a warm-up effect) is larger than any A/B difference, which is why the ABBA order matters. **Result: no measurable benchmark impact.** Ledger entries `20261129182248-SUP-5179` (ticket 1) and `20261129211348-SUP-8084` (ticket 2).

## 16. Risks and assumptions

- **[ASM]** The cost figures in §8 are estimates; `nvidia-smi -l` behaviour across driver versions is the largest unknown (hence variant C and the NVML fallback).
- A slow network or antivirus scan on G: can delay atomic replaces; writes retry with backoff, and a failed tick is audited, not fatal.
- Wrapper crash between `Popen` and writing `start-N.json`: the child runs untracked. The window is milliseconds; the DISPATCHED timeout escalates it for supervisor-dispatched jobs.
- Adopted processes have no heartbeat; liveness is identity only, plus an optional progress file.
- Lead attention: the defaults are chosen so a normal day produces a handful of lines (SUP-DONE per job, rare alerts). If it proves noisy, raise `alert_dedup_s` instead of dropping rules.

## 17. Recommendation, decisions, next steps

**Recommendation.** Adopt the split daemon / follower design with passive wrappers, as specified, and make the follower the lead's standard Monitor (with `--with-gh` once the poller patch exists). Start conservatively: `auto_dispatch` off for everything except explicitly queued, non-protected command jobs, and GPU sampling off during quiet mode.

**Lead decisions (2026-11-29).**
1. Both additive patches: **yes**, applied (§13).
2. Wrapping: **yes, as policy after #68 acceptance**. Draft rule text for the M01 brief (the lead edits the brief):
   > *Detached jobs.* Every job an agent starts that outlives the agent's own foreground command (background chains, hold sequences, long builds, GPU runs started with `Start-Process` or `&`/`nohup`) must be started with `python -I G:\sstre-tmp\sup\src\sstre_job.py run --id <track>-<what>-<n> --track <TRACK> --kind <kind> [--marker <file>:<regex>] [--output <dir>] --next "<next step>" --detach -- <command>`, or registered right after start with `sstre_job.py adopt --pid <pid> ...`. GPU work stays inside `gpu-lock.ps1 run` (wrapped, or with `--gpu-lock`). Completion reaches the lead as `SUP-DONE`; the agent records the result in `runs.jsonl` with an `--Evidence` path inside `--output`, which acknowledges it. Unwrapped detached jobs are a process defect.
3. v1 **only reports** queued GPU jobs (`SUP-READY`); auto-dispatch is v2 and needs an owner decision.
4. **No** per-track GPU budgets now; usage is recorded only.
5. Repository location: decided later; the code stays under `G:\sstre-tmp\sup\`.
6. Added on 2026-11-29: owner-hold marker support (R18, and the proposed gpu-lock change in §13) and the PID-reuse regression (I3, R19).

**Next steps.** The gpu-lock owner-hold and PID-reuse change is installed and every §15 measurement is done. What remains is lead review (status draft to reviewed), the M01 brief rule from decision 2, and deployment: the lead runs `sstre_supervisor.py follow --spawn-daemon --with-gh --max-min 29` under Monitor after restarting `gh-poll2.py`. Fix what they find, deploy with the lead's Monitor, wrap the next E3 chain, and report measured latency and overhead here.
